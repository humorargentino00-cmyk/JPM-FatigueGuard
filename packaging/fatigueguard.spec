"""Build on Windows x64; MediaPipe graphs/models are bundled for offline use."""
from pathlib import Path
from PyInstaller.utils.hooks import collect_all

root = Path(SPECPATH).parent
mp_data, mp_bins, mp_hidden = collect_all('mediapipe')
tray_data, tray_bins, tray_hidden = collect_all('pystray')
a = Analysis(
    [str(root / 'scripts' / 'entry.py')],
    pathex=[str(root)],
    binaries=mp_bins + tray_bins,
    datas=mp_data + tray_data + [(str(root / 'LICENSE'), '.'),
                               (str(root / 'docs' / 'THIRD_PARTY.md'), 'docs'),
                               (str(root / 'docs' / 'REBUILD.md'), 'docs'),
                               (str(root / 'build' / 'legal'), 'legal')],
    hiddenimports=mp_hidden + tray_hidden,
    hookspath=[], runtime_hooks=[], excludes=['pytest', 'IPython'],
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
          name='JPM-FatigueGuard', debug=False, bootloader_ignore_signals=False,
          strip=False, upx=False, console=False)
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False,
               name='JPM-FatigueGuard')
