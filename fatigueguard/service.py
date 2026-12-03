"""Transport-independent local monitor. Transports must never expose consent grants.

Camera and status-sharing consent are explicit local decisions stored separately from
preferences. Status contains no frames, landmarks, event history or raw metrics.
"""
from dataclasses import asdict
import json
from pathlib import Path
import threading
import time

from .engine import Calibration, Config, Engine, State
from .settings import sanitize
from .paths import private_dir, read_private, write_private


def _read_object(path):
    try:
        value = read_private(path)
        return value if isinstance(value, dict) else {}
    except (OSError, ValueError):
        return {}


class ConsentStore:
    """Use grant setters only from a local CLI/UI; never expose them via HTTP/MCP."""
    def __init__(self, config_dir=None):
        self.path = private_dir(config_dir) / 'consent.json'
        self._lock = threading.RLock()

    def get(self):
        with self._lock:
            value = _read_object(self.path)
            return {key: value.get(key) is True for key in ('camera', 'share_status')}

    def set_camera(self, enabled):
        if type(enabled) is not bool:
            raise ValueError('El consentimiento debe ser booleano.')
        with self._lock:
            value = self.get()
            value['camera'] = enabled
            if not enabled:
                value['share_status'] = False
            write_private(self.path, value)
        return value

    def set_share_status(self, enabled):
        if type(enabled) is not bool:
            raise ValueError('El consentimiento debe ser booleano.')
        with self._lock:
            value = self.get()
            value['share_status'] = enabled
            write_private(self.path, value)
        return value

    def revoke(self):
        with self._lock:
            write_private(self.path, {'camera': False, 'share_status': False})
        return self.get()


