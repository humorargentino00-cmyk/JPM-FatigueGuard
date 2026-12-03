"""Local tray controls. Camera authorization can only be granted by a local dialog.

No camera frames, raw measurements, or biometric histories reach this module.
Persistent resume is an independent user opt-in, never an installer side effect.
"""
import argparse
import json
import os
from pathlib import Path
import sys
import tempfile
import threading
import time

from .paths import private_dir, read_private, write_private
from .runtime import DaemonUnavailable, ensure_daemon, instance_lock, stop_daemon
from .service import ConsentStore


class DesktopController:
    def __init__(self, directory=None, connect=None):
        self.directory = private_dir(directory)
        self.path = self.directory / 'desktop-settings.json'
        self.consent = ConsentStore(self.directory)
        self.connect = connect or (lambda directory: ensure_daemon(directory, timeout=5))
        self.client = None
        self._epoch = None
        self._initialized = False
        self._active_session_requested = False
        self._lock = threading.RLock()
        self._settings = self._load()
        self.current = {'monitoring': False, 'state': 'Sin señal fiable', 'error': None}
        self.error = None

    def _load(self):
        try:
            value = read_private(self.path)
        except FileNotFoundError:
            value = {}
        if not isinstance(value, dict):
            value = {}
        return {key: value.get(key) is True for key in ('resume_on_launch', 'desired_monitoring')}

    def _save(self, **changes):
        with self._lock:
            self._settings.update(changes)
            write_private(self.path, self._settings)

    @property
    def resume_enabled(self):
        return self._settings['resume_on_launch']

    def _request(self, method, path, data=None):
        self.client = self.connect(self.directory)
        return self.client.request(method, path, data)

    def initialize(self):
        """Only a previous independent persistent-resume opt-in may start capture."""
        with self._lock:
            self._active_session_requested = (self.resume_enabled and
                self._settings['desired_monitoring'] and self.consent.get()['camera'])
            if not self.resume_enabled:
                self._save(desired_monitoring=False)
            return self.refresh(initial=True)

    def refresh(self, initial=False):
        with self._lock:
            try:
                self.current = self._request('GET', '/v1/status')
                try:
                    epoch = read_private(self.directory / 'runtime.json').get('token')
                except FileNotFoundError:
                    epoch = None
                restarted = self._epoch is not None and epoch != self._epoch
                if not self.consent.get()['camera']:
                    self._active_session_requested = False
                    self._save(desired_monitoring=False)
                if (initial or not self._initialized or restarted) and self._active_session_requested:
                    self.current = self._request('POST', '/v1/start', {})
                elif self._epoch is not None and not restarted and not self.current['monitoring']:
                    # Respect a pause/revoke requested through an alternative local client.
                    self._active_session_requested = False
                    self._save(desired_monitoring=False)
                self._epoch = epoch
                self._initialized = True
                self.error = None
            except (OSError, ValueError, RuntimeError):
                self.error = 'Servicio no disponible; reintentando / Service unavailable; retrying'
            return dict(self.current)

    def resume(self, authorize_camera):
        with self._lock:
            if not self.consent.get()['camera']:
                if not authorize_camera():
                    return False
                self.consent.set_camera(True)
            self.current = self._request('POST', '/v1/start', {})
            self._active_session_requested = True
            self._save(desired_monitoring=True)
            return True

    def pause(self):
        with self._lock:
            self._active_session_requested = False
            self._save(desired_monitoring=False)
            self.current = self._request('POST', '/v1/stop', {})
            return self.current

    def set_resume(self, enabled):
        self._save(resume_on_launch=bool(enabled))

    def calibrate(self):
        self.current = self._request('POST', '/v1/calibrate', {})

    def configure(self, **settings):
        self.current = self._request('POST', '/v1/configure', settings)

    def revoke(self):
        self._active_session_requested = False
        self._save(desired_monitoring=False, resume_on_launch=False)
        self.consent.revoke()
        self.current = self._request('POST', '/v1/stop', {})

    def diagnostics(self):
        # Deliberately no paths, bearer credentials, frames, raw ratios, or history.
        try:
            service = self._request('GET', '/v1/diagnostics')
        except (OSError, ValueError, RuntimeError):
            service = {'available': False}
        return {'desktop': 'running', 'persistent_resume': self.resume_enabled,
                'service_connection': self.error or 'ok', 'status': dict(self.current),
                'service': service}


def dialog(text, *, question=False):
    if sys.platform != 'win32':
        raise OSError('Native tray consent dialogs currently require Windows.')
    import ctypes
    flags = (0x4 | 0x20 | 0x100) if question else 0x40
    return ctypes.windll.user32.MessageBoxW(None, text, 'JPM-FatigueGuard', flags | 0x10000) == 6


