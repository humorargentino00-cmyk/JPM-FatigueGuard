"""Regression tests for no-redirect local transport and daemon credential lifetime.

Only two loopback listeners are used; no Internet request is made by these tests.
"""
import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import tempfile
import threading
import unittest

from fatigueguard.api import LocalAPIServer
from fatigueguard.paths import read_private, write_private
from fatigueguard.runtime import LocalClient


class Sink(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass
    def do_GET(self):
        self.server.hits.append((self.path,self.headers.get('Authorization')))
        body=b'{"received":true}'
        self.send_response(200)
        self.send_header('Content-Length',str(len(body)))
        self.end_headers()
        self.wfile.write(body)
    do_POST=do_GET


class Redirect(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass
    def do_GET(self):
        # Drain POST bodies before closing: otherwise Windows can reset the
        # socket before urllib sees the redirect, masking the security assertion.
        size = int(self.headers.get('Content-Length', '0'))
        if size:
            self.rfile.read(size)
        self.send_response(self.server.redirect_code)
        self.send_header('Location',self.server.target)
        self.send_header('Content-Length','0')
        self.end_headers()
    do_POST=do_GET


class NoCameraService:
    def status(self):
        return {'state':'Sin señal fiable'}
    def close(self):
        pass


class LocalTransportSecurityTests(unittest.TestCase):
    def test_redirect_never_reaches_another_listener_or_forwards_bearer(self):
        sink=ThreadingHTTPServer(('127.0.0.1',0),Sink)
        sink.hits=[]
        redirect=ThreadingHTTPServer(('127.0.0.1',0),Redirect)
        redirect.target=f'http://127.0.0.1:{sink.server_port}/collect-secret'
        workers=[threading.Thread(target=server.serve_forever,daemon=True) for server in (sink,redirect)]
        for worker in workers: worker.start()
        try:
            with tempfile.TemporaryDirectory() as directory:
                root=Path(directory)
                token='TOKEN_ONLY_FOR_LOCAL_DAEMON_'+'x'*43
                write_private(root/'api-token.json',{'token':token})
                write_private(root/'runtime.json',{'port':redirect.server_port,'token':token})
                client=LocalClient(root,timeout=2)
                for method in ('GET','POST'):
                    for code in (301,302,303,307,308):
                        redirect.redirect_code=code
                        with self.subTest(method=method,code=code):
                            with self.assertRaises(ValueError):
                                client.request(method,'/v1/status',{} if method=='POST' else None)
                self.assertEqual(sink.hits,[],'A redirect reached another service and may have forwarded the bearer')
        finally:
            for server in (redirect,sink): server.shutdown();server.server_close()
            for worker in workers: worker.join(2)

    def test_client_uses_atomic_endpoint_credential_snapshot(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            server=LocalAPIServer(NoCameraService(),root)
            server.publish()
            original_token=server.token
            worker=threading.Thread(target=server.serve_forever,daemon=True)
            worker.start()
            try:
                # Model the independent key file changing after endpoint publication.
                # A two-read client would send this other credential to the old port.
                write_private(root/'api-token.json',{'token':'different-instance-'+'x'*43})
                result=LocalClient(root).request('GET','/v1/health')
                self.assertTrue(result['local_only'])
                self.assertEqual(read_private(root/'runtime.json')['token'],original_token)
            finally:
                server.shutdown();server.server_close();worker.join(2)

    def test_new_daemon_rotates_credential_and_rejects_previous_instance(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            old=LocalAPIServer(NoCameraService(),root)
            old_token=old.token
            old.server_close()
            current=LocalAPIServer(NoCameraService(),root)
            worker=threading.Thread(target=current.serve_forever,daemon=True)
            worker.start()
            try:
                self.assertNotEqual(current.token,old_token)
                self.assertEqual(read_private(root/'api-token.json')['token'],current.token)
                for token, expected in ((old_token,401),(current.token,200)):
                    connection=http.client.HTTPConnection('127.0.0.1',current.server_port,timeout=2)
                    connection.request('GET','/v1/health',headers={'Authorization':'Bearer '+token})
                    response=connection.getresponse()
                    self.assertEqual(response.status,expected)
                    response.read();connection.close()
            finally:
                current.shutdown();current.server_close();worker.join(2)
