"""Independent local-boundary regression tests. No webcam or vendor client used."""
import http.client
import json
import os
from pathlib import Path
import tempfile
import threading
import unittest

from fatigueguard.api import LocalAPIServer
from fatigueguard.paths import private_dir, read_private, write_private
from fatigueguard.runtime import instance_lock, DaemonUnavailable
from fatigueguard.service import ConsentStore, MonitorService


class FakeService:
    def __init__(self):
        self.started = False
    def status(self):
        return {'state': 'Sin señal fiable', 'monitoring': self.started}
    def configure(self, **kwargs):
        return self.status()
    def start(self):
        raise PermissionError('Explicit local consent required')
    def stop(self):
        self.started = False
        return self.status()
    def calibrate(self):
        raise RuntimeError('Monitoring required')
    def revoke(self):
        return self.stop()
    def close(self):
        pass


class APIBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.server = LocalAPIServer(FakeService(), Path(self.temp.name))
        self.worker = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.worker.start()
    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.worker.join(2)
        self.temp.cleanup()
    def request(self, method='GET', path='/v1/status', data=None, token=True, origin=None, host=None):
        connection = http.client.HTTPConnection('127.0.0.1', self.server.server_port, timeout=2)
        headers = {'Host': host or f'127.0.0.1:{self.server.server_port}'}
        if token:
            headers['Authorization'] = 'Bearer ' + self.server.token
        if origin is not None:
            headers['Origin'] = origin
        body = None
        if data is not None:
            body = json.dumps(data)
            headers['Content-Type'] = 'application/json'
        connection.request(method, path, body, headers)
        response = connection.getresponse()
        result = response.status, json.loads(response.read())
        connection.close()
        return result
    def test_binds_only_loopback(self):
        self.assertEqual(self.server.server_address[0], '127.0.0.1')
    def test_no_unauthenticated_health_or_state(self):
        for path in ('/v1/health', '/v1/status'):
            self.assertEqual(self.request(path=path, token=False)[0], 401)
    def test_browser_origin_rejected_even_with_secret(self):
        for origin in ('https://example.com', 'null', f'http://127.0.0.1:{self.server.server_port}'):
            self.assertEqual(self.request(origin=origin)[0], 403)
    def test_dns_rebinding_host_rejected(self):
        self.assertEqual(self.request(host='attacker.example')[0], 403)
    def test_api_cannot_grant_consent(self):
        for path in ('/v1/consent', '/v1/consent/camera', '/v1/share_status'):
            self.assertIn(self.request('POST', path, {'enabled': True})[0], (400, 404))
        self.assertEqual(self.request('POST', '/v1/configure', {'camera_consent': True})[0], 400)
        self.assertEqual(self.request('POST', '/v1/start', {})[0], 403)
    def test_configure_does_not_accept_truthy_nonboolean(self):
        for field in ('sound', 'visual'):
            self.assertEqual(self.request('POST', '/v1/configure', {field: 'false'})[0], 400)
    def test_duplicate_host_and_authorization_rejected(self):
        for duplicate, expected in [('Host',403), ('Authorization',401)]:
            connection=http.client.HTTPConnection('127.0.0.1',self.server.server_port,timeout=2)
            connection.putrequest('GET','/v1/status',skip_host=True)
            connection.putheader('Host',f'127.0.0.1:{self.server.server_port}')
            connection.putheader('Authorization','Bearer '+self.server.token)
            connection.putheader(duplicate,f'127.0.0.1:{self.server.server_port}' if duplicate=='Host' else 'Bearer '+self.server.token)
            connection.endheaders()
            response=connection.getresponse()
            self.assertEqual(response.status,expected)
            response.read(); connection.close()

    def test_large_json_rejected(self):
        self.assertEqual(self.request('POST', '/v1/configure', {'sensitivity': 'x'*5000})[0], 413)


