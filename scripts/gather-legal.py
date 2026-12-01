"""Gather installed dependency notices and exact pystray source before freezing.

Runs only at build time. The installed application never downloads anything.
"""
from pathlib import Path
from importlib import metadata
import hashlib
import json
import shutil
import sys
import sysconfig
import tarfile
import io
import tkinter
import re
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / 'build' / 'legal'


def fetch_runtime_license(label, version, destination):
    """CPython Windows installers omit upstream Tcl/Tk license files.

    Fetch only the official source tag matching the loaded runtime patchlevel.
    A failure blocks the build rather than silently dropping required notices.
    """
    if not re.fullmatch(r'\d+\.\d+\.\d+', version):
        raise RuntimeError(f'Unsupported {label} runtime version: {version}')
    tag = 'core-' + version.replace('.', '-')
    url = f'https://raw.githubusercontent.com/tcltk/{label.lower()}/{tag}/license.terms'
    with urllib.request.urlopen(url, timeout=60) as response:
        content = response.read()
    approved_sha256 = {
        'Tcl': 'c0a69a2bfd757361ec7e6143973b103c90409316b49e9c88db26ad6388e79f16',
        'Tk': '2cde822b93ca16ae535c954b7dfe658b4ad10df2a193628d1b358f1765e8b198',
    }
    digest = hashlib.sha256(content).hexdigest()
    if digest != approved_sha256[label]:
        raise RuntimeError(f'{label} license changed: review upstream notice SHA256 {digest}')
    text = content.decode('utf8')
    if len(content) < 1000 or 'license' not in text.lower() or 'copyright' not in text.lower():
        raise RuntimeError(f'Unexpected {label} upstream license response')
    destination.mkdir(parents=True, exist_ok=True)
    (destination / 'license.terms').write_bytes(content)
    provenance = {'component': label, 'runtime_version': version, 'source_url': url,
                  'sha256': digest}
    (destination / 'provenance.json').write_text(json.dumps(provenance, indent=2), encoding='utf8')
    return provenance


def main():
    if DEST.exists():
        shutil.rmtree(DEST)
    DEST.mkdir(parents=True)
    python_notices = DEST / 'CPython'
    python_notices.mkdir()
    for candidate in (Path(sys.base_prefix) / 'LICENSE.txt',
                      Path(sys.base_prefix) / 'LICENSE',
                      Path(sysconfig.get_path('stdlib')) / 'LICENSE.txt'):
        if candidate.is_file():
            shutil.copyfile(candidate, python_notices / 'LICENSE.txt')
            break
    else:
        if sys.platform == 'win32':
            raise RuntimeError('CPython LICENSE.txt missing from Windows Python installation')
    interpreter = tkinter.Tcl()
    tcl_root = Path(interpreter.eval('info library'))
    runtime_notices = []
    for label, folders in (('Tcl', [tcl_root]),
                           ('Tk', list(tcl_root.parent.glob('tk*')))):
        found = False
        for folder in folders:
            for source in folder.iterdir() if folder.is_dir() else ():
                if source.is_file() and source.name.lower().startswith(('license', 'copying')):
                    target = DEST / label / source.name
                    target.parent.mkdir(exist_ok=True)
                    shutil.copyfile(source, target)
                    runtime_notices.append(str(target.relative_to(DEST)))
                    found = True
        if not found and sys.platform == 'win32':
            if label == 'Tcl':
                version = interpreter.eval('info patchlevel')
            else:
                window = tkinter.Tk()
                try:
                    window.withdraw()
                    version = window.tk.call('package', 'provide', 'Tk')
                finally:
                    window.destroy()
            provenance = fetch_runtime_license(label, str(version), DEST / label)
            runtime_notices.append(provenance)
    (DEST / 'runtime-notices.json').write_text(json.dumps(runtime_notices, indent=2), encoding='utf8')
    inventory = []
    for dist in sorted(metadata.distributions(), key=lambda d: d.metadata['Name'].lower()):
        name, version = dist.metadata['Name'], dist.version
        folder = DEST / f'{name}-{version}'
        folder.mkdir(exist_ok=True)
        (folder / 'METADATA.txt').write_text(dist.read_text('METADATA') or '', encoding='utf8')
        copied = []
        for item in dist.files or ():
            if any(token in str(item).lower() for token in ('license', 'copying', 'notice')):
                source = Path(dist.locate_file(item))
                if source.is_file():
                    # Preserve paths without allowing wheel RECORD traversal.
                    safe = Path(*[part for part in item.parts if part not in ('..', '/', '\\')])
                    target = folder / safe
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(source, target)
                    copied.append(str(safe))
        inventory.append({'name': name, 'version': version, 'license_files': copied})
    (DEST / 'inventory.json').write_text(json.dumps(inventory, indent=2), encoding='utf8')
    version = metadata.version('pystray')
    if version != '0.19.5':
        raise RuntimeError('Review and pin corresponding source for changed pystray version')
    source_url = 'https://codeload.github.com/moses-palmer/pystray/tar.gz/refs/tags/v0.19.5'
    expected = '2ab6bd15c14b400c9e8271a82c9de8adc0f1a0cacfc14080bdd4fb42bb88ec92'
    with urllib.request.urlopen(source_url, timeout=60) as response:
        content = response.read()
    digest = hashlib.sha256(content).hexdigest()
    if digest != expected:
        raise RuntimeError('pystray source archive SHA256 mismatch')
    # Upstream tag source must match the Python source in the installed wheel.
    checked = 0
    with tarfile.open(fileobj=io.BytesIO(content), mode='r:gz') as archive:
        for item in archive.getmembers():
            if '/lib/pystray/' in item.name and item.name.endswith('.py'):
                relative = 'pystray/' + item.name.split('/lib/pystray/', 1)[1]
                installed = Path(metadata.distribution('pystray').locate_file(relative))
                if installed.read_bytes() != archive.extractfile(item).read():
                    raise RuntimeError(f'pystray source differs from installed wheel: {relative}')
                checked += 1
    if checked < 10:
        raise RuntimeError('pystray source archive missing expected modules')
    (DEST / 'pystray-0.19.5.tar.gz').write_bytes(content)
    (DEST / 'pystray-source.json').write_text(json.dumps({
        'version': version, 'url': source_url, 'sha256': digest,
        'verified_python_modules': checked,
    }, indent=2), encoding='utf8')
    print(f'Collected notices for {len(inventory)} distributions and pystray {version} source.')


if __name__ == '__main__':
    main()
