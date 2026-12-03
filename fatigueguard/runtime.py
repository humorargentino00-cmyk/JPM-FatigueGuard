"""Single per-user daemon, local bearer credential and proxy-free loopback client."""
import contextlib
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import time
import urllib.error
import urllib.request
from .paths import config_dir, private_dir, read_private, write_private


class DaemonUnavailable(RuntimeError):
    pass


@contextlib.contextmanager
def instance_lock(directory=None):
    directory = private_dir(directory)
    path = directory/'daemon.lock'
    if path.is_symlink(): raise PermissionError('Unsafe daemon lock')
    with path.open('a+b') as handle:
        if os.name == 'nt':
            import msvcrt
            try:
                handle.seek(0, 2)
                if handle.tell() == 0:
                    handle.write(b'0'); handle.flush()
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            except OSError: raise DaemonUnavailable('A daemon is already running') from None
        else:
            import fcntl
            try: fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError: raise DaemonUnavailable('A daemon is already running') from None
        try: yield
        finally:
            if os.name == 'nt':
                handle.seek(0); msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
            else: fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


def get_token(directory=None, *, rotate=False):
    directory = private_dir(directory)
    path = directory/'api-token.json'
    if path.exists() and not rotate:
        value = read_private(path)
        token = value.get('token') if isinstance(value, dict) else None
        if not isinstance(token, str) or len(token) < 40: raise ValueError('Invalid local API token')
        return token
    token = secrets.token_urlsafe(32)
    write_private(path, {'token': token})
    return token


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError('Redirects are forbidden for the local API')


class LocalClient:
    def __init__(self, directory=None, timeout=5):
        self.directory = Path(directory) if directory else config_dir()
        self.timeout = timeout
        self.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect())

    def request(self, method, path, data=None):
        if not path.startswith('/v1/') or '?' in path: raise ValueError('Invalid local API path')
        try:
            endpoint = read_private(self.directory/'runtime.json')
            port = endpoint.get('port')
            if type(port) is not int or not 1 <= port <= 65535: raise ValueError('Invalid daemon port')
            token = endpoint.get('token')
            if not isinstance(token, str) or len(token) < 40: raise ValueError('Invalid private runtime credential')
            body = None if data is None else json.dumps(data, allow_nan=False).encode()
            request = urllib.request.Request(f'http://127.0.0.1:{port}'+path, data=body, method=method,
                headers={'Authorization': 'Bearer '+token, 'Content-Type': 'application/json'})
            with self.opener.open(request, timeout=self.timeout) as response:
                return json.loads(response.read(65536))
        except urllib.error.HTTPError as error:
            try: detail = json.loads(error.read(8192)).get('error', 'Local request rejected')
            except (ValueError, AttributeError): detail = 'Local request rejected'
            raise ValueError(detail) from None
        except (FileNotFoundError, urllib.error.URLError, TimeoutError, ConnectionError, OSError) as error:
            raise DaemonUnavailable('Local FatigueGuard daemon is not available') from error


def command_prefix():
    if getattr(sys, 'frozen', False):
        # Windowless desktop launcher shares resources but CLI/MCP needs real stdio.
        executable = Path(sys.executable)
        if executable.stem == 'fatigueguard-desktop':
            executable = executable.with_name('fatigueguard.exe')
        return [str(executable)]
    return [sys.executable, '-m', 'fatigueguard']


def ensure_daemon(directory=None, timeout=20):
    directory = private_dir(directory)
    client = LocalClient(directory)
    try:
        client.request('GET', '/v1/health')
        return client
    except DaemonUnavailable: pass
    environment = os.environ.copy()
    environment['FATIGUEGUARD_HOME'] = str(directory)
    kwargs = dict(stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                  env=environment, close_fds=True)
    if os.name == 'nt':
        kwargs['creationflags'] = subprocess.CREATE_NO_WINDOW | subprocess.DETACHED_PROCESS
    else: kwargs['start_new_session'] = True
    process = subprocess.Popen(command_prefix()+['daemon'], **kwargs)
    deadline = time.monotonic()+timeout
    while time.monotonic() < deadline:
        try:
            client.request('GET', '/v1/health')
            return client
        except DaemonUnavailable:
            if process.poll() not in (None, 0):
                # Another simultaneous launcher may have won the instance lock.
                time.sleep(.1)
            else: time.sleep(.05)
    raise DaemonUnavailable('Daemon startup failed; run fatigueguard daemon in a terminal for diagnostics')


def stop_daemon(directory=None, timeout=12):
    directory = Path(directory) if directory else config_dir()
    try: endpoint=read_private(directory/'runtime.json')
    except FileNotFoundError: return {'stopping':False,'already_stopped':True}
    try:
        result=LocalClient(directory).request('POST','/v1/shutdown',{})
    except DaemonUnavailable:
        # A crashed process can leave publication behind. Only the OS lock,
        # never a PID guess, proves it is safe to remove stale publication.
        with instance_lock(directory):
            (directory/'runtime.json').unlink(missing_ok=True)
        return {'stopping': False, 'already_stopped': True, 'stale_publication_removed': True}
    deadline=time.monotonic()+timeout
    while (directory/'runtime.json').exists() and time.monotonic()<deadline:
        time.sleep(.05)
    if (directory/'runtime.json').exists(): raise DaemonUnavailable('Daemon shutdown timed out')
    if os.name=='nt':
        import ctypes
        from ctypes import wintypes
        kernel=ctypes.WinDLL('kernel32',use_last_error=True)
        kernel.OpenProcess.argtypes=[wintypes.DWORD,wintypes.BOOL,wintypes.DWORD]
        kernel.OpenProcess.restype=wintypes.HANDLE
        kernel.WaitForSingleObject.argtypes=[wintypes.HANDLE,wintypes.DWORD]
        kernel.CloseHandle.argtypes=[wintypes.HANDLE]
        handle=kernel.OpenProcess(0x00100000,False,endpoint.get('pid',0))
        if handle:
            try:
                if kernel.WaitForSingleObject(handle,5000)==258:
                    raise DaemonUnavailable('Daemon process has not exited')
            finally: kernel.CloseHandle(handle)
    return result
