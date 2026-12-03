"""Optional native notifications, independent of the AI client and any main GUI."""
import os
import shutil
import subprocess
import sys
import threading
from .engine import State

_lock = threading.Lock()
_visual_notifier = None
_delivery = {'attempts': 0, 'failures': 0}
_visual_active = threading.Event()


def capabilities():
    if sys.platform == 'win32': return {'visual': True, 'sound': True, 'physical_tested': False}
    if sys.platform == 'darwin': return {'visual': bool(shutil.which('osascript')), 'sound': bool(shutil.which('osascript')), 'physical_tested': False}
    return {'visual': bool(shutil.which('notify-send')), 'sound': bool(shutil.which('canberra-gtk-play')), 'physical_tested': False}


def set_visual_notifier(callback):
    """Register the local tray balloon sink; None restores native fallback."""
    global _visual_notifier
    with _lock:
        _visual_notifier = callback


def diagnostics():
    with _lock:
        return dict(_delivery)


def _windows_popup(reason, title):
    """A fallback popup expires; an unattended first popup cannot block forever."""
    import ctypes
    from ctypes import wintypes
    user = ctypes.WinDLL('user32', use_last_error=True)
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    callback_type = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    user.EnumThreadWindows.argtypes = [wintypes.DWORD, callback_type, wintypes.LPARAM]
    user.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
    user.MessageBoxW.argtypes = [wintypes.HWND, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.UINT]
    tid = kernel.GetCurrentThreadId()
    # This dedicated thread owns only this one message box.
    def dismiss():
        @callback_type
        def close_window(window, unused):
            user.PostMessageW(window, 0x0010, 0, 0)  # WM_CLOSE
            return True
        user.EnumThreadWindows(tid, close_window, 0)
    timer = threading.Timer(8., dismiss)
    timer.daemon = True
    timer.start()
    try:
        user.MessageBoxW(None, reason, title, 0x40 | 0x10000)
    finally:
        timer.cancel()


def notify(state, reason, *, sound=True, visual=True):
    state = State(state)
    if state in (State.NORMAL, State.UNRELIABLE): return
    # Scheduling/repetition belongs exclusively to MonitorService. A second
    # cooldown here used to discard a valid new episode or escalation silently.
    if state == State.PREVENTIVE: sound = False
    with _lock:
        sink = _visual_notifier
        _delivery['attempts'] += 1

    def deliver():
        try:
            if sys.platform == 'win32':
                if sound:
                    import winsound
                    winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)
                if visual:
                    if sink is not None:
                        sink(reason, 'JPM-FatigueGuard — '+state.value)
                    else:
                        with _lock:
                            show_popup = not _visual_active.is_set()
                            if show_popup: _visual_active.set()
                        if show_popup:
                            try: _windows_popup(reason, 'JPM-FatigueGuard — '+state.value)
                            finally: _visual_active.clear()
            elif sys.platform == 'darwin':
                if visual:
                    # Only fixed application messages; never interpolate user input.
                    message={State.PREVENTIVE:'Take a visual break / Hacé una pausa visual',State.FATIGUE:'Take a break / Hacé una pausa',State.DROWSY:'Stop the activity and rest / Interrumpí y descansá'}[state]
                    subprocess.run(['osascript', '-e', 'display notification "'+message+'" with title "JPM-FatigueGuard"'], timeout=5, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
                if sound: subprocess.run(['osascript','-e','beep'], timeout=5, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
            else:
                if visual and shutil.which('notify-send'):
                    subprocess.run(['notify-send','--expire-time=8000','JPM-FatigueGuard — '+state.value,reason],timeout=5, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
                if sound and shutil.which('canberra-gtk-play'):
                    subprocess.run(['canberra-gtk-play','-i','dialog-warning'],timeout=5, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
        except Exception:
            # A native notification failure never stops the capture worker; only
            # an in-memory coarse counter is retained, never the reason or path.
            with _lock: _delivery['failures'] += 1
    threading.Thread(target=deliver, name='fatigueguard-alert', daemon=True).start()
