"""Check the new R11 holdout and verify any available local trial outputs."""

import unittest

from fresh import DEST, HERE, IDS, STUDY, load


class FreshTests(unittest.TestCase):
    def test_cohort(self):
        evidence, cues = [load(HERE / name) for name in ("fresh_evidence.json", "fresh_cues.json")]
        self.assertEqual(len(set(IDS)), 8)
        self.assertEqual(set(IDS), evidence.keys())
        self.assertEqual(set(IDS), cues.keys())
        self.assertTrue(set(IDS).isdisjoint(load(HERE / "holdout_evidence.json")))
        for k in IDS:
            record = evidence[k]
            self.assertEqual(record["id"], k)
            self.assertTrue(record["sources"] and record["aerial"]["identified"])
            self.assertGreater(record["aerial"]["views"], 0)
            self.assertIn(cues[k]["roof"], ("keep", "gable", "hip", "flat", "cross"))

    @unittest.skipUnless((DEST / "fitted/results.json").exists(), "requires local drafts")
    def test_holdout(self):
        screened = load(DEST / "base/selection.json")["screened"]
        self.assertEqual([r["id"] for r in screened if "skip" not in r], IDS)
        self.assertTrue(
            set(IDS).isdisjoint(x["id"] for x in load(STUDY / "selection.json")["screened"])
        )
        old, new = [load(DEST / v / "placements.json") for v in ("assisted", "fitted")]
        audit = load(DEST / "fitted/audit.json")
        result = load(DEST / "fitted/results.json")
        for k in IDS:
            self.assertEqual(result[k]["checks"]["doors"], 1)
            self.assertFalse(result[k]["checks"]["issues"])
            self.assertFalse(result[k]["checks"]["warnings"])
            self.assertEqual(
                [p for p in old if p["site"] == k] != [p for p in new if p["site"] == k],
                audit[k]["changed"],
            )
            self.assertFalse(audit[k].get("held") and audit[k]["changed"])
