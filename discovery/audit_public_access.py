"""Anonymous external probes. No token, cookies, provider calls, camera or installation."""
import argparse
from datetime import datetime, timezone
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import time
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[1]

class Metadata(HTMLParser):
    def __init__(self):
        super().__init__(); self.values = {}; self.in_title = False
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'title': self.in_title = True
        if tag == 'meta' and a.get('name', a.get('property','')) in ('description','robots','og:title','og:description'):
            self.values[a.get('name', a.get('property'))] = a.get('content','')
        if tag == 'link' and a.get('rel') == 'canonical': self.values['canonical'] = a.get('href')
    def handle_endtag(self, tag):
        if tag == 'title': self.in_title = False
    def handle_data(self, data):
        if self.in_title: self.values['title'] = self.values.get('title','') + data

def safe_url(url):
    from urllib.parse import urlsplit, urlunsplit
    x = urlsplit(url)
    return urlunsplit((x.scheme,x.netloc,x.path,'',''))

def fetch(url, binary=False):
    started = time.monotonic()
    result = {'url':url,'authenticated':False,'authorization_header_present':False}
    # A fresh opener has no cookie jar, credentials or ambient proxies. Never
    # consume GITHUB_TOKEN/gh credentials, even if the runner happens to have them.
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    request = urllib.request.Request(url, headers={'User-Agent':'JPM-FatigueGuard-AnonymousAudit/1.0','Accept':'*/*' if binary else 'text/html, application/json, text/plain'})
    body = bytearray(); digest = hashlib.sha256(); size = 0
    try:
        with opener.open(request, timeout=40) as response:
            result.update(status=response.status, final_url=safe_url(response.url),
                          content_type=response.headers.get('Content-Type'),
                          x_robots_tag=response.headers.get('X-Robots-Tag'),
                          cache_control=response.headers.get('Cache-Control'))
            while True:
                chunk = response.read(1024*1024)
                if not chunk: break
                size += len(chunk); digest.update(chunk)
                if not binary:
                    if size > 5*1024*1024: raise ValueError('Text response exceeds5MiB bound')
                    body.extend(chunk)
                elif size > 400*1024*1024:
                    raise ValueError('Installer exceeds400MiB audit safety bound')
            result.update(bytes=size, sha256=digest.hexdigest(), passed=response.status == 200)
            if not binary and 'html' in (result['content_type'] or ''):
                parser = Metadata(); parser.feed(body.decode('utf-8',errors='replace')); result['html_metadata']=parser.values
    except urllib.error.HTTPError as error:
        result.update(status=error.code, passed=False, error='HTTP request rejected',
                      rate_limit_remaining=error.headers.get('X-RateLimit-Remaining'),
                      retry_after=error.headers.get('Retry-After'))
        if error.headers.get('X-RateLimit-Remaining') == '0': result['error_hint']='anonymous API rate limit; not evidence of a private repository'
    except (OSError, ValueError, urllib.error.URLError) as error:
        result.update(status=None, passed=False, error=type(error).__name__)
    result['elapsed_seconds'] = round(time.monotonic()-started, 3)
    return result, bytes(body)

def run(report_path, pages=False, download=True):
    project = json.loads((ROOT/'discovery/project.json').read_text())
    repo = project['repository']; api = 'https://api.github.com/repos/humorargentino00-cmyk/JPM-FatigueGuard'
    raw = 'https://raw.githubusercontent.com/humorargentino00-cmyk/JPM-FatigueGuard/main/'
    checks = []; required = []
    targets = [('repository_html',repo),('repository_api',api),('readme',raw+'README.md'),
        ('assistant_guide',raw+'AGENTS.md'),('llms',raw+'llms.txt'),
        ('release_html',project['release']['url']),('release_api',api+'/releases/tags/v1.1.0-rc.2'),
        ('published_hash',repo+'/releases/download/v1.1.0-rc.2/SHA256.txt')]
    for name,url in targets:
        result, body = fetch(url); result['name']=name
        if result['passed']:
            if name == 'repository_html': result['contains_project_name']='JPM-FatigueGuard' in body.decode(errors='replace')
            if name == 'repository_api':
                value=json.loads(body); result['public']=value.get('private') is False
                result['repository_metadata']={k:value.get(k) for k in ('description','topics','homepage','has_pages','created_at')}
                result['passed'] &= result['public']
            if name == 'release_api':
                value=json.loads(body); result['prerelease']=value.get('prerelease'); result['draft']=value.get('draft')
                result['installer_asset_matches_expected']=any(a['name']=='JPM-FatigueGuard-1.1.0-Setup.exe' and a.get('digest')=='sha256:'+project['release']['installer_sha256'] for a in value.get('assets',[]))
                result['passed'] &= value.get('prerelease') is True and value.get('draft') is False and result['installer_asset_matches_expected']
            if name == 'published_hash':
                result['contains_expected_hash']=project['release']['installer_sha256'] in body.decode('utf-8-sig',errors='replace').lower()
                result['passed'] &= result['contains_expected_hash']
        checks.append(result); required.append(result['passed'])
    result, body=fetch('https://api.github.com/search/repositories?q=JPM-FatigueGuard+in:name')
    result['name']='github_internal_search';result['required']=False
    if result['passed']:
        result['exact_repository_found']=any(x.get('full_name')=='humorargentino00-cmyk/JPM-FatigueGuard' for x in json.loads(body).get('items',[]))
    checks.append(result)
    for name,url in [('github_robots','https://github.com/robots.txt'),('raw_robots','https://raw.githubusercontent.com/robots.txt')]:
        result,body=fetch(url);result.update(name=name,required=False)
        if result['passed']:
            result['relevant_lines']=[line for line in body.decode(errors='replace').splitlines() if any(x in line for x in ('GPTBot','OAI-SearchBot','ChatGPT-User','ClaudeBot','Claude-SearchBot','Claude-User','Disallow: /*/tree/','Disallow: /*/raw/','Disallow: /search$'))][:20]
        checks.append(result)
    if download:
        result,_=fetch(project['release']['installer_url'], binary=True); result['name']='installer_streamed_hash'
        result['expected_sha256']=project['release']['installer_sha256']; result['expected_bytes']=project['release']['installer_size']
        result['passed'] &= result.get('sha256')==result['expected_sha256'] and result.get('bytes')==result['expected_bytes']
        checks.append(result);required.append(result['passed'])
    if pages:
        for path in ('','es/','project.json','llms.txt','robots.txt','sitemap.xml'):
            result,body=fetch(project['website_candidate']+path); result['name']='pages:'+path
            if result['passed'] and path in ('','es/'):
                result['contains_project_and_rc2']=all(x in body.decode(errors='replace') for x in ('JPM-FatigueGuard','1.1.0-rc.2',project['release']['installer_sha256']))
                result['passed'] &= result['contains_project_and_rc2']
            checks.append(result);required.append(result['passed'])
    report={'generated_at':datetime.now(timezone.utc).isoformat(),'passed':all(required),'credentials_used':False,
            'scope':'anonymous HTTP reachability and byte integrity; not search-engine indexing or external assistant validation',
            'installer_executed':False,'pages_tested':pages,'checks':checks}
    path=Path(report_path);path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'passed':report['passed'],'checks':[{k:x.get(k) for k in ('name','status','passed')} for x in checks]}))
    return 0 if report['passed'] else 1

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--report',required=True);parser.add_argument('--pages',action='store_true');parser.add_argument('--skip-installer-download',action='store_true')
    args=parser.parse_args();raise SystemExit(run(args.report,args.pages,not args.skip_installer_download))
