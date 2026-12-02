"""Optional native notifications, independent of the AI client and any main GUI."""
import os
import shutil
import subprocess
import sys
import threading
import time
from .engine import State

_lock = threading.Lock()
_last = {}
_visual_active = threading.Event()


def capabilities():
    if sys.platform == 'win32': return {'visual': True, 'sound': True, 'physical_tested': False}
    if sys.platform == 'darwin': return {'visual': bool(shutil.which('osascript')), 'sound': bool(shutil.which('osascript')), 'physical_tested': False}
    return {'visual': bool(shutil.which('notify-send')), 'sound': bool(shutil.which('canberra-gtk-play')), 'physical_tested': False}


def notify(state, reason, *, sound=True, visual=True):
    state = State(state)
    if state in (State.NORMAL, State.UNRELIABLE): return
    now = time.monotonic()
    with _lock:
        if now - _last.get(state, -1000) < 30: return
        _last[state] = now
    if state == State.PREVENTIVE: sound = False

    def deliver():
        try:
            if sys.platform == 'win32':
                if sound:
                    import winsound
                    winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)
                if visual and not _visual_active.is_set():
                    _visual_active.set()
                    try:
                        import ctypes
                        ctypes.windll.user32.MessageBoxW(None, reason, 'JPM-FatigueGuard — '+state.value, 0x40 | 0x10000)
                    finally: _visual_active.clear()
            elif sys.platform == 'darwin':
                if visual:
                    # Only fixed application messages; never interpolate user input.
                    message={State.PREVENTIVE:'Take a visual break / Hacé una pausa visual',State.FATIGUE:'Take a break / Hacé una pausa',State.DROWSY:'Stop the activity and rest / Interrumpí y descansá'}[state]
                    subprocess.run(['osascript', '-e', 'display notification "'+message+'" with title "JPM-FatigueGuard"'], timeout=5, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                if sound: subprocess.run(['osascript','-e','beep'], timeout=5, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            else:
                if visual and shutil.which('notify-send'):
                    subprocess.run(['notify-send','--expire-time=8000','JPM-FatigueGuard — '+state.value,reason],timeout=5, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                if sound and shutil.which('canberra-gtk-play'):
                    subprocess.run(['canberra-gtk-play','-i','dialog-warning'],timeout=5, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except (OSError, subprocess.SubprocessError): pass
    threading.Thread(target=deliver, name='fatigueguard-alert', daemon=True).start()
