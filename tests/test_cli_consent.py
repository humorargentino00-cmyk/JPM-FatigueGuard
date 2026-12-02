"""Exercise the real command entry and local-consent boundary in subprocesses."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class CLIConsentTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.env=os.environ.copy();self.env['FATIGUEGUARD_HOME']=self.temp.name
        self.env['PYTHONPATH']=str(Path(__file__).resolve().parents[1])

    def tearDown(self): self.temp.cleanup()

    def command(self,*args):
        return subprocess.run([sys.executable,'-m','fatigueguard',*args],env=self.env,
            stdin=subprocess.DEVNULL,capture_output=True,text=True,timeout=20)

    def test_default_help_and_doctor_never_start_daemon(self):
        self.assertEqual(self.command().returncode,0)
        result=self.command('doctor')
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertFalse(json.loads(result.stdout)['camera_activated'])
        self.assertFalse((Path(self.temp.name)/'runtime.json').exists())
        self.assertFalse((Path(self.temp.name)/'consent.json').exists())

    def test_noninteractive_consent_requires_explicit_accept(self):
        result=self.command('consent','grant','--camera')
        self.assertNotEqual(result.returncode,0)
        self.assertFalse((Path(self.temp.name)/'consent.json').exists())

    def test_local_grants_remain_separate_and_never_start_capture(self):
        camera=self.command('consent','grant','--camera','--accept')
        self.assertEqual(camera.returncode,0,camera.stderr)
        self.assertEqual(json.loads(camera.stdout),{'camera':True,'share_status':False})
        share=self.command('consent','grant','--share-status','--accept')
        self.assertEqual(json.loads(share.stdout),{'camera':True,'share_status':True})
        self.assertFalse((Path(self.temp.name)/'runtime.json').exists())
        revoked=self.command('consent','revoke')
        self.assertEqual(revoked.returncode,0,revoked.stderr)
        self.assertEqual(json.loads(revoked.stdout),{'camera':False,'share_status':False})

    def test_integration_fragment_keeps_same_single_mcp_entry(self):
        for name in ('claude-code','claude-desktop','gemini-cli','copilot-cli','vscode'):
            result=self.command('integration',name)
            self.assertEqual(result.returncode,0,result.stderr)
            entry=json.loads(result.stdout)['mcpServers']['fatigueguard']
            self.assertEqual(entry['args'][-1],'mcp')
            self.assertNotIn('token',json.dumps(entry).lower())
        self.assertFalse((Path(self.temp.name)/'runtime.json').exists())


if __name__=='__main__': unittest.main()
