"""Private, per-user configuration. No camera data belongs on disk."""
import json
import os
from pathlib import Path
import tempfile
from functools import lru_cache

_protected_windows = {}

def _unsafe_link(path):
    return path.is_symlink() or (hasattr(path, "is_junction") and path.is_junction())


def config_dir():
    override = os.environ.get('FATIGUEGUARD_HOME')
    if override:
        return Path(override).expanduser().absolute()
    return Path(os.environ.get('LOCALAPPDATA', str(Path.home()/'.local/share')))/'JPM-FatigueGuard'


def private_dir(path=None):
    path = Path(path) if path is not None else config_dir()
    _require_local(path)
    if any(_unsafe_link(part) for part in (path, *path.parents)):
        raise ValueError('Configuration directory must not include symbolic links')
    path.mkdir(mode=0o700, parents=True, exist_ok=True)
    if os.name == 'nt':
        _protect_windows(path, True)
    else:
        if path.stat().st_uid != os.getuid():
            raise PermissionError('Configuration directory belongs to another user')
        path.chmod(0o700)
    return path


def write_private(path, value):
    path = Path(path)
    private_dir(path.parent)
    descriptor, name = tempfile.mkstemp(prefix='.fg-', dir=path.parent)
    try:
        with os.fdopen(descriptor, 'w', encoding='utf-8') as stream:
            json.dump(value, stream, ensure_ascii=False, allow_nan=False)
        os.replace(name, path)
        if os.name != 'nt': path.chmod(0o600)
        else: _protect_windows(path, False)
    finally:
        try: os.unlink(name)
        except FileNotFoundError: pass


def read_private(path):
    path = Path(path)
    _require_local(path)
    if _unsafe_link(path): raise PermissionError('Private file must not be a symbolic link')
    if any(_unsafe_link(part) for part in path.parents): raise PermissionError('Unsafe private file parent')
    if os.name == 'nt' and path.exists(): _protect_windows(path, False)
    if os.name != 'nt' and path.exists():
        info = path.stat()
        if info.st_uid != os.getuid() or info.st_mode & 0o077:
            raise PermissionError('Private configuration permissions are too broad')
    return json.loads(path.read_text(encoding='utf-8'))


def _protect_windows(path, directory):
    """Protected DACL: current Windows identity and LocalSystem only."""
    import ctypes
    from ctypes import wintypes
    import re
    import subprocess
    info = path.stat()
    fingerprint = (info.st_ino, info.st_mtime_ns, info.st_size)
    if _protected_windows.get(str(path)) == fingerprint: return
    sid = _windows_sid()
    inheritance = 'OICI' if directory else ''
    sddl = f'D:P(A;{inheritance};FA;;;{sid})(A;{inheritance};FA;;;SY)'
    advapi = ctypes.WinDLL('advapi32', use_last_error=True)
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    descriptor = ctypes.c_void_p()
    advapi.ConvertStringSecurityDescriptorToSecurityDescriptorW.argtypes = [wintypes.LPCWSTR,wintypes.DWORD,ctypes.POINTER(ctypes.c_void_p),ctypes.c_void_p]
    advapi.GetSecurityDescriptorDacl.argtypes = [ctypes.c_void_p,ctypes.POINTER(wintypes.BOOL),ctypes.POINTER(ctypes.c_void_p),ctypes.POINTER(wintypes.BOOL)]
    advapi.SetNamedSecurityInfoW.argtypes = [wintypes.LPWSTR,wintypes.DWORD,wintypes.DWORD,ctypes.c_void_p,ctypes.c_void_p,ctypes.c_void_p,ctypes.c_void_p]
    advapi.SetNamedSecurityInfoW.restype = wintypes.DWORD
    kernel.LocalFree.argtypes = [ctypes.c_void_p]
    if not advapi.ConvertStringSecurityDescriptorToSecurityDescriptorW(sddl,1,ctypes.byref(descriptor),None):
        raise PermissionError('Cannot prepare Windows private permissions')
    try:
        present=wintypes.BOOL(); defaulted=wintypes.BOOL(); acl=ctypes.c_void_p()
        if not advapi.GetSecurityDescriptorDacl(descriptor,ctypes.byref(present),ctypes.byref(acl),ctypes.byref(defaulted)):
            raise PermissionError('Cannot read private DACL')
        result=advapi.SetNamedSecurityInfoW(str(path),1,0x80000004,None,None,acl,None)
        if result: raise PermissionError('Cannot secure private Windows configuration')
        _protected_windows[str(path)] = fingerprint
    finally: kernel.LocalFree(descriptor)


@lru_cache(maxsize=1)
def _windows_sid():
    import subprocess
    import re
    user = subprocess.check_output(['whoami','/user','/fo','csv','/nh'],
        creationflags=subprocess.CREATE_NO_WINDOW,text=True)
    sid = re.search(r'S-1-5-[0-9-]+',user)
    if not sid: raise PermissionError('Cannot determine Windows identity')
    return sid.group()


def _require_local(path):
    if os.name == 'nt':
        import ctypes
        if path.drive.startswith('\\\\'):
            raise PermissionError('Private configuration requires a local Windows drive')
        drive_type = ctypes.windll.kernel32.GetDriveTypeW
        drive_type.argtypes = [ctypes.c_wchar_p]
        drive_type.restype = ctypes.c_uint
        if drive_type(str(path.absolute().anchor)) == 4:
            raise PermissionError('Private configuration requires a local Windows drive')