class PrivatePersistenceTests(unittest.TestCase):
    def test_private_file_modes_and_no_temporary_remains(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'secret.json'
            write_private(path, {'token': 'secret'})
            self.assertEqual(read_private(path), {'token': 'secret'})
            self.assertEqual(sorted(x.name for x in Path(directory).iterdir()), ['secret.json'])
            if os.name != 'nt':
                self.assertEqual(path.stat().st_mode & 0o777, 0o600)
    @unittest.skipIf(os.name == 'nt', 'POSIX ownership/mode check')
    def test_world_readable_secret_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'secret.json'
            write_private(path, {})
            path.chmod(0o644)
            with self.assertRaises(PermissionError):
                read_private(path)
    @unittest.skipIf(os.name == 'nt', 'POSIX symlink test; Windows junction separately unverified')
    def test_symlinked_secrets_and_ancestor_directories_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            base=Path(directory)
            target=base/'real'; target.mkdir()
            write_private(target/'consent.json',{'camera':True})
            link=base/'link'; link.symlink_to(target,target_is_directory=True)
            with self.assertRaises(ValueError):
                private_dir(link/'nested')
            with self.assertRaises(PermissionError):
                read_private(link/'consent.json')
            file_link=base/'consent-link.json';file_link.symlink_to(target/'consent.json')
            with self.assertRaises(PermissionError):
                read_private(file_link)

    def test_singleton_lock_excludes_second_owner(self):
        with tempfile.TemporaryDirectory() as directory:
            with instance_lock(directory):
                with self.assertRaises(DaemonUnavailable):
                    with instance_lock(directory):
                        self.fail('second instance acquired a live lock')
    def test_consent_defaults_false_and_revocation_clears_sharing(self):
        with tempfile.TemporaryDirectory() as directory:
            store=ConsentStore(directory)
            self.assertEqual(store.get(), {'camera': False, 'share_status': False})
            store.set_camera(True)
            store.set_share_status(True)
            store.set_camera(False)
            self.assertEqual(store.get(), {'camera': False, 'share_status': False})
    def test_monitor_start_without_consent_never_touches_camera(self):
        with tempfile.TemporaryDirectory() as directory:
            touched=[]
            service=MonitorService(directory, camera_factory=lambda: touched.append(True))
            with self.assertRaises(PermissionError):
                service.start()
            self.assertEqual(touched, [])
            service.close()


try:
    from mcp.server import MCPServer as _SDK2Server
    SDK2_AVAILABLE = True
except ImportError:
    SDK2_AVAILABLE = False


@unittest.skipUnless(SDK2_AVAILABLE, 'Official MCP 2.x runtime required')
class MCPDisclosureBoundaryTests(unittest.IsolatedAsyncioTestCase):
    class Client:
        def __init__(self, sharing):
            self.sharing = sharing
            self.calls = []
        def request(self, method, path, data=None):
            self.calls.append((method,path,data))
            return {'share_status_consent':self.sharing, 'camera_consent':True,
                    'state':'Somnolencia elevada','monitoring':True,'calibration':'idle',
                    'calibration_progress':0.,'sensitivity':'normal','alerts':{'sound':True,'visual':True},
                    'error':None,'landmarks':['PRIVATE_LANDMARKS'],'ear':.11,'frames':'PRIVATE_FRAME',
                    'event_history':['PRIVATE_EVENT']}

    async def test_tool_and_resource_hide_state_until_separate_consent(self):
        from fatigueguard.mcp_server import build_server
        client=self.Client(False)
        server=build_server(client)
        result=await server.call_tool('fatigueguard_status',{})
        payload=json.loads(result.content[0].text)
        self.assertFalse(payload['sharing_allowed'])
        self.assertNotIn('state',payload)
        resource=await server.read_resource('fatigueguard://status')
        self.assertNotIn('Somnolencia',list(resource)[0].content)
        client.sharing=True
        result=await server.call_tool('fatigueguard_status',{})
        payload=json.loads(result.content[0].text)
        self.assertTrue(payload['sharing_allowed'])
        self.assertEqual(payload['state'],'Somnolencia elevada')
        for private in ('camera_consent','landmarks','ear','frames','event_history'):
            self.assertNotIn(private,payload)
        client.sharing=False
        result=await server.call_tool('fatigueguard_status',{})
        self.assertNotIn('state',json.loads(result.content[0].text))

    async def test_no_sharing_means_no_mcp_start_or_calibration(self):
        from fatigueguard.mcp_server import build_server
        client=self.Client(False)
        server=build_server(client)
        from mcp.server.mcpserver.exceptions import ToolError
        for name in ('fatigueguard_start','fatigueguard_calibrate'):
            with self.assertRaises(ToolError):
                await server.call_tool(name,{})
        self.assertFalse(any(method=='POST' for method,_,_ in client.calls))

    async def test_mcp_stop_and_revoke_never_disclose_injected_status(self):
        from fatigueguard.mcp_server import build_server
        client=self.Client(False)
        server=build_server(client)
        for name in ('fatigueguard_stop','fatigueguard_revoke'):
            result=await server.call_tool(name,{})
            self.assertFalse(result.is_error)
            self.assertNotIn('Somnolencia',result.content[0].text)
            self.assertNotIn('PRIVATE',result.content[0].text)
