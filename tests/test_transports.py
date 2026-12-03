"""Real official SDK subprocess tests, never a webcam or vendor simulation."""
import asyncio
import json
import os
from pathlib import Path
import sys
import tempfile
import threading
import unittest
from mcp import Client, StdioServerParameters
from fatigueguard.api import LocalAPIServer
from fatigueguard.runtime import LocalClient, instance_lock
from fatigueguard.service import MonitorService, ConsentStore


class TransportTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.directory=Path(self.tmp.name)
        def forbidden_camera(): raise AssertionError('Camera must not open in transport test')
        self.service=MonitorService(config_dir=self.directory,camera_factory=forbidden_camera)
        self.server=LocalAPIServer(self.service,self.directory)
        self.server.publish()
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True)
        self.thread.start()

    def tearDown(self):
        self.server.shutdown();self.server.server_close();self.thread.join(2);self.tmp.cleanup()

    def _exercise(self,mode):
        async def run():
            parameters=StdioServerParameters(command=sys.executable,args=['-m','fatigueguard','mcp'],
                env={'FATIGUEGUARD_HOME':str(self.directory),'PYTHONPATH':str(Path(__file__).resolve().parents[1])})
            async with Client(parameters,mode=mode,read_timeout_seconds=15) as client:
                listed=await client.list_tools()
                names={tool.name for tool in listed.tools}
                self.assertEqual(names,{'fatigueguard_status','fatigueguard_start','fatigueguard_stop','fatigueguard_calibrate','fatigueguard_configure','fatigueguard_revoke'})
                self.assertFalse(any('grant' in n for n in names))
                first=await client.call_tool('fatigueguard_status')
                status=first.structured_content
                self.assertFalse(status['sharing_allowed'])
                self.assertNotIn('state',status)
                denied=await client.call_tool('fatigueguard_start')
                self.assertTrue(denied.is_error)
                self.assertFalse(self.service.status()['monitoring'])
                ConsentStore(self.directory).set_share_status(True)
                allowed=await client.call_tool('fatigueguard_status')
                self.assertTrue(allowed.structured_content['sharing_allowed'])
                self.assertEqual(allowed.structured_content['state'],'Sin señal fiable')
                self.assertNotIn('ear',json.dumps(allowed.structured_content))
                # Share permission alone never authorizes the camera.
                denied=await client.call_tool('fatigueguard_start')
                self.assertTrue(denied.is_error)
                configured=await client.call_tool('fatigueguard_configure',{'sensitivity':'high','sound':False,'visual':True})
                self.assertFalse(configured.is_error)
                self.assertEqual(self.service.status()['sensitivity'],'high')
                resources=await client.list_resources()
                self.assertEqual([str(r.uri) for r in resources.resources],['fatigueguard://status'])
                resource=await client.read_resource('fatigueguard://status')
                self.assertTrue(json.loads(resource.contents[0].text)['sharing_allowed'])
                revoked=await client.call_tool('fatigueguard_revoke')
                self.assertFalse(revoked.is_error)
                private=await client.read_resource('fatigueguard://status')
                self.assertFalse(json.loads(private.contents[0].text)['sharing_allowed'])
        asyncio.run(run())

    def test_official_sdk_current_stdio(self): self._exercise('auto')
    def test_official_sdk_legacy_stdio(self): self._exercise('legacy')

    def test_local_api_controls_without_camera(self):
        client=LocalClient(self.directory)
        from fatigueguard import __version__
        self.assertEqual(client.request('GET','/v1/health')['version'], __version__)
        with self.assertRaises(ValueError): client.request('POST','/v1/start',{})
        self.assertEqual(client.request('POST','/v1/configure',{'sound':False})['alerts']['sound'],False)
        self.assertFalse(client.request('POST','/v1/stop',{})['monitoring'])
        self.assertFalse(client.request('POST','/v1/revoke',{})['camera_consent'])
        self.assertEqual(client.request('GET','/v1/openapi.json')['openapi'],'3.1.0')


if __name__=='__main__': unittest.main()
