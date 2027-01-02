"""Exercise the production schedules without contacting the reference host."""
import unittest

import renderer_trial as trial
import renderer_score as score


class TrialTests(unittest.TestCase):
    def test_pacing_and_camera_identity(self):
        rows = []
        for name in trial.CASES:
            p = trial.schedule(trial.features.CASES[name], f"fx{name}p", "test")
            self.assertTrue(p["paced"])
            self.assertIn("t.MaxFPS 60", p["startup"].split(","))
            self.assertFalse(p["photos"])
            windows = score.windows(p)
            self.assertEqual(sum(b-a for a, b in windows.values()), 840)
            rows.append((p["commands"], p["compact"], p["scripts"], p["windows"], p["score"]))
        for row in rows[1:]:
            self.assertEqual(rows[0], row)

    def test_imagery_never_scores(self):
        for name in trial.CASES:
            p = trial.schedule(trial.features.CASES[name], f"fx{name}g", "test")
            self.assertFalse(p["paced"])
            self.assertFalse(p["score"])
            self.assertEqual(len(p["photos"]), 25 + 2*60)
            with self.assertRaisesRegex(ValueError, "screenshots"):
                score.windows(p)
