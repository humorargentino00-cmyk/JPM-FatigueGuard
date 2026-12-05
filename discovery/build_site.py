"""Build a static public presentation only; never imports or changes the runtime."""
import html
import json
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[1]

def build(destination=None):
    out = Path(destination) if destination else ROOT / '_site'
    if out.resolve() == ROOT.resolve():
        raise ValueError('Refusing to build over repository root')
    out.mkdir(parents=True, exist_ok=True)
    project = json.loads((ROOT/'discovery/project.json').read_text())
    base = project['website_candidate']
    release = project['release']
    for language in ('en', 'es'):
        es = language == 'es'
        folder = out / 'es' if es else out
        folder.mkdir(exist_ok=True)
        canonical = base + ('es/' if es else '')
        description = project['description_es' if es else 'description']
        title = 'JPM-FatigueGuard — ' + ('alertas privadas de fatiga para Windows' if es else 'private fatigue alerts for Windows')
        text = {
            'status': 'Versión estable · validada en Lenovo con Windows 11' if es else 'Stable release · validated on Lenovo with Windows 11',
            'intro': description,
            'download': 'Descargar instalador Windows x64' if es else 'Download Windows x64 installer',
            'release': 'Release, SHA256 y evidencias' if es else 'Release, SHA256 and evidence',
            'how': 'Uso normal, sin PowerShell' if es else 'Normal use, no PowerShell',
            'steps': ['Ejecutá el instalador; la opción por usuario no requiere administrador.', 'Abrí JPM-FatigueGuard desde Inicio y buscá el icono FG junto al reloj.', 'Elegí Iniciar / Reanudar y autorizá la cámara en el aviso local.', 'Elegí Calibrar y mirá al frente con ojos abiertos durante diez segundos.', 'Usá Pausar, sensibilidad, alertas y diagnóstico desde la bandeja. Inicio con Windows y reanudación automática son opciones separadas.'] if es else ['Run the installer; the current-user option needs no administrator permission.', 'Open JPM-FatigueGuard from Start and find the FG icon beside the clock.', 'Choose Iniciar / Reanudar (Start / Resume) and accept the local camera notice.', 'Choose Calibrar (Calibrate); look forward with eyes open for ten seconds.', 'Use tray controls for pause, sensitivity, alerts and diagnostics. Login startup and automatic monitoring resume are separate options.'],
            'privacy': 'Cámara y privacidad' if es else 'Camera and privacy',
            'privacy_text': 'Funciona sin una IA abierta. La cámara requiere consentimiento local explícito. No se guardan ni envían imágenes, video o audio. Compartir estado resumido con una IA requiere otro permiso; ese texto puede llegar al proveedor del asistente.' if es else 'Runs without an AI assistant. Camera access requires explicit local consent. No images, video or audio are recorded or transmitted. Sharing coarse status with AI requires separate permission; that text may reach the assistant provider.',
            'integration': 'Instalación asistida e interoperabilidad' if es else 'Assisted installation and interoperability',
            'integration_text': 'Un asistente con permisos de ejecución local puede descargar, verificar e instalar. Un chat web sin esos permisos no instala software en tu PC. MCP por stdio y API autenticada de bucle local permiten integraciones locales; la validación real en cada proveedor sigue pendiente. Microsoft 365 Copilot no es GitHub Copilot y depende de políticas de tu organización.' if es else 'An assistant with authorized local execution can download, verify and install. A web chat without those permissions cannot install on your PC. MCP stdio and an authenticated loopback API support local integrations; actual vendor-host validation remains pending. Microsoft 365 Copilot differs from GitHub Copilot and depends on organization policy.',
            'limits': 'Qué está probado y qué falta' if es else 'What is tested and what remains',
            'limits_text': 'Linux: 123 pruebas aprobadas y una omitida; Windows: 118 aprobadas y seis omitidas por plataforma. CI ejecutó instalación y desinstalación por usuario y global, actualización por usuario y API/SDK. CI usa Windows Server 2022. Se completó la validación física en una Lenovo con Windows 11. Instalador sin firma; respetá las políticas de seguridad. No es diagnóstico médico. No se garantiza recuperar un controlador nativo bloqueado ni un fallo de la propia bandeja.' if es else 'Linux: 123 tests passed and one skipped; Windows: 118 passed and six platform skips. CI exercised per-user/all-users install and removal, per-user update and API/SDK checks on Windows Server 2022. Physical acceptance was completed on a Lenovo running Windows 11. The installer is unsigned; respect security policy. This is not a medical diagnosis. A blocked native driver or a crash of the tray itself is not guaranteed recoverable.',
            'source': 'Código y documentación' if es else 'Source and documentation',
        }
        structured = {'@context':'https://schema.org','@type':'SoftwareApplication','name':project['name'],'url':canonical,'description':description,'operatingSystem':release['target'],'softwareVersion':release['version'],'applicationCategory':'UtilitiesApplication','downloadUrl':release['installer_url'],'isAccessibleForFree':True,'license':project['repository']+'/blob/main/LICENSE'}
        e = html.escape
        links = [
            ('README', base+'README'+('.es' if es else '')+'.md'),
            ('Install / Instalar', base+'INSTALL'+('.es' if es else '')+'.md'),
            ('AI install / IA', base+'INSTALL_WITH_AI.md'),
            ('MCP / API', base+'docs/INTEGRATIONS.md'),
            ('Physical acceptance / Validación física', release['physical_validation_url']),
            ('Discovery gate / Descubribilidad', base+'docs/discovery/GATE.md'),
            ('project.json', base+'project.json'), ('llms.txt', base+'llms.txt')]
        document = f'''<!doctype html>
<html lang="{language}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title><meta name="description" content="{e(description)}"><meta name="robots" content="index,follow">
<meta name="msvalidate.01" content="8600D713DA01164EDB26B0857A6D5E65">
<meta name="google-site-verification" content="dEC0hBeUTTns99iMNESA0yX1pqS1L45QotrJwYuPC4Y">
<link rel="canonical" href="{canonical}"><link rel="alternate" hreflang="en" href="{base}"><link rel="alternate" hreflang="es" href="{base}es/"><link rel="alternate" hreflang="x-default" href="{base}">
<meta property="og:type" content="website"><meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(description)}"><meta property="og:url" content="{canonical}">
<meta name="twitter:card" content="summary"><link rel="stylesheet" href="{'../' if es else ''}style.css">
<script type="application/ld+json">{json.dumps(structured, ensure_ascii=False).replace('<','\\u003c')}</script></head>
<body><header><nav><a href="{base}">English</a> · <a href="{base}es/">Español</a> · <a href="{project['repository']}">GitHub</a></nav>
<p class="status">{e(text['status'])}</p><h1>JPM-FatigueGuard</h1><p class="intro">{e(description)}</p>
<p><a class="button" href="{release['installer_url']}">{e(text['download'])}</a></p><a href="{release['url']}">{e(text['release'])}</a>
<p>Version / Versión: <strong>{release['version']}</strong> · MIT · Windows 10/11 x64</p></header>
<main><section id="install"><h2>{e(text['how'])}</h2><ol>{''.join('<li>'+e(t)+'</li>' for t in text['steps'])}</ol>
<p>SHA256:</p><code class="hash">{release['installer_sha256']}</code></section>
<section><h2>{e(text['privacy'])}</h2><p>{e(text['privacy_text'])}</p></section>
<section><h2>{e(text['integration'])}</h2><p>{e(text['integration_text'])}</p><p>WinGet: {'no publicado; evaluación documentada' if es else 'not published; evaluation documented'}.</p></section>
<section><h2>{e(text['limits'])}</h2><p>{e(text['limits_text'])}</p></section>
<section><h2>{e(text['source'])}</h2><ul>{''.join('<li><a href="'+e(url)+'">'+e(label)+'</a></li>' for label,url in links)}</ul></section></main>
<footer><p>{project['updated']} · {'Sin analítica, cookies ni JavaScript de aplicación. Publicar esta página no demuestra indexación ni recuperación por todas las IA.' if es else 'No analytics, cookies or application JavaScript. Publishing this page does not prove indexing or retrieval by every AI.'}</p></footer></body></html>'''
        (folder/'index.html').write_text(document, encoding='utf-8')
    shutil.copyfile(ROOT/'site/style.css', out/'style.css')
    # Explicit public-document allowlist; never copy runtime/config directories.
    documents = ['README.md','README.es.md','INSTALL.md','INSTALL.es.md',
        'INSTALL_WITH_AI.md','AGENTS.md','SECURITY.md','LICENSE',
        'docs/API.md','docs/ARCHITECTURE.md','docs/INTEGRATIONS.md',
        'docs/CONTINUITY-RC2.md','docs/STATUS.md','docs/THIRD_PARTY.md',
        'docs/REBUILD.md','docs/discovery/GATE.md',
        'docs/discovery/WINGET.md','docs/discovery/ASSISTANT-TESTS.md',
        'discovery/project.json','fatigueguard/openapi.json']
    for relative in documents:
        target = out/relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT/relative, target)
    for path in (ROOT/'docs/discovery').glob('*.json'):
        target=out/'docs/discovery'/path.name
        shutil.copyfile(path,target)
    full = '# JPM-FatigueGuard public reference\n\n' + '\n\n'.join(
        '# Source: '+relative+'\n\n'+(ROOT/relative).read_text()
        for relative in ['INSTALL.md','INSTALL.es.md','INSTALL_WITH_AI.md','docs/discovery/GATE.md'])
    (out/'llms-full.txt').write_text(full, encoding='utf-8')
    shutil.copyfile(ROOT/'llms.txt', out/'llms.txt')
    (out/'project.json').write_text(json.dumps(project, indent=2, ensure_ascii=False)+'\n',encoding='utf-8')
    (out/'robots.txt').write_text('User-agent: *\nAllow: /\nSitemap: '+base+'sitemap.xml\n')
    (out/'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>'+base+'</loc></url><url><loc>'+base+'es/</loc></url></urlset>\n')
    (out/'.nojekyll').touch()
    return out

if __name__ == '__main__':
    print(build())
