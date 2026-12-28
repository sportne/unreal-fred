"""Checks for the reference-driven eight-site correction trial."""

import unittest
from copy import deepcopy
from unittest.mock import patch

import shape_study as study


class StudyTests(unittest.TestCase):
    def test_floor_bounds(self):
        mass = {"eave": 3, "levels": 1, "roofs": [{"peak": 5, "eave": 3}]}
        cue = {"roof": "gable", "levels": 2, "porch": True}
        old = deepcopy(mass)
        fit = study.levels(mass, cue, 0)
        self.assertEqual(old, mass)
        self.assertEqual(fit["levels"], 2)
        self.assertAlmostEqual(fit["peak"] - fit["eave"], 2)
        for bad in (True, 0, 1.5, 5):
            with self.assertRaises(ValueError):
                study.levels(mass, dict(cue, levels=bad), 0)

    @unittest.skipUnless((study.PRIOR / "results.json").exists(), "requires local eight-site drafts")
    def test_corrections_and_porch_rollback(self):
        original = study.load(study.PRIOR / "results.json")
        out = study.evaluate("pass3")
        self.assertEqual(set(original), set(out["results"]))
        self.assertEqual(len(original), 8)
        audit = out["audit"]
        self.assertTrue(all(x.get("changed") and not x.get("held") for x in audit.values()))
        self.assertEqual(sum(x.get("porch", {}).get("posts", 0) > 0 for x in audit.values()), 5)
        self.assertEqual(sum("attached" in x for x in audit.values()), 2)
        self.assertEqual(
            sum(
                v["entry"]["levels"] != original[k]["entry"]["levels"]
                for k, v in out["results"].items()
            ),
            3,
        )
        for k, v in out["results"].items():
            self.assertEqual(v["checks"]["issues"] + v["checks"]["warnings"], [])
            self.assertEqual(v["checks"]["doors"], 1)
            err = v["median_error_m"]
            self.assertEqual(err["total"], err["samples"])
            if "initial_error_m" in audit[k]:
                self.assertLessEqual(err["corrected"], audit[k]["initial_error_m"])
        k = next(k for k, d in audit.items() if d.get("attached"))
        record = study.load(study.PRIOR / "inputs.json")[k]
        before = deepcopy(record)
        cue = study.load(study.HERE / "shape_cues.json")[k]
        refs = study.load(study.HERE / "holdout_evidence.json")[k]

        def reject(rec, trial, rows, cue):
            return rows, trial["entry"], {"status": "held"}

        with (
            patch("shape_porch.add_porch", reject),
            self.assertRaisesRegex(ValueError, "attached porch failed"),
        ):
            study.propose(record, original[k], cue, refs, "pass3")
        self.assertEqual(record, before)