def camera_notice():
    return dialog('¿Autorizás usar la cámara para detectar señales preventivas de fatiga?\n'
                  'El procesamiento ocurre en esta PC. No se graban ni envían imágenes.\n'
                  'Podés pausar o revocar desde este icono. Compartir con IA sigue desactivado.\n\n'
                  'Allow local camera monitoring? No images are recorded or sent. '
                  'AI status sharing remains off.', question=True)


def run_tray(controller):
    import pystray
    from PIL import Image, ImageDraw
    quit_event = threading.Event()
    action_lock = threading.Lock()

    def action(fn):
        def invoke(*_):
            def worker():
                if not action_lock.acquire(blocking=False):
                    return
                try:
                    fn()
                except (OSError, ValueError, RuntimeError):
                    dialog('No se pudo completar la acción. Revisá Diagnóstico y reintentá.\n'
                           'Action failed. Review Diagnostics and retry.')
                finally:
                    action_lock.release()
            threading.Thread(target=worker, daemon=True).start()
        return invoke

    def toggle_resume():
        enabled = not controller.resume_enabled
        if enabled and not dialog('¿Querés reanudar un monitoreo previamente iniciado al abrir '
                                  'FatigueGuard o recuperar el servicio tras un fallo?\n'
                                  'Esto puede activar la cámara sin una nueva pregunta. '
                                  'Requiere tu consentimiento de cámara vigente.\n'
                                  'Pausar o revocar impedirá la reanudación.\n\n'
                                  'Resume a previously started session after launch or failure?', question=True):
            return
        controller.set_resume(enabled)

    def calibrate():
        if dialog('Mirá al frente con ojos abiertos y boca relajada durante 10 segundos.\n'
                  'No cierres los ojos durante la calibración.\n\n'
                  'Look forward, eyes open and mouth relaxed for 10 seconds. ¿Comenzar?', question=True):
            if controller.resume(camera_notice):
                controller.calibrate()

    def sharing():
        if controller.consent.get()['share_status']:
            controller.consent.set_share_status(False)
        elif dialog('¿Autorizás compartir el estado resumido con asistentes de IA?\n'
                    'El asistente podría enviarlo a su proveedor en la nube. '
                    'Nunca se comparten imágenes ni medidas biométricas.\n\n'
                    'Allow coarse status sharing with AI hosts, potentially including their cloud provider?', question=True):
            controller.consent.set_share_status(True)

    def startup():
        from .startup import set_enabled
        enabled = dialog('¿Iniciar FatigueGuard al entrar a Windows?\n'
                         'La cámara solo se reanuda si habilitaste por separado '
                         'Reanudar automáticamente y dejaste una sesión iniciada.\n\n'
                         'Start the tray app at Windows sign-in?', question=True)
        set_enabled(enabled)

    def test_alert():
        from .notifications import notify
        from .engine import State
        notify(State.DROWSY, 'Prueba manual de alerta / Manual alert test', sound=True, visual=True)

    def quit_app(*_):
        quit_event.set()
        icon.stop()

    def make_image(color):
        image = Image.new('RGBA', (64, 64), (0, 0, 0, 0))
        draw = ImageDraw.Draw(image)
        draw.ellipse((6, 6, 58, 58), fill=color)
        draw.text((22, 20), 'FG', fill='white')
        return image

    item = pystray.MenuItem
    icon = pystray.Icon('JPM-FatigueGuard', make_image('#687580'), 'JPM-FatigueGuard', pystray.Menu(
        item(lambda _: 'Estado: ' + ('Pausado' if not controller.current.get('monitoring') else controller.current.get('state', 'Sin señal fiable')), lambda *_: None, enabled=False),
        item('Iniciar / Reanudar', action(lambda: controller.resume(camera_notice))),
        item('Pausar', action(controller.pause)),
        item('Calibrar (10 segundos)', action(calibrate)),
        item('Sensibilidad', pystray.Menu(*[
            item(label, action(lambda level=level: controller.configure(sensitivity=level)))
            for level, label in [('low', 'Baja'), ('normal', 'Normal'), ('high', 'Alta')]])),
        item('Alertas sonoras', action(lambda: controller.configure(sound=not controller.current.get('alerts', {}).get('sound', True))), checked=lambda _: controller.current.get('alerts', {}).get('sound', True)),
        item('Alertas visuales', action(lambda: controller.configure(visual=not controller.current.get('alerts', {}).get('visual', True))), checked=lambda _: controller.current.get('alerts', {}).get('visual', True)),
        item('Reanudar automáticamente', action(toggle_resume), checked=lambda _: controller.resume_enabled),
        item('Iniciar con Windows…', action(startup)),
        item('Compartir estado con IA…', action(sharing), checked=lambda _: controller.consent.get()['share_status']),
        item('Probar alerta', action(test_alert)),
        item('Diagnóstico', action(lambda: dialog(json.dumps(controller.diagnostics(), ensure_ascii=False, indent=2)))),
        item('Revocar consentimiento de cámara', action(controller.revoke)),
        item('Salir y detener monitoreo', quit_app)))

    def poll():
        try:
            controller.initialize()
            while not quit_event.is_set():
                if (controller.directory / 'desktop-stop.json').exists():
                    quit_app()
                    break
                status = controller.refresh()
                error = controller.error or status.get('error')
                title = ('Error: ' + str(error)) if error else ('Pausado' if not status.get('monitoring') else status.get('state', 'Sin señal fiable'))
                icon.title = ('JPM-FatigueGuard — ' + title)[:127]
                color = '#687580' if not status.get('monitoring') or error else {
                    'Normal': '#178346', 'Preventivo': '#b78b00', 'Fatiga elevada': '#d05b00',
                    'Somnolencia elevada': '#bd2020'}.get(status.get('state'), '#687580')
                icon.icon = make_image(color)
                icon.update_menu()
                quit_event.wait(2)
        finally:
            quit_app()

    def setup(_):
        icon.visible = True
        threading.Thread(target=poll, name='fatigueguard-desktop-supervisor', daemon=True).start()

    try:
        icon.run(setup)
    finally:
        quit_event.set()
        try:
            # Exit must not spawn a replacement daemon merely to stop it.
            controller._active_session_requested = False
            controller._save(desired_monitoring=False)
            if controller.client is not None:
                controller.client.request('POST', '/v1/stop', {})
            stop_daemon(controller.directory, timeout=5)
        except (OSError, ValueError, RuntimeError):
            pass


