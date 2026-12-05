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
                self.assertEqual(json.loads(payload)['softwareVersion'],project['release']['version'])
            self.assertTrue((out/'llms.txt').is_file())
            self.assertTrue((out/'llms-full.txt').is_file())
            self.assertTrue((out/'docs/discovery/GATE.md').is_file())
            self.assertTrue((out/'AGENTS.md').is_file())
            self.assertFalse((out/'fatigueguard/service.py').exists())
            self.assertFalse((out/'consent.json').exists())
            class Links(HTMLParser):
                def __init__(self): super().__init__();self.links=[]
                def handle_starttag(self,tag,attrs):
                    if tag=='a': self.links.append(dict(attrs).get('href',''))
            for page in ('index.html','es/index.html'):
                parser=Links();parser.feed((out/page).read_text())
                for link in parser.links:
                    if link.startswith(project['website_candidate']):
                        relative=link.removeprefix(project['website_candidate'])
                        target=out/(relative+'index.html' if not relative or relative.endswith('/') else relative)
                        self.assertTrue(target.is_file(),link)

            self.assertIn('Allow: /',(out/'robots.txt').read_text())
            self.assertEqual(json.loads((out/'project.json').read_text())['release'],project['release'])
            self.assertFalse(json.loads((out/'project.json').read_text())['release']['winget_published'])

class AnonymousContentTests(unittest.TestCase):
    def setUp(self):
        self.project=json.loads((ROOT/'discovery/project.json').read_text())
    def test_http200_interstitial_is_not_a_document_pass(self):
        from audit_public_access import validate_document
        for name in ('repository_html','readme','assistant_guide','llms','release_html','pages:project.json','pages:sitemap.xml'):
            with self.subTest(name=name):
                result={'passed':True,'status':200,'final_url':self.project['repository']}
                validate_document(name,result,b'<html>Please sign in</html>',self.project)
                self.assertFalse(result['passed'])
    def test_actual_readme_passes_expected_content(self):
        from audit_public_access import validate_document
        result={'passed':True,'status':200}
        validate_document('readme',result,(ROOT/'README.md').read_bytes(),self.project)
        self.assertTrue(result['passed'])
    def test_github_tag_prefix_is_distinct_from_display_version(self):
        from audit_public_access import validate_document
        release=self.project['release']
        value={'tag_name':release['tag'],'target_commitish':'release/v1.1.0',
            'prerelease':not release['stable'],'draft':False,'assets':[{'name':'JPM-FatigueGuard-1.1.0-Setup.exe',
            'digest':'sha256:'+release['installer_sha256']}]}
        result={'passed':True,'status':200}
        validate_document('release_api',result,json.dumps(value).encode(),self.project)
        self.assertTrue(result['passed'])

    def test_wrong_project_json_is_rejected(self):
        from audit_public_access import validate_document
        result={'passed':True,'status':200}
        validate_document('pages:project.json',result,b'{"name":"another-project","release":{}}',self.project)
        self.assertFalse(result['passed'])

if __name__=='__main__':unittest.main()
