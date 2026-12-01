import unittest
from fatigueguard.settings import sanitize


class SettingsSchemaTests(unittest.TestCase):
    def test_invalid_top_level_and_unknown_keys(self):
        for value in [None, [], 'text', 5]:
            self.assertEqual(sanitize(value), {})
        self.assertEqual(sanitize({'camera_password': 'ignored'}), {})

    def test_wrong_boolean_and_sensitivity_types_rejected(self):
        self.assertEqual(sanitize({'sound': 'false', 'autostart': 1, 'sensitivity': []}), {})
        self.assertEqual(sanitize({'sound': False, 'autostart': True, 'sensitivity': 'high'}),
                         {'sound': False, 'autostart': True, 'sensitivity': 'high'})

    def test_bad_calibration_cannot_reach_engine(self):
        for bad in [[], None, 'abc', {'eye_baseline': '0.3'}, {'eye_baseline': True},
                    {'eye_baseline': float('nan')}, {'eye_baseline': float('inf')},
                    {'eye_baseline': -.2}, {'eye_baseline': 10**1000}, {'pitch_baseline': 180}, {'mouth_baseline': 5}]:
            self.assertNotIn('calibration', sanitize({'calibration': bad}))

    def test_invalid_component_discards_entire_calibration(self):
        self.assertEqual(sanitize({'calibration': {'eye_baseline': .3, 'mouth_baseline': 'invalid'}}), {})

    def test_only_recognized_numeric_baselines_survive(self):
        self.assertEqual(sanitize({'calibration': {'eye_baseline': .3, 'pitch_baseline': -20,
                                                  'timestamp': 999, 'sensitivity': 'unknown'}}),
                         {'calibration': {'eye_baseline': .3, 'pitch_baseline': -20}})
