import json
import math
import os
from pathlib import Path
import sys


def settings_path():
    return Path(os.environ.get('LOCALAPPDATA',str(Path.home()/'.local/share')))/'JPM-FatigueGuard'/'settings.json'


def sanitize(value):
    """Ignore malformed/unknown persisted input rather than killing the camera worker."""
    if not isinstance(value, dict):
        return {}
    clean = {}
    if value.get('sensitivity') in ('low', 'normal', 'high'):
        clean['sensitivity'] = value['sensitivity']
    for key in ('sound', 'autostart'):
        if type(value.get(key)) is bool:
            clean[key] = value[key]
    calibration = value.get('calibration')
    if isinstance(calibration, dict):
        bounds = {'eye_baseline': (.05, 1), 'mouth_baseline': (0, 2), 'pitch_baseline': (-90, 90)}
        valid = {}
        for key, (low, high) in bounds.items():
            if key not in calibration:
                continue
            number = calibration[key]
            if type(number) not in (float, int) or not low <= number <= high or not math.isfinite(number):
                break
            valid[key] = number
        else:
            if valid:
                clean['calibration'] = valid
    return clean


def load():
    try:
        value=json.loads(settings_path().read_text(encoding='utf-8'))
        return sanitize(value)
    except (OSError,ValueError):
        return {}


def save(value):
    path=settings_path()
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix('.tmp')
    tmp.write_text(json.dumps(value,indent=2),encoding='utf-8')
    tmp.replace(path)


def set_autostart(enabled):
    if sys.platform != 'win32':
        if enabled: raise OSError('El inicio automático requiere Windows.')
        return
    import winreg
    if not getattr(sys,'frozen',False):
        raise OSError('El inicio automático requiere la aplicación instalada.')
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER,r'Software\Microsoft\Windows\CurrentVersion\Run') as key:
        if enabled:
            winreg.SetValueEx(key,'JPM-FatigueGuard',0,winreg.REG_SZ,'"'+sys.executable+'" --background')
        else:
            try: winreg.DeleteValue(key,'JPM-FatigueGuard')
            except FileNotFoundError: pass
