"""Build on Windows x64; MediaPipe graphs/models are bundled for offline use."""
from pathlib import Path
from PyInstaller.utils.hooks import collect_all, collect_data_files

root = Path(SPECPATH).parent
mp_data, mp_bins, mp_hidden = collect_all('mediapipe')
tray_data, tray_bins, tray_hidden = collect_all('pystray')
# SDK developer CLI is an optional extra that exits at import without Typer.
# The product exposes its own CLI and only uses the SDK server/client runtime.
mcp_data, mcp_bins, mcp_hidden = collect_all('mcp',
    filter_submodules=lambda name: not name.startswith('mcp.cli') and name != 'mcp.__main__')
a = Analysis(
    [str(root / 'scripts' / 'entry.py')],
    pathex=[str(root)],
    binaries=mp_bins + tray_bins + mcp_bins,
    datas=mp_data + tray_data + mcp_data + collect_data_files('fatigueguard', includes=['*.json']) + [(str(root / 'LICENSE'), '.'),
                               (str(root / 'docs' / 'THIRD_PARTY.md'), 'docs'),
                               (str(root / 'docs' / 'REBUILD.md'), 'docs'),
                               (str(root / 'build' / 'legal'), 'legal'),
                               (str(root / 'scripts' / 'manage-path.ps1'), 'scripts')],
    hiddenimports=mp_hidden + tray_hidden + mcp_hidden,
    hookspath=[], runtime_hooks=[], excludes=['pytest', 'IPython', 'mcp.cli', 'mcp.__main__'],
    noarchive=False,
)
# Webcam capture uses the native Windows backends. Do not ship the unused
# FFmpeg video-file decoder or introduce its separate redistribution terms.
a.binaries = [item for item in a.binaries
              if 'opencv_videoio_ffmpeg' not in Path(item[0]).name.lower()]
a.datas = [item for item in a.datas
           if 'opencv_videoio_ffmpeg' not in Path(item[0]).name.lower()]
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True,
          name='fatigueguard', debug=False, bootloader_ignore_signals=False,
          strip=False, upx=False, console=True)
desktop_analysis = Analysis([str(root / 'scripts' / 'desktop-entry.py')],
    pathex=[str(root)], binaries=[], datas=[], hiddenimports=['fatigueguard.desktop'],
    hookspath=[], runtime_hooks=[], excludes=['pytest', 'IPython'], noarchive=False)
desktop_analysis.binaries = [item for item in desktop_analysis.binaries
    if 'opencv_videoio_ffmpeg' not in Path(item[0]).name.lower()]
desktop_analysis.datas = [item for item in desktop_analysis.datas
    if 'opencv_videoio_ffmpeg' not in Path(item[0]).name.lower()]
desktop_pyz = PYZ(desktop_analysis.pure)
desktop_exe = EXE(desktop_pyz, desktop_analysis.scripts, [], exclude_binaries=True,
    name='fatigueguard-desktop', debug=False, bootloader_ignore_signals=False,
    strip=False, upx=False, console=False)
coll = COLLECT(exe, desktop_exe, desktop_analysis.binaries, desktop_analysis.datas, a.binaries, a.datas, strip=False, upx=False,
               name='JPM-FatigueGuard')
