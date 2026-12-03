"""Explicit opt-in user startup for an idle daemon, never a camera grant."""
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
from .runtime import command_prefix
from .paths import config_dir, write_private


def set_enabled(enabled):
    # Preserve headless idle-daemon startup on non-Windows platforms.
    command=command_prefix()+(['desktop'] if sys.platform=='win32' else ['daemon'])
    if getattr(sys, 'frozen', False):
        command=[str(Path(sys.executable).with_name('fatigueguard-desktop.exe'))]
    if sys.platform=='win32':
        import winreg
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER,r'Software\Microsoft\Windows\CurrentVersion\Run') as key:
            if enabled:
                # Registry launches a detached helper, no camera or console window.
                winreg.SetValueEx(key,'JPM-FatigueGuard',0,winreg.REG_SZ,subprocess.list2cmdline(command))
            else:
                try: winreg.DeleteValue(key,'JPM-FatigueGuard')
                except FileNotFoundError: pass
    elif sys.platform=='darwin':
        import plistlib
        path=Path.home()/'Library/LaunchAgents/org.jpmsystem.fatigueguard.plist'
        if enabled:
            path.parent.mkdir(parents=True,exist_ok=True)
            payload={'Label':'org.jpmsystem.fatigueguard','ProgramArguments':command,'RunAtLoad':True,
                     'EnvironmentVariables':{'FATIGUEGUARD_HOME':str(config_dir())}}
            path.write_bytes(plistlib.dumps(payload));path.chmod(0o600)
        else: path.unlink(missing_ok=True)
    elif sys.platform.startswith('linux'):
        import shutil
        if not shutil.which('systemctl'): raise OSError('User systemd is unavailable; configure your session manager manually')
        path=Path.home()/'.config/systemd/user/fatigueguard.service'
        if enabled:
            path.parent.mkdir(parents=True,exist_ok=True)
            # systemd strings are quoted separately, with %% for literal percent.
            quote=lambda value:json.dumps(value).replace('%','%%')
            text='[Unit]\nDescription=JPM-FatigueGuard idle local daemon\n[Service]\nExecStart='+ ' '.join(quote(x) for x in command)+'\nEnvironment='+quote('FATIGUEGUARD_HOME='+str(config_dir()))+'\n[Install]\nWantedBy=default.target\n'
            path.write_text(text);path.chmod(0o600)
            subprocess.run(['systemctl','--user','daemon-reload'],check=True,capture_output=True)
            subprocess.run(['systemctl','--user','enable','fatigueguard.service'],check=True,capture_output=True)
        else:
            if not path.exists(): return
            subprocess.run(['systemctl','--user','disable','fatigueguard.service'],check=True,capture_output=True)
            path.unlink(missing_ok=True)
            subprocess.run(['systemctl','--user','daemon-reload'],check=True,capture_output=True)
    else: raise OSError('Automatic startup is not supported on this platform')
