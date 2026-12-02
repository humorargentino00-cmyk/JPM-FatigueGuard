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

    def cli():
        from fatigueguard.cli import main
        from mcp import Client, ClientSession
        from mcp.client.stdio import stdio_client
        return {'cli': main.__name__, 'mcp_client': ClientSession.__name__,
                'mcp_v2_client': Client.__name__,
                'mcp_stdio': stdio_client.__name__, 'camera_started': False,
                'daemon_started': False}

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

    def audio():
        import winsound
        if not callable(winsound.MessageBeep):
            raise AssertionError('Missing Windows sound API')
        return {'audio_played': False, 'popup_opened': False}

    def resources():
        if not getattr(sys, 'frozen', False):
            return {'skipped': 'Frozen resources can only be checked in packaged executable'}
        base = Path(sys._MEIPASS)
        forbidden = list(base.rglob('opencv_videoio_ffmpeg*'))
        if forbidden:
            raise AssertionError(f'Unused FFmpeg backend shipped: {forbidden}')
        required = ['LICENSE', 'docs/THIRD_PARTY.md', 'docs/REBUILD.md',
                    'fatigueguard/openapi.json', 'scripts/manage-path.ps1',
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

    check('cli_and_official_mcp_imports', cli)
    check('mediapipe_graph_blank_image', vision)
    check('windows_audio_import', audio)
    check('frozen_resources_and_licenses', resources)
    report['passed'] = all(item['passed'] for item in report['checks'])
    target = Path(report_path).resolve()
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding='utf8')
    return 0 if report['passed'] else 1
