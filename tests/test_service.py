import json
import os
import tempfile
import threading
import time
import unittest
from pathlib import Path

from fatigueguard.engine import Sample, State
from fatigueguard.service import ConsentStore, MonitorService
from fatigueguard.paths import write_private


class Clock:
    def __init__(self):
        self.value = 0.
    def __call__(self):
        return self.value
    def advance(self, step=.1):
        self.value += step
        return self.value


class Camera:
    def __init__(self, clock, error=False, ear=.28):
        self.clock, self.error, self.ear = clock, error, ear
        self.closed = threading.Event()
        self.reads = 0
    def read(self, timestamp):
        self.reads += 1
        if self.error:
            raise RuntimeError('SECRET USER PATH MUST NEVER BE EXPOSED')
        return Sample(self.clock.advance(), self.ear, .1, 0)
    def close(self):
        self.closed.set()


class ServiceTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.clock = Clock()
        self.cameras = []
        self.services = []

    def tearDown(self):
        for service in self.services:
            service.close()
        self.directory.cleanup()

    def service(self, factory=None, **kwargs):
        def default_factory():
            camera = Camera(self.clock)
            self.cameras.append(camera)
            return camera
        service = MonitorService(self.directory.name, camera_factory=factory or default_factory,
                                 clock=self.clock, poll_interval=.001, retry_delay=.001, **kwargs)
        self.services.append(service)
        return service

    def wait_for(self, predicate):
        deadline = time.monotonic() + 2
        while time.monotonic() < deadline:
            if predicate():
                return
            time.sleep(.001)
        self.fail('Worker did not reach expected state within two seconds')

    def test_legacy_preferences_migrate_once_without_granting_consent(self):
        legacy = Path(self.directory.name) / 'settings.json'
        write_private(legacy, {'sensitivity': 'high', 'sound': False, 'autostart': True,
                               'calibration': {'eye_baseline': .31, 'mouth_baseline': .14, 'pitch_baseline': 3}})
        service = self.service()
        self.assertEqual(service.status()['sensitivity'], 'high')
        self.assertFalse(service.status()['alerts']['sound'])
        self.assertEqual(service._config.eye_baseline, .31)
        self.assertEqual(service._config.mouth_baseline, .14)
        self.assertEqual(service._config.pitch_baseline, 3)
        self.assertFalse(service.status()['camera_consent'])
        self.assertFalse(service.status()['share_status_consent'])
        self.assertEqual(self.cameras, [])
        persisted = json.loads((Path(self.directory.name) / 'service-settings.json').read_text())
        self.assertNotIn('autostart', persisted)
        self.assertNotIn('camera', persisted)
        write_private(legacy, {'sensitivity': 'low', 'sound': True})
        reloaded = self.service()
        self.assertEqual(reloaded.status()['sensitivity'], 'high')
        self.assertEqual(reloaded._config.eye_baseline, .31)

    def test_invalid_legacy_calibration_is_not_migrated(self):
        write_private(Path(self.directory.name) / 'settings.json',
                      {'calibration': {'eye_baseline': 'bad'}, 'autostart': True})
        service = self.service()
        self.assertEqual(service._config.eye_baseline, .28)
        self.assertFalse(service.status()['camera_consent'])
        self.assertFalse((Path(self.directory.name) / 'service-settings.json').exists())

    @unittest.skipIf(os.name == 'nt', 'POSIX private legacy file validation')
    def test_insecure_legacy_file_is_not_migrated(self):
        legacy = Path(self.directory.name) / 'settings.json'
        legacy.write_text('{"sensitivity": "high", "sound": false}')
        legacy.chmod(0o644)
        service = self.service()
        self.assertEqual(service.status()['sensitivity'], 'normal')
        self.assertFalse((Path(self.directory.name) / 'service-settings.json').exists())

    def test_consent_defaults_deny_and_start_never_opens_camera(self):
        service = self.service()
        self.assertFalse(service.status()['camera_consent'])
        self.assertFalse(service.status()['share_status_consent'])
        with self.assertRaises(PermissionError):
            service.start()
        self.assertEqual(self.cameras, [])

    def test_single_worker_stop_releases_camera_and_resets_signal(self):
        service = self.service()
        service.set_camera_consent(True)
        service.start()
        self.wait_for(lambda: service.status()['state'] == State.NORMAL.value)
        service.start()
        self.assertEqual(len(self.cameras), 1)
        status = service.stop()
        self.assertTrue(self.cameras[0].closed.is_set())
        self.assertFalse(status['monitoring'])
        self.assertEqual(status['state'], State.UNRELIABLE.value)

    def test_revoke_clears_both_consents_and_releases_camera(self):
        service = self.service()
        service.set_camera_consent(True)
        service.set_share_status_consent(True)
        service.start()
        self.wait_for(lambda: bool(self.cameras))
        status = service.revoke()
        self.assertFalse(status['camera_consent'])
        self.assertFalse(status['share_status_consent'])
        self.assertFalse(status['monitoring'])
        self.assertTrue(self.cameras[0].closed.is_set())
        with self.assertRaises(PermissionError):
            service.start()

    def test_separate_local_store_revocation_is_observed_by_worker(self):
        service = self.service()
        service.set_camera_consent(True)
        service.start()
        self.wait_for(lambda: bool(self.cameras))
        ConsentStore(self.directory.name).revoke()
        self.wait_for(lambda: not service.status()['monitoring'])
        self.assertTrue(self.cameras[0].closed.is_set())

    def test_failed_camera_opens_keep_retrying_without_exposing_paths(self):
        attempts = []
        def bad_factory():
            attempts.append(1)
            raise OSError('SECRET C:/Users/name/token')
        service = self.service(bad_factory, max_camera_retries=3)
        service.set_camera_consent(True)
        service.start()
        self.wait_for(lambda: len(attempts) >= 5)
        self.assertTrue(service.status()['monitoring'])
        self.assertTrue(service.diagnostics()['retrying'])
        self.assertEqual(service.status()['error'], 'camera_unavailable')
        self.assertNotIn('SECRET', json.dumps(service.status()))

    def test_camera_exception_releases_then_recovers(self):
        attempts = []
        def factory():
            camera = Camera(self.clock, error=not attempts)
            attempts.append(camera)
            return camera
        service = self.service(factory)
        service.set_camera_consent(True)
        service.start()
        self.wait_for(lambda: service.status()['state'] == State.NORMAL.value)
        self.assertEqual(len(attempts), 2)
        self.assertTrue(attempts[0].closed.is_set())
        self.assertIsNone(service.status()['error'])

    def test_no_metrics_or_frames_in_status(self):
        status = self.service().status()
        self.assertEqual(set(status), {'state', 'monitoring', 'camera_consent', 'share_status_consent',
                                      'calibration', 'calibration_progress', 'sensitivity', 'alerts', 'error'})

    def test_stale_sample_immediately_downgrades_coarse_status(self):
        service = self.service()
        service.set_camera_consent(True)
        # Deterministic controlled sample ingestion, with no physical camera.
        service._monitoring = True
        service._consume(Sample(0, .28, .1, 0))
        self.assertEqual(service.status()['state'], State.NORMAL.value)
        self.clock.advance(1)
        self.assertEqual(service.status()['state'], State.UNRELIABLE.value)

    def test_config_validation_and_persistence_contains_no_events(self):
        service = self.service()
        for kwargs in ({'sensitivity': 'bad'}, {'sound': 1}, {'visual': 'yes'}):
            with self.assertRaises(ValueError):
                service.configure(**kwargs)
        service.configure(sensitivity='high', sound=False, visual=False)
        other = self.service()
        self.assertEqual(other.status()['sensitivity'], 'high')
        self.assertEqual(other.status()['alerts'], {'sound': False, 'visual': False})
        prefs = json.loads((Path(self.directory.name)/'service-settings.json').read_text())
        self.assertEqual(set(prefs), {'sound', 'visual', 'sensitivity'})

    def test_calibration_requires_active_consented_monitor(self):
        service = self.service()
        with self.assertRaises(RuntimeError):
            service.calibrate()
        service.set_camera_consent(True)
        with self.assertRaises(RuntimeError):
            service.calibrate()

    def test_calibration_finishes_and_persists_baselines_only(self):
        service = self.service()
        service.set_camera_consent(True)
        service._monitoring = True
        service.calibrate()
        for i in range(101):
            self.clock.value = i / 10
            service._consume(Sample(i / 10, .3, .1, 4))
        self.assertEqual(service.status()['calibration'], 'complete')
        prefs = json.loads((Path(self.directory.name)/'service-settings.json').read_text())
        self.assertEqual(prefs['calibration'], {'eye_baseline': .3, 'mouth_baseline': .1, 'pitch_baseline': 4})
        self.assertNotIn('samples', prefs)
        reloaded = self.service()
        self.assertEqual(reloaded._config.eye_baseline, .3)
        self.assertEqual(reloaded._config.pitch_baseline, 4)

    def test_bad_calibration_fails_without_replacing_baselines(self):
        service = self.service()
        service.set_camera_consent(True)
        service._monitoring = True
        service.calibrate()
        for i in range(101):
            self.clock.value = i / 10
            service._consume(Sample(i / 10, 0, 0, 0, False))
        self.assertEqual(service.status()['calibration'], 'failed')
        self.assertEqual(service.status()['error'], 'calibration_insufficient_signal')
        self.assertFalse((Path(self.directory.name)/'service-settings.json').exists())

    def test_initial_normal_silent_and_alert_preferences_enforced(self):
        events = []
        service = self.service(notifier=lambda *args, **kwargs: events.append((args, kwargs)))
        service.set_camera_consent(True)
        service._consume(Sample(0, .28, .1, 0))
        self.assertEqual(events, [])
        for i in range(1, 25):
            self.clock.value = i / 10
            service._consume(Sample(i / 10, .1, .1, 0))
        self.assertTrue(any(event[1]['sound'] for event in events))
        events.clear()
        service.configure(sound=False, visual=False)
        for i in range(25, 50):
            self.clock.value = i / 10
            service._consume(Sample(i / 10, .1, .1, 0))
        self.assertEqual(events, [])

    def test_preventive_never_sounds(self):
        events = []
        service = self.service(notifier=lambda *args, **kwargs: events.append((args, kwargs)))
        service.set_camera_consent(True)
        for i in range(20):
            self.clock.value = i / 10
            service._consume(Sample(i / 10, .28, .8, 0))
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0][0][0], State.PREVENTIVE)
        self.assertEqual(events[0][1], {'sound': False, 'visual': True})

    def test_blocked_read_is_never_closed_from_stop_request_thread(self):
        entered, release, closed = threading.Event(), threading.Event(), threading.Event()
        threads = {}
        class BlockingCamera:
            def read(self, timestamp):
                threads['read'] = threading.get_ident()
                entered.set()
                release.wait(5)
                return Sample(timestamp, .28, .1, 0)
            def close(self):
                threads['close'] = threading.get_ident()
                closed.set()
        service = self.service(lambda: BlockingCamera())
        service.set_camera_consent(True)
        service.start()
        self.assertTrue(entered.wait(1))
        try:
            status = service.stop()
            self.assertFalse(closed.is_set())
            self.assertEqual(status['error'], 'camera_stop_pending')
            self.assertEqual(status['state'], State.UNRELIABLE.value)
            with self.assertRaises(RuntimeError):
                service.start()
        finally:
            release.set()
        self.assertTrue(closed.wait(1))
        self.assertEqual(threads['close'], threads['read'])
        self.assertNotEqual(threads['close'], threading.get_ident())
        self.assertIsNone(service._last_sample)

    def test_revocation_during_read_discards_result_and_notifications(self):
        entered, release, closed = threading.Event(), threading.Event(), threading.Event()
        alerts = []
        class BlockingCamera:
            def read(self, timestamp):
                entered.set()
                release.wait(2)
                return Sample(timestamp, .1, .8, 25)
            def close(self):
                closed.set()
        service = self.service(lambda: BlockingCamera(), notifier=lambda *args, **kwargs: alerts.append(args))
        service.set_camera_consent(True)
        service.start()
        self.assertTrue(entered.wait(1))
        ConsentStore(self.directory.name).revoke()
        release.set()
        self.assertTrue(closed.wait(1))
        self.assertIsNone(service._last_sample)
        self.assertEqual(alerts, [])
        self.assertEqual(service.status()['state'], State.UNRELIABLE.value)

    def test_closed_service_cannot_reopen_camera(self):
        service = self.service()
        service.set_camera_consent(True)
        service.close()
        with self.assertRaises(RuntimeError):
            service.start()