class MonitorService:
    """One camera worker per process, with dependency injection for real unit tests.

    notifier(state, reason, *, sound, visual) is invoked for eligible alerts only.
    Lifecycle methods raise PermissionError/ValueError/RuntimeError on rejected
    requests. Camera failures are coarse status errors, never exception strings.
    """
    def __init__(self, config_dir=None, camera_factory=None, clock=time.monotonic,
                 notifier=None, poll_interval=.04, retry_delay=.5, max_camera_retries=3, max_retry_delay=30.):
        self.config_dir = private_dir(config_dir)
        self.consent = ConsentStore(self.config_dir)
        self._preferences_path = self.config_dir / 'service-settings.json'
        raw = _read_object(self._preferences_path)
        migrate_legacy = False
        if not self._preferences_path.exists() and not self._preferences_path.is_symlink():
            # Import only trusted local numeric baselines and ordinary preferences.
            # A legacy autostart setting never authorizes camera use or sharing.
            legacy = sanitize(_read_object(self.config_dir / 'settings.json'))
            raw = {key: legacy[key] for key in ('sensitivity', 'sound', 'calibration') if key in legacy}
            migrate_legacy = bool(raw)
        self._preferences = sanitize(raw)
        self._preferences['visual'] = raw.get('visual') if type(raw.get('visual')) is bool else True
        self._preferences.setdefault('sound', True)
        self._preferences.setdefault('sensitivity', 'normal')
        if migrate_legacy:
            write_private(self._preferences_path, self._preferences)
        self._config = Config(sensitivity=self._preferences['sensitivity'],
                              **self._preferences.get('calibration', {}))
        self._engine = Engine(self._config)
        self._camera_factory = camera_factory
        self._clock = clock
        self._notifier = notifier
        self._poll_interval = max(.001, float(poll_interval))
        self._retry_delay = max(.001, float(retry_delay))
        # Historical parameter now caps the exponential ramp, never the worker life.
        self._max_retries = max(1, int(max_camera_retries))
        self._max_retry_delay = max(self._retry_delay, float(max_retry_delay))
        self._diagnostics = {'camera_failures': 0, 'camera_recoveries': 0,
                             'alert_attempts': 0, 'notification_failures': 0,
                             'retrying': False}
        self._lock = threading.RLock()
        self._lifecycle = threading.RLock()
        self._stop = threading.Event()
        self._thread = None
        self._camera = None
        self._monitoring = False
        self._closed = False
        self._state = State.UNRELIABLE
        self._last_sample = None
        self._error = None
        self._calibration = None
        self._calibration_state = 'idle'
        self._calibration_started = None
        self._calibration_progress = 0.
        self._last_alert = None
        self._last_alert_state = None

    def status(self):
        consent = self.consent.get()
        with self._lock:
            stale = self._last_sample is None or self._clock() - self._last_sample > Engine.MAX_GAP
            state = self._state if self._monitoring and consent['camera'] and not stale else State.UNRELIABLE
            return {'state': state.value, 'monitoring': self._monitoring,
                    'camera_consent': consent['camera'], 'share_status_consent': consent['share_status'],
                    'calibration': self._calibration_state, 'calibration_progress': self._calibration_progress,
                    'sensitivity': self._config.sensitivity,
                    'alerts': {'sound': self._preferences['sound'], 'visual': self._preferences['visual']},
                    'error': self._error}

    def diagnostics(self):
        """Local coarse health counters only; never samples, metrics or history."""
        from .notifications import diagnostics as notification_diagnostics
        with self._lock:
            return {**self._diagnostics, 'notification_delivery': notification_diagnostics()}

    def start(self):
        with self._lifecycle:
            if self._closed:
                raise RuntimeError('El servicio está cerrado.')
            if not self.consent.get()['camera']:
                raise PermissionError('Se requiere consentimiento local explícito para la cámara.')
            if self._thread is not None and self._thread.is_alive():
                if self._stop.is_set():
                    raise RuntimeError('La cámara todavía se está deteniendo.')
                return self.status()
            with self._lock:
                self._stop = threading.Event()
                self._engine = Engine(self._config)
                self._state = State.UNRELIABLE
                self._last_sample = None
                self._error = None
                self._diagnostics['retrying'] = False
                self._monitoring = True
                self._last_alert = self._last_alert_state = None
                self._thread = threading.Thread(target=self._run, name='fatigueguard-camera', daemon=True)
                self._thread.start()
            return self.status()

    def _release_camera(self):
        with self._lock:
            camera, self._camera = self._camera, None
        if camera is not None:
            try:
                camera.close()
            except Exception:
                pass

    def stop(self):
        with self._lifecycle:
            self._stop.set()
            # Native capture/MediaPipe close belongs exclusively to its worker.
            # Closing from this request thread can race with an in-flight read.
            thread = self._thread
            if thread is not None and thread is not threading.current_thread():
                thread.join(timeout=2.)
            with self._lock:
                self._monitoring = False
                self._engine.reset()
                self._state = State.UNRELIABLE
                self._last_sample = None
                if self._calibration is not None:
                    self._calibration_state = 'cancelled'
                self._calibration = None
                self._calibration_progress = 0.
                if thread is not None and thread.is_alive():
                    self._error = 'camera_stop_pending'
            return self.status()

    def configure(self, sensitivity=None, sound=None, visual=None):
        if sensitivity is not None and sensitivity not in ('low', 'normal', 'high'):
            raise ValueError('Sensibilidad inválida.')
        for setting in (sound, visual):
            if setting is not None and type(setting) is not bool:
                raise ValueError('Las alertas deben ser booleanas.')
        with self._lock:
            new_preferences = dict(self._preferences)
            for name, value in (('sensitivity', sensitivity), ('sound', sound), ('visual', visual)):
                if value is not None:
                    new_preferences[name] = value
            write_private(self._preferences_path, new_preferences)
            self._preferences = new_preferences
            if sensitivity is not None:
                self._config = Config(sensitivity=sensitivity, **new_preferences.get('calibration', {}))
                self._engine = Engine(self._config)
                self._state = State.UNRELIABLE
                self._last_sample = None
        return self.status()

    def calibrate(self):
        with self._lock:
            if not self._monitoring or self._stop.is_set() or not self.consent.get()['camera']:
                raise RuntimeError('Iniciá el monitoreo con consentimiento local antes de calibrar.')
            if self._calibration is not None:
                raise RuntimeError('Ya hay una calibración en curso.')
            self._calibration = Calibration()
            self._calibration_started = self._clock()
            self._calibration_progress = 0.
            self._calibration_state = 'running'
            self._engine.reset()
            self._state = State.UNRELIABLE
            self._error = None
        return self.status()

    def set_camera_consent(self, enabled):
        """LOCAL UI/CLI ONLY. No HTTP route or MCP tool may invoke grants."""
        self.consent.set_camera(enabled)
        if not enabled:
            return self.stop()
        return self.status()

    def set_share_status_consent(self, enabled):
        """LOCAL UI/CLI ONLY. Status sharing is independent and off by default."""
        self.consent.set_share_status(enabled)
        return self.status()

    def revoke(self):
        self.consent.revoke()
        return self.stop()

    def close(self):
        with self._lifecycle:
            self._closed = True
            return self.stop()

    def _new_camera(self):
        if self._camera_factory is None:
            from .vision import Camera
            return Camera()
        return self._camera_factory()

    def _run(self):
        failures = 0
        try:
            while not self._stop.is_set():
                if not self.consent.get()['camera']:
                    with self._lock:
                        self._error = 'camera_consent_revoked'
                    break
                try:
                    with self._lock:
                        camera = self._camera
                    if camera is None:
                        camera = self._new_camera()
                        with self._lock:
                            if self._stop.is_set():
                                camera.close()
                                break
                            self._camera = camera
                    sample = camera.read(self._clock())
                    if self._stop.is_set():
                        break
                    if not self.consent.get()['camera']:
                        with self._lock:
                            self._error = 'camera_consent_revoked'
                        break
                    with self._lock:
                        if failures:
                            self._diagnostics['camera_recoveries'] += 1
                        self._diagnostics['retrying'] = False
                    failures = 0
                    self._consume(sample)
                except Exception:
                    failures += 1
                    self._release_camera()
                    with self._lock:
                        self._engine.reset()
                        self._state = State.UNRELIABLE
                        self._last_sample = None
                        self._error = 'camera_unavailable'
                        self._diagnostics['camera_failures'] += 1
                        self._diagnostics['retrying'] = True
                        self._last_alert = self._last_alert_state = None
                    # Retry for the whole explicitly enabled session, including USB
                    # unplug/replug. Delay is capped; stop/revoke interrupts it.
                    delay = min(self._max_retry_delay,
                                self._retry_delay * 2 ** min(failures - 1, self._max_retries))
                    self._stop.wait(delay)
                    continue
                self._stop.wait(self._poll_interval)
        finally:
            self._release_camera()
            with self._lock:
                self._monitoring = False
                self._diagnostics['retrying'] = False
                self._state = State.UNRELIABLE
                self._last_sample = None
                self._engine.reset()
                if self._error == 'camera_stop_pending':
                    self._error = None
                if self._calibration is not None:
                    self._calibration = None
                    self._calibration_state = 'cancelled'
                    self._calibration_progress = 0.

    def _consume(self, sample):
        alert = None
        with self._lock:
            if self._stop.is_set() or not self.consent.get()['camera']:
                return
            now = self._clock()
            self._last_sample = now
            self._error = None
            if self._calibration is not None:
                self._calibration.add(sample)
                elapsed = max(0., now - self._calibration_started)
                self._calibration_progress = min(1., elapsed / 10.)
                self._state = State.UNRELIABLE
                if elapsed >= 10:
                    try:
                        config = self._calibration.finish(self._config.sensitivity)
                        preferences = dict(self._preferences)
                        preferences['calibration'] = {k: v for k, v in asdict(config).items() if k != 'sensitivity'}
                        write_private(self._preferences_path, preferences)
                        self._preferences, self._config = preferences, config
                        self._engine = Engine(config)
                        self._calibration_state = 'complete'
                    except ValueError:
                        self._calibration_state = 'failed'
                        self._error = 'calibration_insufficient_signal'
                    except OSError:
                        self._calibration_state = 'failed'
                        self._error = 'preferences_unavailable'
                    self._calibration = None
                return
            result = self._engine.update(sample)
            self._state = result.state
            if result.state in (State.NORMAL, State.UNRELIABLE):
                # A genuinely recovered/new signal starts a new alert episode.
                self._last_alert = self._last_alert_state = None
            if result.state in (State.PREVENTIVE, State.FATIGUE, State.DROWSY):
                severity = {State.PREVENTIVE: 1, State.FATIGUE: 2, State.DROWSY: 3}
                previous_severity = severity.get(self._last_alert_state, 0)
                escalated = severity[result.state] > previous_severity
                if severity[result.state] < previous_severity:
                    # PERCLOS may retain fatigue after eyes reopen. Track the
                    # lower current level so another closure still escalates.
                    self._last_alert_state = result.state
                if (result.prolonged_eye_closure_event or escalated
                        or self._last_alert is None or now - self._last_alert >= 30):
                    sound = self._preferences['sound'] and result.state in (State.FATIGUE, State.DROWSY)
                    visual = self._preferences['visual']
                    if sound or visual:
                        alert = (result.state, result.reason, sound, visual)
                    self._last_alert, self._last_alert_state = now, result.state
        if alert and self._notifier and not self._stop.is_set() and self.consent.get()['camera']:
            try:
                with self._lock:
                    self._diagnostics['alert_attempts'] += 1
                self._notifier(alert[0], alert[1], sound=alert[2], visual=alert[3])
            except Exception:
                # A notification failure must never release or restart the camera.
                with self._lock:
                    self._diagnostics['notification_failures'] += 1
