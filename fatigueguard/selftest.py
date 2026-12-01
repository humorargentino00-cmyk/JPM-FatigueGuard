"""Frozen-application smoke checks, without webcam access or playing audio."""
import json
from pathlib import Path
import platform
import sys
import traceback


def run(report_path):
    report = {'platform': platform.platform(), 'python': sys.version,
              'frozen': bool(getattr(sys, 'frozen', False)), 'checks': []}

    def check(name, callback):
        try:
            details = callback()
            report['checks'].append({'name': name, 'passed': True, 'details': details})
        except Exception:
            report['checks'].append({'name': name, 'passed': False,
                                     'error': traceback.format_exc()})

    def gui():
        import tkinter as tk
        from tkinter import ttk
        from fatigueguard.__main__ import App
        root = tk.Tk()
        try:
            root.withdraw()
            ttk.Label(root, text='Frozen smoke check').pack()
            root.update_idletasks()
            root.update()
            return {'tk': root.tk.call('info', 'patchlevel'), 'app_import': App.__name__}
        finally:
            root.destroy()

    def vision():
        import cv2
        import mediapipe as mp
        import numpy as np
        from fatigueguard import vision
        image = np.zeros((128, 128, 3), dtype=np.uint8)
        rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        with mp.solutions.face_mesh.FaceMesh(
            static_image_mode=False, max_num_faces=2, refine_landmarks=False,
            min_detection_confidence=.6, min_tracking_confidence=.6,
        ) as mesh:
            result = mesh.process(rgb)
        if result.multi_face_landmarks:
            raise AssertionError('Unexpected face in blank image')
        return {'opencv': cv2.__version__, 'mediapipe': mp.__version__,
                'numpy': np.__version__, 'blank_image_faces': 0,
                'camera_module': vision.__name__, 'webcam_opened': False}

    def tray_audio():
        import pystray
        from PIL import Image
        import winsound
        if pystray.Icon.__module__ != 'pystray._win32':
            raise AssertionError(f'Unexpected tray backend: {pystray.Icon.__module__}')
        icon = pystray.Icon('fatigueguard-selftest', Image.new('RGB', (16, 16)), 'Smoke check')
        if not callable(winsound.MessageBeep):
            raise AssertionError('Missing Windows sound API')
        return {'backend': type(icon).__module__, 'audio_played': False,
                'tray_started': False}

    def resources():
        if not getattr(sys, 'frozen', False):
            return {'skipped': 'Frozen resources can only be checked in packaged executable'}
        base = Path(sys._MEIPASS)
        forbidden = list(base.rglob('opencv_videoio_ffmpeg*'))
        if forbidden:
            raise AssertionError(f'Unused FFmpeg backend shipped: {forbidden}')
        required = ['LICENSE', 'docs/THIRD_PARTY.md', 'docs/REBUILD.md',
                    'legal/CPython/LICENSE.txt', 'legal/inventory.json',
                    'legal/pystray-source.json', 'legal/pystray-0.19.5.tar.gz',
                    'mediapipe/modules/face_landmark/face_landmark.tflite',
                    'mediapipe/modules/face_landmark/face_landmark_front_cpu.binarypb',
                    'mediapipe/modules/face_detection/face_detection_short_range.tflite']
        for relative in required:
            path = base / relative
            if not path.is_file() or path.stat().st_size == 0:
                raise AssertionError(f'Missing packaged resource: {relative}')
        for component in ('Tcl', 'Tk'):
            folder = base / 'legal' / component
            if not folder.is_dir() or not any(p.is_file() and p.stat().st_size for p in folder.iterdir()):
                raise AssertionError(f'Missing {component} notices')
        return {'required_resources': required, 'ffmpeg_files': 0,
                'runtime_notices': ['CPython', 'Tcl', 'Tk']}

    check('gui_import_and_tk', gui)
    check('mediapipe_graph_blank_image', vision)
    check('windows_tray_and_audio_imports', tray_audio)
    check('frozen_resources_and_licenses', resources)
    report['passed'] = all(item['passed'] for item in report['checks'])
    target = Path(report_path).resolve()
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding='utf8')
    return 0 if report['passed'] else 1
