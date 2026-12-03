"""Authenticated local API. It cannot grant camera or assistant-sharing consent."""
import hmac
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import threading
from pathlib import Path
from . import __version__
from .paths import private_dir, write_private
from .runtime import instance_lock, get_token


class LocalAPIServer(ThreadingHTTPServer):
    daemon_threads = True
    block_on_close = False
    allow_reuse_address = False

    def __init__(self, service, directory, port=0):
        self.service = service
        self.directory = private_dir(directory)
        # The OS singleton lock surrounds construction in the daemon entry.
        # Drop stale publication, then rotate credentials; port+token publish atomically.
        (self.directory/'runtime.json').unlink(missing_ok=True)
        self.token = get_token(self.directory, rotate=True)
        super().__init__(('127.0.0.1', port), Handler)
        self.stopping = threading.Event()

    def publish(self):
        import os
        write_private(self.directory/'runtime.json', {'port': self.server_port, 'pid': os.getpid(), 'version': __version__, 'token': self.token})

    def server_close(self):
        super().server_close()
        self.service.close()
        try: (self.directory/'runtime.json').unlink()
        except FileNotFoundError: pass


class Handler(BaseHTTPRequestHandler):
    server_version = 'FatigueGuard'
    sys_version = ''

    def setup(self):
        super().setup()
        self.connection.settimeout(5)

    def log_message(self, *_): pass

    def reply(self, code, data):
        payload = json.dumps(data, ensure_ascii=False, allow_nan=False).encode()
        self.send_response(code)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(payload)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.end_headers()
        self.wfile.write(payload)

    def authorized(self):
        host = f'127.0.0.1:{self.server.server_port}'
        if len(self.headers.get_all('Host', [])) != 1 or self.headers.get('Host') != host or self.headers.get('Origin') is not None:
            self.reply(403, {'error': 'Browser origins and non-loopback hosts are not allowed'})
            return False
        if not self.headers.get('Authorization','').isascii():
            self.reply(401, {'error': 'Invalid authorization header'}); return False
        if len(self.headers.get_all('Authorization', [])) != 1 or not hmac.compare_digest(
                self.headers.get('Authorization', ''), 'Bearer '+self.server.token):
            self.reply(401, {'error': 'Local bearer token required'})
            return False
        return True

    def do_GET(self):
        if not self.authorized(): return
        if self.path == '/v1/health':
            self.reply(200, {'name': 'JPM-FatigueGuard', 'version': __version__, 'local_only': True})
        elif self.path == '/v1/status': self.reply(200, self.server.service.status())
        elif self.path == '/v1/diagnostics': self.reply(200, self.server.service.diagnostics())
        elif self.path == '/v1/openapi.json':
            path = Path(__file__).with_name('openapi.json')
            self.reply(200, json.loads(path.read_text()))
        else: self.reply(404, {'error': 'Unknown endpoint'})

    def do_POST(self):
        if not self.authorized(): return
        try:
            if self.headers.get('Transfer-Encoding'): raise ValueError('Chunked bodies are not supported')
            lengths = self.headers.get_all('Content-Length', [])
            if len(lengths) != 1: raise ValueError('One Content-Length is required')
            size = int(lengths[0])
            if not 0 <= size <= 4096:
                self.reply(413, {'error': 'Body exceeds 4096 bytes'}); return
            if self.headers.get_content_type() != 'application/json':
                self.reply(415, {'error': 'JSON content required'}); return
            data = json.loads(self.rfile.read(size) or b'{}', parse_constant=lambda _: (_ for _ in ()).throw(ValueError('Nonfinite JSON')))
            if not isinstance(data, dict): raise ValueError('Expected JSON object')
            if self.path == '/v1/configure':
                if set(data)-{'sensitivity','sound','visual'}: raise ValueError('Unknown configuration field')
                for field in ('sound','visual'):
                    if field in data and type(data[field]) is not bool: raise ValueError(field+' must be boolean')
                if 'sensitivity' in data and data['sensitivity'] not in ('low','normal','high'):
                    raise ValueError('Invalid sensitivity')
                result = self.server.service.configure(**data)
            else:
                if data: raise ValueError('This endpoint accepts an empty object only')
                actions = {'/v1/start':self.server.service.start, '/v1/stop':self.server.service.stop,
                           '/v1/calibrate':self.server.service.calibrate, '/v1/revoke':self.server.service.revoke}
                if self.path == '/v1/shutdown':
                    self.reply(200, {'stopping': True})
                    threading.Thread(target=self.server.shutdown, daemon=True).start()
                    return
                if self.path not in actions:
                    self.reply(404, {'error': 'Unknown endpoint'}); return
                result = actions[self.path]()
            self.reply(200, result)
        except PermissionError as error: self.reply(403, {'error': str(error)})
        except (ValueError, TypeError, UnicodeError, json.JSONDecodeError) as error:
            self.reply(400, {'error': str(error)})
        except RuntimeError as error: self.reply(409, {'error': str(error)})

    def do_OPTIONS(self): self.reply(403, {'error': 'Browser access is disabled'})


def run_daemon(directory=None, port=0):
    from .service import MonitorService
    from .notifications import notify
    directory = private_dir(directory)
    with instance_lock(directory):
        service = MonitorService(config_dir=directory, notifier=notify)
        server = LocalAPIServer(service, directory, port)
        server.publish()
        try: server.serve_forever(poll_interval=.1)
        except KeyboardInterrupt: pass
        finally: server.server_close()