class ConsentStoreTests(unittest.TestCase):
    def test_malformed_and_non_boolean_consent_never_grants(self):
        with tempfile.TemporaryDirectory() as directory:
            store = ConsentStore(directory)
            store.path.write_text('{"camera": 1, "share_status": "true"}')
            self.assertEqual(store.get(), {'camera': False, 'share_status': False})
            with self.assertRaises(ValueError):
                store.set_camera('yes')
            with self.assertRaises(ValueError):
                store.set_share_status(1)

    @unittest.skipIf(os.name == 'nt', 'POSIX permissions test')
    def test_broad_permission_consent_file_fails_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            store = ConsentStore(directory)
            store.path.write_text('{"camera": true, "share_status": true}')
            store.path.chmod(0o644)
            self.assertEqual(store.get(), {'camera': False, 'share_status': False})

    @unittest.skipIf(os.name == 'nt', 'Symlink creation requires different privileges on Windows')
    def test_symlink_consent_file_cannot_grant_permissions(self):
        with tempfile.TemporaryDirectory() as directory:
            store = ConsentStore(directory)
            target = Path(directory) / 'target.json'
            target.write_text('{"camera": true, "share_status": true}')
            target.chmod(0o600)
            store.path.symlink_to(target)
            self.assertEqual(store.get(), {'camera': False, 'share_status': False})
            store.revoke()
            self.assertFalse(store.path.is_symlink())
            self.assertEqual(json.loads(target.read_text())['camera'], True)

    def test_camera_revocation_also_revokes_status_sharing(self):
        with tempfile.TemporaryDirectory() as directory:
            store = ConsentStore(directory)
            store.set_camera(True)
            store.set_share_status(True)
            store.set_camera(False)
            self.assertEqual(store.get(), {'camera': False, 'share_status': False})


if __name__ == '__main__':
    unittest.main()
