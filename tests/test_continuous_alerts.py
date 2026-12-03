"""Deterministic regression checks; none uses a physical webcam or notification."""
import json
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

from fatigueguard.engine import Sample, State
from fatigueguard.service import MonitorService
from fatigueguard import notifications


class ContinuousTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.now = 0.
        self.alerts = []
        self.service = MonitorService(self.tmp.name, clock=lambda: self.now,
                                      notifier=lambda *a, **k: self.alerts.append((a, k)))
        self.service.set_camera_consent(True)

    def tearDown(self):
        self.service.close()
        self.tmp.cleanup()

    def feed(self, seconds, ear=.28, reliable=True):
        for _ in range(round(seconds * 10)):
            self.now += .1
            self.service._consume(Sample(self.now, ear, .1, 0., reliable))

    def test_new_episode_rearms_before_thirty_seconds(self):
        self.feed(1)
        self.feed(2.5, .1)
        first = sum(a[0][0] == State.DROWSY for a in self.alerts)
        self.assertEqual(first, 1)
        self.feed(6)  # engine's five-second recovery hysteresis
        self.assertEqual(self.service._state, State.NORMAL)
        self.feed(2.5, .1)
        self.assertLess(self.now, 30)
        self.assertEqual(sum(a[0][0] == State.DROWSY for a in self.alerts), 2)

    def test_new_closure_alerts_even_with_residual_perclos_fatigue(self):
        self.feed(20)
        self.feed(6, .1)
        self.feed(6)
        self.assertIn(self.service._state, (State.PREVENTIVE, State.FATIGUE))
        count = sum(a[0][0] == State.DROWSY for a in self.alerts)
        self.feed(2.5, .1)
        self.assertEqual(sum(a[0][0] == State.DROWSY for a in self.alerts), count + 1)

    def test_second_closure_alerts_during_held_drowsy_state(self):
        self.feed(1)
        self.feed(5, .1)
        self.assertEqual(self.service._state, State.DROWSY)
        self.assertEqual(sum(a[0][0] == State.DROWSY for a in self.alerts), 1)
        self.feed(2)
        self.assertEqual(self.service._state, State.DROWSY)  # recovery hysteresis
        self.feed(5, .1)
        self.assertLess(self.now, 30)
        self.assertEqual(sum(a[0][0] == State.DROWSY for a in self.alerts), 2)

    def test_sustained_closure_repeats_without_alert_storm(self):
        self.feed(1)
        self.feed(65, .1)
        drowsy = [a for a in self.alerts if a[0][0] == State.DROWSY]
        self.assertEqual(len(drowsy), 3)
        self.assertEqual(self.service.diagnostics()['alert_attempts'], 4)  # initial fatigue + 3 drowsy

    def test_unreliable_signal_rearms_and_never_alerts_itself(self):
        self.feed(1)
        self.feed(2.5, .1)
        count = len(self.alerts)
        self.feed(.2, reliable=False)
        self.assertEqual(len(self.alerts), count)
        self.feed(2.5, .1)
        self.assertGreater(len(self.alerts), count)

    def test_notification_exception_does_not_interrupt_analysis(self):
        def fail(*args, **kwargs): raise RuntimeError('PRIVATE')
        self.service._notifier = fail
        self.feed(4, .1)
        self.assertEqual(self.service._state, State.DROWSY)
        self.assertGreater(self.service.diagnostics()['notification_failures'], 0)
        self.assertNotIn('PRIVATE', json.dumps(self.service.diagnostics()))

    def test_camera_recovers_after_more_than_old_retry_limit(self):
        attempts = []
        recovered = threading.Event()
        class Camera:
            def read(_, timestamp):
                recovered.set()
                return Sample(time.monotonic(), .28, .1, 0)
            def close(_): pass
        def factory():
            attempts.append(1)
            if len(attempts) <= 5: raise OSError('PRIVATE')
            return Camera()
        self.service.close()
        self.service = MonitorService(self.tmp.name, camera_factory=factory,
                                      retry_delay=.001, poll_interval=.001,
                                      max_retry_delay=.005, max_camera_retries=3)
        self.service.start()
        self.assertTrue(recovered.wait(2))
        self.assertEqual(len(attempts), 6)
        self.assertTrue(self.service.status()['monitoring'])
        self.assertEqual(self.service.diagnostics()['camera_failures'], 5)
        self.assertNotIn('PRIVATE', json.dumps(self.service.diagnostics()))

    def test_stop_interrupts_long_camera_backoff(self):
        failed = threading.Event()
        def factory():
            failed.set()
            raise OSError('camera disconnected')
        self.service.close()
        self.service = MonitorService(self.tmp.name, camera_factory=factory,
                                      retry_delay=30, max_retry_delay=30)
        self.service.start()
        self.assertTrue(failed.wait(1))
        before = time.monotonic()
        self.service.stop()
        self.assertLess(time.monotonic() - before, 1)
        self.assertFalse(self.service.status()['monitoring'])


class NotificationSchedulingTests(unittest.TestCase):
    def test_dispatcher_does_not_apply_second_cooldown(self):
        events = []
        done = threading.Event()
        def sink(*args):
            events.append(args)
            if len(events) == 2: done.set()
        notifications.set_visual_notifier(sink)
        try:
            with patch.object(notifications.sys, 'platform', 'win32'):
                notifications.notify(State.DROWSY, 'fixed', sound=False)
                notifications.notify(State.DROWSY, 'fixed', sound=False)
                self.assertTrue(done.wait(1))
            self.assertEqual(len(events), 2)
        finally:
            notifications.set_visual_notifier(None)

    def test_async_failure_is_counted_without_exception_details(self):
        before = notifications.diagnostics()['failures']
        event = threading.Event()
        def broken(*args):
            event.set()
            raise RuntimeError('PRIVATE')
        notifications.set_visual_notifier(broken)
        try:
            with patch.object(notifications.sys, 'platform', 'win32'):
                notifications.notify(State.DROWSY, 'fixed', sound=False)
                self.assertTrue(event.wait(1))
            deadline = time.monotonic() + 1
            while notifications.diagnostics()['failures'] == before and time.monotonic() < deadline:
                time.sleep(.001)
            self.assertEqual(notifications.diagnostics()['failures'], before + 1)
            self.assertNotIn('PRIVATE', json.dumps(notifications.diagnostics()))
        finally:
            notifications.set_visual_notifier(None)


