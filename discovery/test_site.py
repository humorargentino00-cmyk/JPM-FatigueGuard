import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import tempfile
import unittest
from build_site import build, ROOT

class PublicSiteTests(unittest.TestCase):
    def test_rc2_runtime_and_build_files_are_unchanged(self):
        baseline=json.loads((ROOT/'discovery/rc2-protected-files.json').read_text())
        for relative,expected in baseline['files'].items():
            with self.subTest(path=relative):
                self.assertEqual(hashlib.sha256((ROOT/relative).read_bytes()).hexdigest(),expected)

    def test_public_site_content_and_integrity(self):
        project=json.loads((ROOT/'discovery/project.json').read_text())
        with tempfile.TemporaryDirectory() as directory:
            out=build(directory)
            for relative in ('index.html','es/index.html'):
                text=(out/relative).read_text()
                self.assertIn(project['release']['installer_sha256'],text)
                self.assertIn(project['release']['installer_url'],text)
                self.assertIn('rel="canonical"',text)
                self.assertIn('name="description"',text)
                self.assertNotIn('fetch(',text)
                self.assertNotIn('navigator.mediaDevices',text)
                self.assertNotIn('googletagmanager',text)
                self.assertIn('application/ld+json',text)
                payload=text.split('<script type="application/ld+json">',1)[1].split('</script>',1)[0]
                self.assertEqual(json.loads(payload)['softwareVersion'],'1.1.0-rc.2')
            self.assertTrue((out/'llms.txt').is_file())
            self.assertTrue((out/'llms-full.txt').is_file())
            self.assertTrue((out/'docs/discovery/GATE.md').is_file())
            self.assertTrue((out/'AGENTS.md').is_file())
            self.assertFalse((out/'fatigueguard/service.py').exists())
            self.assertFalse((out/'consent.json').exists())
            self.assertIn('Allow: /',(out/'robots.txt').read_text())
            self.assertFalse(json.loads((out/'project.json').read_text())['release']['stable'])
            self.assertFalse(json.loads((out/'project.json').read_text())['release']['winget_published'])

if __name__=='__main__':unittest.main()
