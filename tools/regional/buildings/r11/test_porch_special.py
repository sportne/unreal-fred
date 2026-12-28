"""Offline entrance cover checks against the split study, with no scene writes."""

import json
import unittest
from copy import deepcopy
from pathlib import Path

from experiment import residuals, sh
from fit import ROLLOUT
from porch_special import CAROLINE, POST, PRINCE, add_special

STUDY = ROLLOUT / "R11/split/revised"


class UnsupportedTests(unittest.TestCase):
    def test_only_evidenced_sites_and_cues(self):
        for site, cue in (("other", {"canopy": True}), (POST, {}), (PRINCE, {"porch": True})):
            rows, entry = [], {}
            result = add_special({"plan": {"id": site}}, {"entry": entry}, rows, cue)
            self.assertEqual(result, (rows, entry, {"status": "no cue"}))


@unittest.skipUnless((STUDY / "placements.json").exists(), "requires the R11 split draft")
class DraftTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs, cls.results, cls.placements = [
            json.loads((STUDY / f"{name}.json").read_bytes())
            for name in ("inputs", "results", "placements")
        ]
        cls.cues = json.loads(Path(__file__).with_name("fresh_cues.json").read_bytes())

    def draft(self, k):
        rows = [p for p in self.placements if p["site"] == k]
        return deepcopy((self.inputs[k], self.results[k], rows, self.cues[k]))

    def test_retain_stoop_and_main_roof(self):
        for k, depth, count in ((POST, 2.28, 0), (PRINCE, 1.16, 0), (CAROLINE, 1.36, 2)):
            with self.subTest(site=k):
                record, result, rows, cue = self.draft(k)
                proposed, entry, note = add_special(record, result, rows, cue)
                self.assertEqual(note["status"], "added", note)
                self.assertEqual((record, result, rows, cue), self.draft(k))
                self.assertEqual((note["depth"], note["posts"]), (depth, count))
                self.assertTrue(all(p in proposed for p in rows if p["mesh"] != "r9_hood"))
                self.assertFalse(any(p["mesh"] == "r9_hood" for p in proposed))
                self.assertEqual(entry["toe_y"], result["entry"]["toe_y"])
                if k == PRINCE:
                    # The residential Blender panel UV pass requires one d_ material.
                    face = next(p for p in proposed if p["id"].endswith("/canopy/gable/peak"))
                    self.assertEqual(face["overrides"], {"cream": "d_" + entry["finish"]})
                errors, total = residuals(record, {"old": rows, "new": proposed})
                self.assertEqual(len(errors["new"]), total)
                self.assertEqual(errors["new"].tolist(), errors["old"].tolist())
                again = add_special(record, dict(result, entry=entry), proposed, cue)
                self.assertEqual(again, (proposed, entry, {"status": "existing"}))

    def test_blocked_projection_and_street(self):
        record, result, rows, cue = self.draft(POST)
        panel = next(p for p in rows if p["mesh"] == "fitted_door")
        record["neighbors"] = sh.geometry.mapping(sh.Point(panel["loc"][:2]).buffer(1))
        self.assert_held(record, result, rows, cue, "obstructed projection")
        record["plan"]["access"]["mode"] = "yard"
        self.assert_held(record, result, rows, cue, "unverified street face")

    def test_upper_sill_and_capital_clearance(self):
        for k in (PRINCE, CAROLINE):
            record, result, rows, cue = self.draft(k)
            door = next(p for p in rows if p["mesh"] == "fitted_door")
            if k == PRINCE:
                upper = next(p for p in rows if p["id"] == door["id"][:-1] + "1")
                upper["loc"][2] -= 0.21
            else:
                # Widen the casing until the column overlaps only its outer edge.
                door["scale"][0] = 1.45
            self.assert_held(record, result, rows, cue, "cover meets casing or roof")

    def assert_held(self, record, result, rows, cue, reason):
        proposal, entry, note = add_special(record, result, rows, cue)
        self.assertIs(proposal, rows)
        self.assertIs(entry, result["entry"])
        self.assertEqual(note, {"status": "held", "reason": reason})
