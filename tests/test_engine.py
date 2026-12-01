import math
import unittest
from fatigueguard.engine import Calibration, Config, Engine, Sample, State


class EngineTests(unittest.TestCase):
    def sample(self, t, ear=.28, mar=.12, pitch=0, reliable=True):
        return Sample(t, ear, mar, pitch, reliable)

    def feed(self, engine, start, duration, **metrics):
        result = None
        for i in range(round(duration * 10) + 1):
            result = engine.update(self.sample(start + i / 10, **metrics))
        return result

    def test_exact_five_states(self):
        self.assertEqual({s.value for s in State}, {"Normal", "Preventivo", "Fatiga elevada", "Somnolencia elevada", "Sin señal fiable"})

    def test_normal_and_blink(self):
        e = Engine()
        self.feed(e, 0, 2)
        e.update(self.sample(2.1, ear=.1))
        e.update(self.sample(2.2, ear=.1))
        r = e.update(self.sample(2.3))
        self.assertEqual(r.blink_count, 1)
        self.assertEqual(r.state, State.NORMAL)

    def test_long_closure_escalates_without_waiting_for_reopen(self):
        e = Engine()
        self.assertEqual(self.feed(e, 0, 1.1, ear=.1).state, State.FATIGUE)
        self.assertEqual(self.feed(e, 1.2, 1, ear=.1).state, State.DROWSY)

    def test_short_blink_does_not_cause_perclos_alarm_at_start(self):
        e = Engine()
        self.feed(e, 0, .3, ear=.1)
        self.assertEqual(e.update(self.sample(.4)).state, State.NORMAL)

    def test_yawn_counted_once_until_mouth_closes(self):
        e = Engine()
        r = self.feed(e, 0, 5, mar=.8)
        self.assertEqual(r.yawn_count, 1)
        self.assertEqual(r.state, State.PREVENTIVE)
        self.feed(e, 5.1, .5)
        r = self.feed(e, 5.7, 2, mar=.8)
        self.assertEqual(r.yawn_count, 2)

    def test_nod_counted_once_per_episode(self):
        e = Engine()
        r = self.feed(e, 0, 3, pitch=25)
        self.assertEqual(r.nod_count, 1)
        self.assertEqual(r.state, State.PREVENTIVE)

    def test_signal_loss_cannot_accumulate_closed_duration(self):
        e = Engine()
        self.feed(e, 0, .5, ear=.1)
        r = e.update(self.sample(.6, reliable=False))
        self.assertEqual(r.state, State.UNRELIABLE)
        r = e.update(self.sample(5, ear=.1))
        self.assertEqual(r.closed_seconds, 0)
        self.assertEqual(r.state, State.NORMAL)

    def test_capture_gap_resets_evidence(self):
        e = Engine()
        self.feed(e, 0, .5, ear=.1)
        r = e.update(self.sample(8, ear=.1))
        self.assertEqual(r.closed_seconds, 0)
        self.assertEqual(r.perclos, 0)

    def test_nonfinite_or_unphysical_metrics_are_unreliable(self):
        for bad in [self.sample(0, ear=math.nan), self.sample(0, pitch=math.inf), self.sample(0, ear=0), self.sample(0, mar=-1)]:
            self.assertEqual(Engine().update(bad).state, State.UNRELIABLE)

    def test_nonmonotonic_time_rejected(self):
        e = Engine()
        e.update(self.sample(2))
        with self.assertRaises(ValueError):
            e.update(self.sample(2))

    def test_recovery_requires_stable_observation(self):
        e = Engine()
        self.feed(e, 0, 2.1, ear=.1)
        self.assertEqual(self.feed(e, 2.2, 1).state, State.DROWSY)
        self.assertEqual(self.feed(e, 3.3, 5).state, State.NORMAL)

    def test_sensitivity_changes_prolonged_closure_threshold(self):
        high = self.feed(Engine(Config(sensitivity='high')), 0, 1.8, ear=.1)
        low = self.feed(Engine(Config(sensitivity='low')), 0, 1.8, ear=.1)
        self.assertEqual(high.state, State.DROWSY)
        self.assertEqual(low.state, State.FATIGUE)

    def test_event_expiration(self):
        e = Engine()
        self.feed(e, 0, 2, mar=.8)
        r = self.feed(e, 2.1, 66)
        self.assertEqual(r.yawn_count, 0)
        self.assertEqual(r.state, State.NORMAL)

    def test_personal_eye_baseline_changes_threshold(self):
        small = Engine(Config(eye_baseline=.18))
        normal = Engine(Config(eye_baseline=.3))
        self.assertEqual(self.feed(small, 0, 2.2, ear=.15).state, State.NORMAL)
        self.assertEqual(self.feed(normal, 0, 2.2, ear=.15).state, State.DROWSY)

    def test_perclos_uses_time_and_triggers_with_observation(self):
        e = Engine()
        # Repeated 0.6s closures with 0.4s open: no prolonged episode,
        # but high cumulative closed-eye time once enough data exist.
        r = None
        for i in range(251):
            r = e.update(self.sample(i / 10, ear=.1 if i % 10 < 6 else .28))
        self.assertGreater(r.perclos, .5)
        self.assertEqual(r.state, State.FATIGUE)

    def test_yawns_and_nods_combined_escalate(self):
        e = Engine()
        self.feed(e, 0, 2, mar=.8, pitch=25)
        self.feed(e, 2.1, .5)
        r = self.feed(e, 2.7, 2, mar=.8, pitch=25)
        self.assertEqual(r.yawn_count, 2)
        self.assertEqual(r.nod_count, 2)
        self.assertEqual(r.state, State.DROWSY)

    def test_invalid_config_rejected(self):
        for kwargs in [dict(sensitivity='bogus'), dict(eye_baseline=math.nan), dict(eye_baseline=0)]:
            with self.assertRaises(ValueError):
                Config(**kwargs)


class CalibrationTests(unittest.TestCase):
    def test_requires_sufficient_samples_and_duration(self):
        c = Calibration()
        with self.assertRaises(ValueError):
            c.finish()
        for i in range(30):
            c.add(Sample(i / 10, .3, .1, 4))
        with self.assertRaises(ValueError):
            c.finish()

    def test_median_rejects_outliers_and_unreliable_frames(self):
        c = Calibration()
        for i in range(61):
            c.add(Sample(i / 10, .3 if i != 20 else .1, .1, 4))
        c.add(Sample(7, .01, 1, 60, False))
        cfg = c.finish('high')
        self.assertEqual(cfg.eye_baseline, .3)
        self.assertEqual(cfg.pitch_baseline, 4)
        self.assertEqual(cfg.sensitivity, 'high')

    def test_closed_eye_calibration_refused(self):
        c = Calibration()
        for i in range(61):
            c.add(Sample(i / 10, .1, .1, 0))
        with self.assertRaises(ValueError):
            c.finish()


if __name__ == '__main__':
    unittest.main()