def stop_desktop(directory=None, timeout=15):
    directory = private_dir(directory)
    runtime = directory / 'desktop-runtime.json'
    if not runtime.exists():
        return
    try:
        with instance_lock(directory / 'desktop-instance'):
            runtime.unlink(missing_ok=True)
            (directory / 'desktop-stop.json').unlink(missing_ok=True)
            return
    except DaemonUnavailable:
        pass
    write_private(directory / 'desktop-stop.json', {'stop': True})
    deadline = time.monotonic() + timeout
    while runtime.exists() and time.monotonic() < deadline:
        time.sleep(.1)
    if runtime.exists():
        raise RuntimeError('Desktop shutdown timed out')


def self_test(report):
    """Frozen-entry smoke only: never opens a tray, camera, or consent dialog."""
    with tempfile.TemporaryDirectory() as directory:
        controller = DesktopController(directory, connect=lambda *_: (_ for _ in ()).throw(DaemonUnavailable()))
        tray_import = None
        if sys.platform == 'win32':
            import pystray
            from PIL import Image
            tray_import = bool(pystray.Icon and Image.new)
        checks = {'resume_defaults_off': not controller.resume_enabled,
                  'camera_defaults_off': not controller.consent.get()['camera'],
                  'sharing_defaults_off': not controller.consent.get()['share_status'],
                  'disconnected_controller_safe': controller.refresh()['monitoring'] is False}
    if tray_import is not None:
        checks['tray_dependencies_importable'] = tray_import
    payload = {'passed': all(checks.values()), 'checks': checks, 'physical_tested': False,
               'tray_interaction_tested': False, 'camera_activated': False}
    Path(report).write_text(json.dumps(payload, indent=2), encoding='utf-8')
    return 0 if payload['passed'] else 1


def main(argv=None):
    parser = argparse.ArgumentParser(prog='fatigueguard-desktop')
    parser.add_argument('--stop', action='store_true')
    parser.add_argument('--self-test', metavar='REPORT')
    args = parser.parse_args(argv)
    if args.self_test:
        return self_test(args.self_test)
    if args.stop:
        stop_desktop()
        return 0
    directory = private_dir()
    # Separate OS lock: duplicate tray launches never create duplicate camera workers.
    try:
        with instance_lock(directory / 'desktop-instance'):
            (directory / 'desktop-stop.json').unlink(missing_ok=True)
            write_private(directory / 'desktop-runtime.json', {'pid': os.getpid()})
            try:
                run_tray(DesktopController(directory))
            finally:
                (directory / 'desktop-runtime.json').unlink(missing_ok=True)
                (directory / 'desktop-stop.json').unlink(missing_ok=True)
    except DaemonUnavailable:
        return 0
    except (OSError, ValueError, RuntimeError, ImportError):
        write_private(directory / 'desktop-error.json', {'error': 'desktop_start_failed'})
        dialog('FatigueGuard no pudo abrirse. Cerrá la aplicación y volvé a abrirla desde Inicio. '
               'Si continúa, reinstalá la candidata y conservá este aviso para el diagnóstico.\n'
               'FatigueGuard could not start. Reopen it from Start; reinstall if this persists.')
        return 1
    return 0
