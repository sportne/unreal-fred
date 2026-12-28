"""Regression checks for separate R11 draft decisions on the locked second eight."""

import unittest
from contextlib import redirect_stdout
from io import StringIO
from unittest.mock import patch

import split_study as trial


@unittest.skipUnless((trial.DEST / "fitted/placements.json").exists(), "requires prior eight drafts")
class SplitTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with redirect_stdout(StringIO()):
            cls.data = trial.run()
        cls.log = cls.data["audit"]
        cls.results = cls.data["results"]

    def test_coverage_and_replay(self):
        self.assertEqual(list(self.log), trial.IDS)
        prior = trial.load(trial.DEST / "assisted/inputs.json")
        for k, v in self.results.items():
            self.assertEqual(v["checks"]["issues"] + v["checks"]["warnings"], [])
            self.assertEqual(v["checks"]["doors"], 1)
            self.assertEqual(prior[k]["plan"]["footprint"], self.data["inputs"][k]["plan"]["footprint"])
            self.assertLessEqual(
                self.log[k]["final_error_m"],
                self.log[k]["control_error_m"] + trial.MAX_INCREASE + 0.001,
            )
        if (trial.TARGET / "placements.json").exists():
            self.assertEqual(
                trial.loadable(self.data["placements"]), trial.load(trial.TARGET / "placements.json")
            )

    def test_conditional_sites_keep_entrance(self):
        conditional = {
            k for k, v in self.log.items() if v.get("orientation", {}).get("conditional_clearance")
        }
        self.assertEqual(len(conditional), 5)
        for k in conditional:
            note = self.log[k]
            fitted = k == "VGIN:2320944"
            self.assertEqual(note["porch"]["status"], "added" if fitted else "held")
            self.assertEqual(note["porch_changed"], fitted)
            self.assertTrue(note["orientation"]["attached"])
            self.assertEqual(self.data["inputs"][k]["plan"]["access"]["mode"], "road")
            self.assertEqual(bool(self.results[k]["entry"].get("porch")), fitted)

    def test_failures_do_not_cascade(self):
        split = self.log["VGIN:2317086"]
        self.assertIn("spacing", split["bays"])
        self.assertLess(split["final_error_m"], split["previous_error_m"])
        self.assertEqual(self.results["VGIN:2317019"]["entry"]["levels"], 1)
        self.assertEqual(self.log["VGIN:2317019"]["porch"]["status"], "held")
        self.assertEqual(self.log["VGIN:2320944"]["levels"], [1, 1, 2])
        self.assertFalse(self.log["VGIN:2321587"]["changed"])

    def test_rejected_porch_is_local(self):
        k = "VGIN:2317019"
        current = self.results[k]
        draft = trial.Draft(
            self.data["inputs"][k], current["mass"], current["entry"], [], current["checks"]
        )
        log = {}
        with patch.object(trial, "add_porch", side_effect=ValueError("injected rejection")):
            self.assertIs(trial.porch_stage(draft, draft, {"porch": False, "canopy": True}, log), draft)
        self.assertEqual(log["porch"], {"status": "held", "reason": "injected rejection"})
