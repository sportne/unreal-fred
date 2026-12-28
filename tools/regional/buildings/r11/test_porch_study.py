"""Checks on the observed porch envelope and isolated repeatability."""

import unittest

import porch_study as trial
from split_study import loadable


class EnvelopeTests(unittest.TestCase):
    def test_offset_and_irregular_plan(self):
        plan = {
            "id": "host",
            "footprint": [[0, 0], [8, 0], [8, 10], [0, 10]],
            "front": 0,
        }
        note = {
            "host": "host",
            "attached": "porch",
            "front": 0,
            "conditional_clearance": "isolated",
            "low_by_third": [2, 3, 1],
        }
        outline = {"id": "porch", "footprint": [[2, 0], [7, 0], [7, -2], [2, -2]]}
        self.assertEqual(trial.envelope(plan, note, outline), ([2, 7], 1.9))
        with self.assertRaisesRegex(ValueError, "projection evidence"):
            trial.envelope(dict(plan, front=2), note, outline)
        with self.assertRaisesRegex(ValueError, "projection evidence"):
            trial.envelope(plan, dict(note, low_by_third=[]), outline)
        outline["footprint"][3:] = [[6, -2], [6, -0.6], [2, -0.6]]
        with self.assertRaisesRegex(ValueError, "rectangular porch"):
            trial.envelope(plan, note, outline)

    @unittest.skipUnless(
        (trial.PRIOR / "placements.json").exists(), "requires split drafts"
    )
    def test_replay(self):
        data = trial.run()
        previous = trial.load(trial.PRIOR / "placements.json")
        self.assertEqual(trial.protected(previous), trial.protected(data["placements"]))
        self.assertEqual(
            [k for k, v in data["audit"].items() if not v["changed"]], ["VGIN:2320944"]
        )
        for r in data["results"].values():
            self.assertEqual(r["checks"]["doors"], 1)
            self.assertFalse(r["checks"]["issues"] or r["checks"]["warnings"])
        if (trial.TARGET / "placements.json").exists():
            self.assertEqual(
                loadable(data["placements"]),
                trial.load(trial.TARGET / "placements.json"),
            )
