"""Check isolated comparisons with failed fits and earlier local drafts."""

import unittest
from unittest.mock import patch

import porch_holdout as trial


class PorchHoldout(unittest.TestCase):
    @unittest.skipUnless(
        (trial.TARGET / "base/placements.json").exists(), "requires local porch holdout"
    )
    def test_intact_pairs_on_locked_cohort(self):
        refs = trial.load(trial.HERE / "porch_evidence.json")
        before, revised = trial.run(trial.TARGET / "base", refs)
        self.assertEqual(list(revised["audit"]), trial.LOCKED)
        for k, log in revised["audit"].items():
            old, new = (
                [row for row in stage["placements"] if row["site"] == k]
                for stage in (before, revised)
            )
            self.assertEqual(trial.protected(old), trial.protected(new))
            self.assertEqual(log["changed"], old != new)
            if log["status"] == "held":
                self.assertEqual(old, new)
                self.assertTrue(log["reason"])
            self.assertEqual(revised["results"][k]["checks"]["doors"], 1)

    def test_unverified_reference_never_uses_old_evidence(self):
        record = {"plan": {"id": "house", "access": {"mode": "yard"}}}
        ref = {"street": "Example St", "porch": True, "id": "house", "verified": False}
        with (
            patch("split_entry.context", return_value=({}, [])),
            patch("split_entry.load", side_effect=AssertionError),
        ):
            site, prior, rows, note, cue = trial.control(record, {}, [], ref)
        self.assertIs(site, record)
        self.assertIn("corroboration", note["held"])
        with patch.object(trial, "attempt", side_effect=AssertionError):
            _, _, log = trial.compare(site, prior, rows, note, cue, {})
            self.assertEqual(log["reason"], note["held"])
            _, _, log = trial.compare(site, prior, rows, {}, {"porch": False}, {})
            self.assertEqual(log["status"], "held")

    def test_rejected_rebuild_cannot_authorize_a_porch(self):
        record = {"plan": {"front": 1}}
        prior = {"mass": {}, "checks": {}, "entry": {}}
        attempted = ({"plan": {"front": 0}}, {"attached": "strip"}, {"porch": True})
        with (
            patch.object(trial, "orient", return_value=attempted),
            patch.object(trial, "local_site", side_effect=ValueError("terrain gap")),
        ):
            result = trial.control(record, prior, [], {"porch": True})
        self.assertIs(result[0], record)
        self.assertEqual(result[3], {"attached": "strip", "held": "terrain gap"})
        self.assertEqual(trial.compare(*result, {})[2]["reason"], "terrain gap")

    def test_modified_door_reverts_to_control(self):
        prior = {"entry": {"porch": False}}
        rows = [{"id": "door", "mesh": "fitted_door"}]
        with patch.object(trial, "attempt", return_value=([], {}, {"status": "added"})):
            report, final, log = trial.compare({}, prior, rows, {}, {"porch": True}, {})
        self.assertIs(report, prior)
        self.assertIs(final, rows)
        self.assertIn("opening", log["reason"])

    @unittest.skipUnless(
        (trial.DEST / "base/placements.json").exists(), "requires earlier local drafts"
    )
    def test_repeat_on_previous_houses(self):
        refs, cues, fronts = [
            trial.load(trial.HERE / (name + ".json"))
            for name in ("fresh_evidence", "fresh_cues", "split_fronts")
        ]
        for k in refs:
            refs[k].update(cues[k])
            refs[k].update(fronts.get(k, {}))
        before, revised = trial.run(trial.DEST / "base", refs)
        self.assertEqual(before["inputs"], revised["inputs"])
        self.assertEqual(
            trial.protected(before["placements"]),
            trial.protected(revised["placements"]),
        )
        for k, log in revised["audit"].items():
            a, b = before["results"][k], revised["results"][k]
            self.assertEqual(a["mass"], b["mass"])
            self.assertEqual(log["changed"], cues[k]["porch"])
            if log["changed"]:
                self.assertEqual(log["orientation"]["host"], k)
                self.assertTrue(log["orientation"]["conditional_clearance"])
                self.assertFalse(a["entry"]["porch"])
                self.assertTrue(b["entry"]["porch"])
                self.assertEqual(b["checks"]["issues"] + b["checks"]["warnings"], [])
            else:
                self.assertEqual(a, b)
                self.assertEqual(log["triangle_delta"], 0)
                self.assertTrue(log["reason"])