class CameraRecoveryBoundaryTests(unittest.TestCase):
    def fake_modules(self, capture, mesh_factory):
        from types import SimpleNamespace
        cv = SimpleNamespace(VideoCapture=lambda index: capture,
                             CAP_PROP_FRAME_WIDTH=3, CAP_PROP_FRAME_HEIGHT=4)
        mp = SimpleNamespace(solutions=SimpleNamespace(face_mesh=SimpleNamespace(FaceMesh=mesh_factory)))
        return {'cv2': cv, 'mediapipe': mp}

    def test_failed_open_releases_capture(self):
        from unittest.mock import Mock
        from fatigueguard.vision import Camera
        capture = Mock()
        capture.isOpened.return_value = False
        mesh_factory = Mock()
        with patch.dict('sys.modules', self.fake_modules(capture, mesh_factory)):
            with self.assertRaises(OSError): Camera()
        capture.release.assert_called_once()
        mesh_factory.assert_not_called()

    def test_mesh_initialization_failure_releases_capture(self):
        from unittest.mock import Mock
        from fatigueguard.vision import Camera
        capture = Mock()
        capture.isOpened.return_value = True
        with patch.dict('sys.modules', self.fake_modules(capture, Mock(side_effect=RuntimeError('model unavailable')))):
            with self.assertRaises(RuntimeError): Camera()
        capture.release.assert_called_once()

    def test_capture_failure_raises_for_service_recovery(self):
        from unittest.mock import Mock
        from fatigueguard.vision import Camera
        capture = Mock()
        capture.isOpened.return_value = True
        capture.read.return_value = (False, None)
        mesh = Mock()
        modules = self.fake_modules(capture, Mock(return_value=mesh))
        modules['numpy'] = Mock()
        with patch.dict('sys.modules', modules):
            camera = Camera()
            with self.assertRaises(OSError): camera.read(0.)
            mesh.process.assert_not_called()
            camera.close()
        capture.release.assert_called_once()

    def test_missing_face_does_not_reopen_valid_capture(self):
        from unittest.mock import Mock
        from types import SimpleNamespace
        from fatigueguard.vision import Camera
        capture = Mock()
        capture.isOpened.return_value = True
        capture.read.return_value = (True, SimpleNamespace(shape=(480, 640, 3)))
        mesh = Mock()
        mesh.process.return_value = SimpleNamespace(multi_face_landmarks=None)
        modules = self.fake_modules(capture, Mock(return_value=mesh))
        modules['cv2'].cvtColor = Mock(return_value='memory-only')
        modules['cv2'].COLOR_BGR2RGB = 1
        modules['numpy'] = Mock()
        with patch.dict('sys.modules', modules):
            camera = Camera()
            self.assertFalse(camera.read(0.).reliable)
            capture.release.assert_not_called()
            camera.close()


class AsyncDeliveryDiagnosticsTests(unittest.TestCase):
    def test_local_diagnostics_includes_async_native_delivery_failures(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as directory:
            service = MonitorService(directory)
            with patch('fatigueguard.notifications.diagnostics', return_value={'attempts': 4, 'failures': 2}):
                result = service.diagnostics()
            self.assertEqual(result['notification_delivery'], {'attempts': 4, 'failures': 2})
            self.assertNotIn('reason', str(result))
            service.close()


class CoreClosureEventTests(unittest.TestCase):
    def test_event_is_once_per_observed_prolonged_closure_at_every_sensitivity(self):
        from fatigueguard.engine import Config, Engine
        for sensitivity in ('low', 'normal', 'high'):
            with self.subTest(sensitivity=sensitivity):
                engine = Engine(Config(sensitivity=sensitivity))
                events = []
                t = 0.
                # Two closures, separated by less than state recovery hysteresis.
                for ear, count in ((.28, 10), (.1, 50), (.28, 20), (.1, 50)):
                    for _ in range(count):
                        t += .1
                        result = engine.update(Sample(t, ear, .1, 0))
                        if result.prolonged_eye_closure_event:
                            events.append((t, result.closed_seconds, result.state))
                self.assertEqual(len(events), 2)
                threshold = 2 / {'low': .8, 'normal': 1., 'high': 1.2}[sensitivity]
                for _, closed, state in events:
                    self.assertGreaterEqual(closed, threshold)
                    self.assertLess(closed, threshold + .11)
                    self.assertEqual(state, State.DROWSY)

    def test_unreliable_signal_cannot_retain_or_invent_closure_event(self):
        from fatigueguard.engine import Engine
        engine = Engine()
        for i in range(31):
            engine.update(Sample(i / 10, .1, .1, 0))
        self.assertFalse(engine.update(Sample(3.1, 0, 0, 0, False)).prolonged_eye_closure_event)
        self.assertFalse(engine.update(Sample(3.2, .1, .1, 0)).prolonged_eye_closure_event)
        later = [engine.update(Sample(i / 10, .1, .1, 0)) for i in range(33, 57)]
        self.assertEqual(sum(result.prolonged_eye_closure_event for result in later), 1)
