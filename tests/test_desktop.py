import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock

from fatigueguard.desktop import DesktopController, self_test, stop_desktop
from fatigueguard.paths import write_private, read_private
from fatigueguard.runtime import DaemonUnavailable, instance_lock


class FakeClient:
    def __init__(self, directory):
        self.directory = Path(directory)
        self.calls = []
        self.monitoring = False
        self.epoch = 'first-token'
        self.unavailable = False
        self.publish()

    def publish(self):
        write_private(self.directory / 'runtime.json', {'token': self.epoch})

    def request(self, method, path, data=None):
        self.calls.append((method, path, data))
        if self.unavailable:
            raise DaemonUnavailable()
        if path == '/v1/start':
            self.monitoring = True
        if path == '/v1/stop':
            self.monitoring = False
        if path == '/v1/diagnostics':
            return {'camera_retries': 0}
        return {'monitoring': self.monitoring, 'state': 'Normal', 'error': None}


class DesktopTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name)
        self.client = FakeClient(self.path)
        self.controller = DesktopController(self.path, connect=lambda _: self.client)

    def starts(self):
        return [call for call in self.client.calls if call[1] == '/v1/start']

    def test_first_launch_never_grants_or_starts(self):
        self.controller.initialize()
        self.assertFalse(self.starts())
        self.assertEqual(self.controller.consent.get(), {'camera': False, 'share_status': False})

    def test_camera_dialog_refusal_prevents_start(self):
        prompt = Mock(return_value=False)
        self.assertFalse(self.controller.resume(prompt))
        prompt.assert_called_once()
        self.assertFalse(self.starts())
        self.assertFalse(self.controller.consent.get()['camera'])

    def test_camera_grant_is_local_and_sharing_stays_off(self):
        self.assertTrue(self.controller.resume(lambda: True))
        self.assertTrue(self.starts())
        self.assertEqual(self.controller.consent.get(), {'camera': True, 'share_status': False})

    def test_existing_consent_does_not_require_regrant_for_manual_resume(self):
        self.controller.consent.set_camera(True)
        prompt = Mock(side_effect=AssertionError('Unexpected prompt'))
        self.controller.resume(prompt)
        self.assertTrue(self.starts())

    def test_consent_alone_never_auto_resumes(self):
        self.controller.consent.set_camera(True)
        self.controller._save(desired_monitoring=True)
        self.controller.initialize()
        self.assertFalse(self.starts())
        self.assertFalse(read_private(self.controller.path)['desired_monitoring'])

    def test_resume_requires_both_opt_in_and_camera_consent(self):
        self.controller._save(resume_on_launch=True, desired_monitoring=True)
        self.controller.initialize()
        self.assertFalse(self.starts())

    def test_opted_in_prior_session_resumes(self):
        self.controller.consent.set_camera(True)
        self.controller._save(resume_on_launch=True, desired_monitoring=True)
        self.controller.initialize()
        self.assertEqual(len(self.starts()), 1)

    def test_recovery_after_initial_connection_failure(self):
        self.controller.consent.set_camera(True)
        self.controller._save(resume_on_launch=True, desired_monitoring=True)
        self.client.unavailable = True
        self.controller.initialize()
        self.assertIsNotNone(self.controller.error)
        self.client.unavailable = False
        self.controller.refresh()
        self.assertEqual(len(self.starts()), 1)
        self.assertIsNone(self.controller.error)

    def test_new_daemon_resumes_opted_in_session_once(self):
        self.controller.consent.set_camera(True)
        self.controller._save(resume_on_launch=True, desired_monitoring=True)
        self.controller.initialize()
        self.client.monitoring = False
        self.client.epoch = 'second-token'
        self.client.publish()
        self.controller.refresh()
        self.controller.refresh()
        self.assertEqual(len(self.starts()), 2)

    def test_manual_session_recovers_without_login_resume_opt_in(self):
        self.controller.initialize()
        self.assertFalse(self.controller.resume_enabled)
        self.controller.resume(lambda: True)
        self.client.monitoring = False
        self.client.epoch = 'restarted-during-active-session'
        self.client.publish()
        self.controller.refresh()
        self.controller.refresh()
        self.assertEqual(len(self.starts()), 2)
        self.assertTrue(self.client.monitoring)
        # A completely new tray process must remain idle despite the old desired flag.
        self.client.monitoring = False
        replacement = DesktopController(self.path, connect=lambda _: self.client)
        replacement.initialize()
        self.assertEqual(len(self.starts()), 2)
        self.assertFalse(self.client.monitoring)
        self.assertFalse(read_private(replacement.path)['desired_monitoring'])

    def test_manual_session_pause_prevents_recovery_without_login_opt_in(self):
        self.controller.initialize()
        self.controller.resume(lambda: True)
        self.controller.pause()
        self.client.epoch = 'restarted-after-pause'
        self.client.publish()
        self.controller.refresh()
        self.assertEqual(len(self.starts()), 1)
        self.assertFalse(self.client.monitoring)

    def test_remote_pause_is_respected(self):
        self.controller.consent.set_camera(True)
        self.controller._save(resume_on_launch=True, desired_monitoring=True)
        self.controller.initialize()
        self.client.monitoring = False
        self.controller.refresh()
        self.client.epoch = 'second-token'
        self.client.publish()
        self.controller.refresh()
        self.assertEqual(len(self.starts()), 1)
        self.assertFalse(read_private(self.controller.path)['desired_monitoring'])

    def test_pause_persists_before_service_call_even_if_offline(self):
        self.controller._save(resume_on_launch=True, desired_monitoring=True)
        self.client.unavailable = True
        with self.assertRaises(DaemonUnavailable):
            self.controller.pause()
        self.assertFalse(read_private(self.controller.path)['desired_monitoring'])

    def test_revoke_prevents_recovery_and_disables_sharing(self):
        self.controller.consent.set_camera(True)
        self.controller.consent.set_share_status(True)
        self.controller._save(resume_on_launch=True, desired_monitoring=True)
        self.controller.revoke()
        self.assertEqual(self.controller.consent.get(), {'camera': False, 'share_status': False})
        self.assertEqual(read_private(self.controller.path), {'resume_on_launch': False, 'desired_monitoring': False})

    def test_diagnostics_excludes_runtime_credentials(self):
        report = json.dumps(self.controller.diagnostics())
        self.assertNotIn('first-token', report)
        self.assertNotIn(str(self.path), report)
        self.assertIn('camera_retries', report)

    def test_stale_desktop_runtime_is_cleaned_without_waiting(self):
        write_private(self.path / 'desktop-runtime.json', {'pid': -1})
        stop_desktop(self.path, timeout=0)
        self.assertFalse((self.path / 'desktop-runtime.json').exists())

    def test_active_desktop_stop_requests_local_exit(self):
        write_private(self.path / 'desktop-runtime.json', {'pid': 123})
        with instance_lock(self.path / 'desktop-instance'):
            with self.assertRaisesRegex(RuntimeError, 'timed out'):
                stop_desktop(self.path, timeout=0)
        self.assertEqual(read_private(self.path / 'desktop-stop.json'), {'stop': True})

    def test_windowed_selftest_never_opens_camera_or_tray(self):
        report = self.path / 'smoke.json'
        self.assertEqual(self_test(report), 0)
        result = json.loads(report.read_text())
        self.assertTrue(result['passed'])
        self.assertFalse(result['camera_activated'])
        self.assertFalse(result['physical_tested'])


if __name__ == '__main__':
    unittest.main()
