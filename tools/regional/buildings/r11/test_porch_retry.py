"""Keep the cover optional and preserve the new street orientation on a hold."""

import unittest
from unittest.mock import patch

import porch_retry as retry


class Retry(unittest.TestCase):
    def test_missing_projection(self):
        control = object()
        result, report = retry.try_cover(None, control, {}, {})
        self.assertIs(result, control)
        self.assertEqual(report["status"], "held")

    @unittest.skipUnless(
        (retry.PRIOR / "base/placements.json").exists(), "local eight required"
    )
    def test_street_and_cover_comparisons(self):
        before, after = retry.run()
        self.assertEqual(list(after["audit"]), retry.LOCKED)
        self.assertEqual(before["inputs"].keys(), after["inputs"].keys())
        for k, log in after["audit"].items():
            self.assertTrue(log["street"])
            self.assertEqual(log["status"], "added")
            self.assertTrue(log["estimated"])
            self.assertEqual(after["results"][k]["checks"]["issues"], [])
            self.assertEqual(after["results"][k]["checks"]["doors"], 1)
            a, b = (
                [p for p in v["placements"] if p["site"] == k] for v in (before, after)
            )
            self.assertEqual(retry.protected(a), retry.protected(b))
            if log["basis"] == "estimated full wall":
                self.assertTrue(log["rejected_spans"])
                self.assertEqual(
                    retry.load(retry.HERE / "porch_evidence.json")[k]["porch_span"],
                    "full",
                )
        control = retry.draft(
            [before[key] for key in ("inputs", "results", "placements")], k
        )
        with patch.object(
            retry,
            "add_porch",
            return_value=([], {}, {"status": "held", "reason": "blocked"}),
        ):
            retained, report = retry.try_cover(
                None, control, log["orientation"], {"porch_span": "partial_right"}
            )
            self.assertIs(retained, control)
            self.assertEqual(len(report["rejected_spans"]), 1)
