"""Filesystem settings and pure landmark geometry checks; no webcam claims."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from fatigueguard import settings
from fatigueguard.vision import distance, ratio


class SettingsTests(unittest.TestCase):
    def test_round_trip_does_not_write_images_or_frames(self):
        with tempfile.TemporaryDirectory() as root, patch.dict(os.environ, {'LOCALAPPDATA': root}):
            data = {'sensitivity': 'high', 'sound': False, 'calibration': {'eye_baseline': .3}}
            settings.save(data)
            self.assertEqual(settings.load(), data)
            files = [p for p in Path(root).rglob('*') if p.is_file()]
            self.assertEqual([p.name for p in files], ['settings.json'])

    def test_missing_or_broken_settings_fall_back(self):
        with tempfile.TemporaryDirectory() as root, patch.dict(os.environ, {'LOCALAPPDATA': root}):
            self.assertEqual(settings.load(), {})
            settings_path = settings.settings_path()
            settings_path.parent.mkdir(parents=True)
            for content in ['{bad', '[]', 'null']:
                settings_path.write_text(content, encoding='utf-8')
                self.assertEqual(settings.load(), {})

    def test_replacing_settings_leaves_no_temporary_file(self):
        with tempfile.TemporaryDirectory() as root, patch.dict(os.environ, {'LOCALAPPDATA': root}):
            settings.save({'sound': True})
            settings.save({'sound': False})
            self.assertEqual(settings.load(), {'sound': False})
            self.assertFalse(settings.settings_path().with_suffix('.tmp').exists())

    @unittest.skipIf(os.name == 'nt', 'This case verifies unsupported-platform behavior')
    def test_autostart_cannot_silently_succeed_on_non_windows(self):
        with self.assertRaises(OSError):
            settings.set_autostart(True)
        settings.set_autostart(False)


class LandmarkGeometryTests(unittest.TestCase):
    def test_eye_ratio_matches_known_geometry(self):
        points = [(0, 0), (10, 0), (2, 2), (2, -2), (8, 2), (8, -2)]
        self.assertAlmostEqual(ratio(points, (0, 1), [(2, 3), (4, 5)]), .4)

    def test_ratio_invariant_to_image_scaling_and_translation(self):
        points = [(0, 0), (10, 0), (5, 2), (5, -2)]
        transformed = [(x * 4 + 71, y * 4 - 19) for x, y in points]
        self.assertAlmostEqual(ratio(points, (0, 1), [(2, 3)]), ratio(transformed, (0, 1), [(2, 3)]))

    def test_degenerate_eye_width_is_rejected_as_zero(self):
        self.assertEqual(ratio([(0, 0), (0, 0)], (0, 1), [(0, 1)]), 0)

    def test_distance_is_euclidean(self):
        self.assertEqual(distance((0, 0), (3, 4)), 5)
