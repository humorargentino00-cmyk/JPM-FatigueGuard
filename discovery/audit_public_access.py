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

def validate_document(name, result, body, project):
    """Reject login/interstitial/wrong bodies even when the server returns200."""
    if not result.get('passed'): return
    text=body.decode('utf-8-sig',errors='replace')
    release=project['release']; repo=project['repository']
    try:
        if name == 'repository_html':
            ok=all(marker in text for marker in ('JPM-FatigueGuard','Normal Windows use')) and result.get('final_url','').rstrip('/')==repo
        elif name == 'repository_api':
            value=json.loads(text)
            result['public']=value.get('private') is False
            result['repository_metadata']={k:value.get(k) for k in ('description','topics','homepage','has_pages','created_at')}
            ok=result['public'] and value.get('full_name')=='humorargentino00-cmyk/JPM-FatigueGuard'
        elif name == 'release_api':
            value=json.loads(text)
            result['prerelease']=value.get('prerelease');result['draft']=value.get('draft')
            result['installer_asset_matches_expected']=any(a['name']=='JPM-FatigueGuard-1.1.0-Setup.exe' and a.get('digest')=='sha256:'+release['installer_sha256'] for a in value.get('assets',[]))
            ok=(value.get('tag_name')==release['tag']
                and value.get('prerelease') is (not release['stable']) and value.get('draft') is False and result['installer_asset_matches_expected'])
        elif name == 'release_commit': ok=json.loads(text).get('sha')==release['source_commit']
        elif name == 'readme': ok=all(x in text for x in ('# JPM-FatigueGuard','## Normal Windows use','Camera and sharing'))
        elif name == 'assistant_guide': ok=all(x in text for x in ('# JPM-FatigueGuard development','Camera and summary-sharing consent'))
        elif name in ('llms','pages:llms.txt'): ok=all(x in text for x in ('# JPM-FatigueGuard','Never authorize consent'))
        elif name == 'release_html': ok=release['version'] in text and release['installer_sha256'] in text
        elif name == 'published_hash': ok=release['installer_sha256'] in text.lower().split()
        elif name == 'github_internal_search':
            value=json.loads(text);result['exact_repository_found']=any(x.get('full_name')=='humorargentino00-cmyk/JPM-FatigueGuard' for x in value.get('items',[]));ok=result['exact_repository_found']
        elif name in ('github_robots','raw_robots'): ok='User-agent:' in text and ('Disallow:' in text or 'Allow:' in text)
        elif name in ('pages:','pages:es/'):
            ok=all(x in text for x in ('<h1>JPM-FatigueGuard</h1>',release['installer_url'],release['installer_sha256']))
            ok=ok and result.get('html_metadata',{}).get('canonical')==project['website_candidate']+('es/' if name=='pages:es/' else '')
        elif name == 'pages:project.json':
            value=json.loads(text);ok=(value.get('name')==project['name'] and value.get('release')==release)
        elif name == 'pages:robots.txt': ok='User-agent: *' in text and 'Sitemap: '+project['website_candidate']+'sitemap.xml' in text
        elif name == 'pages:sitemap.xml':
            import xml.etree.ElementTree as ET
            tree=ET.fromstring(text);locs={x.text for x in tree.findall('.//{http://www.sitemaps.org/schemas/sitemap/0.9}loc')}
            ok={project['website_candidate'],project['website_candidate']+'es/'}.issubset(locs)
        else: raise ValueError('No document-content rule for '+name)
        result['expected_content_present']=bool(ok);result['passed']=bool(ok)
    except (ValueError,TypeError,KeyError,AttributeError,SyntaxError) as error:
        result.update(passed=False,expected_content_present=False,content_error=type(error).__name__)

def run(report_path, pages=False, download=True):
    project = json.loads((ROOT/'discovery/project.json').read_text())
    repo = project['repository']; api = 'https://api.github.com/repos/humorargentino00-cmyk/JPM-FatigueGuard'
    raw = 'https://raw.githubusercontent.com/humorargentino00-cmyk/JPM-FatigueGuard/main/'
    checks = []; required = []
    targets = [('repository_html',repo),('repository_api',api),('readme',raw+'README.md'),
        ('assistant_guide',raw+'AGENTS.md'),('llms',raw+'llms.txt'),
        ('release_html',project['release']['url']),('release_api',api+'/releases/tags/'+project['release']['tag']),
        ('release_commit',api+'/commits/'+project['release']['tag']),
        ('published_hash',repo+'/releases/download/'+project['release']['tag']+'/SHA256.txt')]
    for name,url in targets:
        result, body = fetch(url); result['name']=name
        validate_document(name,result,body,project)
        # Shared anonymous API quota is independent from public HTML/download
        # availability. Preserve its failed result; never add a token or retry
        # around it, and never label the API itself as passed.
        quota_limited = (name in ('repository_api','release_api','release_commit') and result.get('status')==403
                         and result.get('rate_limit_remaining')=='0')
        result['required_for_public_document_gate'] = not quota_limited
        if quota_limited: result['advisory_limit']='shared anonymous API quota exhausted'
        checks.append(result)
        if not quota_limited: required.append(result['passed'])
    result, body=fetch('https://api.github.com/search/repositories?q=JPM-FatigueGuard+in:name')
    result['name']='github_internal_search';result['required']=False
    validate_document('github_internal_search',result,body,project)
    checks.append(result)
    for name,url in [('github_robots','https://github.com/robots.txt'),('raw_robots','https://raw.githubusercontent.com/robots.txt')]:
        result,body=fetch(url);result.update(name=name,required=False)
        validate_document(name,result,body,project)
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
            validate_document(result['name'],result,body,project)
            checks.append(result);required.append(result['passed'])
    report={'generated_at':datetime.now(timezone.utc).isoformat(),'passed':all(required),'public_documents_and_integrity_passed':all(required),
            'anonymous_api_passed':all(x['passed'] for x in checks if x['name'] in ('repository_api','release_api','release_commit')),
            'universal_discovery_gate':'open','credentials_used':False,
            'scope':'anonymous HTTP reachability and byte integrity; not search-engine indexing or external assistant validation',
            'installer_executed':False,'pages_tested':pages,'checks':checks}
    path=Path(report_path);path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'passed':report['passed'],'checks':[{k:x.get(k) for k in ('name','status','passed')} for x in checks]}))
    return 0 if report['passed'] else 1

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--report',required=True);parser.add_argument('--pages',action='store_true');parser.add_argument('--skip-installer-download',action='store_true')
    args=parser.parse_args();raise SystemExit(run(args.report,args.pages,not args.skip_installer_download))
