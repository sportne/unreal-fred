"""Synthetic tests for R11 frontage proposals. No local review files required."""

import json
import sys
import unittest
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[4] / "Saved/regional-rollout/R9/sites/lib"))
from facade_rules import classify
from shapely.geometry import box, mapping


class FacadeRules(unittest.TestCase):
    def setUp(self):
        self.record = {
            "plan": {
                "id": "test",
                "front": 3,
                "footprint": [[8, 0], [8, 14], [0, 14], [0, 0]],
                "access": {"mode": "road", "distance": 7},
            },
            "neighbors": mapping(box(-8, 0, -3, 10)),
        }
        self.roof = {"kind": "gable", "support": 50, "samples": 80, "fallback": False}
        self.result = {
            "issues": [],
            "mass": {"roofs": [self.roof]},
            "entry": {"levels": 2, "finish": "cream"},
        }
        self.review = {
            "id": "test",
            "verified": True,
            "source": "review",
            "confidence": "moderate",
            "type": "shop",
            "type_confidence": "high",
            "finish": "brick",
            "finish_confidence": "moderate",
        }

    def propose(self, **changes):
        return classify(self.record, self.result, dict(self.review, **changes))

    def test_geometry_never_claims_a_finish_or_occupancy(self):
        before = classify(self.record, self.result)
        self.assertEqual(
            (before["type"], before["finish"], before["confidence"]), ("house", None, "low")
        )
        self.record["plan"].update(style="workshop", finish="Clay", business="Shop")
        self.assertEqual(classify(self.record, self.result), before)
        self.record["plan"]["access"]["distance"] = 40
        self.assertEqual(classify(self.record, self.result)["type"], "unknown")

    def test_row_requires_continuous_side_contact_from_the_front(self):
        self.result["entry"]["roof_specs"] = [dict(self.roof, kind="flat")]
        for neighbor, expected in (
            (box(-6, 0, -0.2, 8), "row"),
            (box(8.2, 0, 12, 8), "row"),
            (box(-6, 6, -0.2, 14), "unknown"),
            (box(-6, 0, -0.2, 1), "unknown"),
        ):
            with self.subTest(neighbor=neighbor):
                self.record["neighbors"] = mapping(neighbor)
                self.assertEqual(classify(self.record, self.result)["type"], expected)

    def test_weak_profile_or_partial_front_is_inconclusive(self):
        self.roof["support"] = 8
        self.assertEqual(classify(self.record, self.result)["type"], "unknown")
        self.roof["support"] = 50
        self.record["plan"]["footprint"][0] = [2.5, 0]
        self.assertEqual(classify(self.record, self.result)["type"], "unknown")

    def test_rejected_observation_does_not_modify_any_feature(self):
        before = classify(self.record, self.result)
        for changes in (
            {"verified": False},
            {"verified": "true"},
            {"id": "wrong"},
            {"confidence": "low"},
            {"source": " "},
            {"source": None},
        ):
            with self.subTest(changes=changes):
                self.assertEqual(self.propose(**changes), before)

    def test_features_qualify_independently_and_cannot_exceed_identity(self):
        original = json.dumps([self.record, self.result, self.review])
        self.assertEqual(self.propose()["confidence"], "moderate")
        self.assertEqual(self.propose(confidence="high")["confidence"], "high")
        self.assertIsNone(self.propose(finish_confidence="low")["finish"])
        self.assertIsNone(self.propose(finish="red")["finish"])
        result = self.propose(type_confidence=None, finish_confidence="high")
        self.assertEqual((result["type"], result["confidence"]), ("house", "low"))
        self.assertEqual((result["finish"], result["finish_confidence"]), ("brick", "moderate"))
        self.assertEqual(json.dumps([self.record, self.result, self.review]), original)
        json.dumps(result, allow_nan=False)

    def test_group_only_on_supported_house_floors(self):
        self.review.update(group=3, group_confidence="high")
        self.assertNotIn("group", self.propose())
        self.review["type"] = "house"
        self.assertEqual(self.propose()["group_levels"], [0, 1])
        self.assertEqual(self.propose(group=2, group_levels=[1])["group_levels"], [1])
        self.assertEqual(self.propose()["group_confidence"], "moderate")
        self.assertNotIn("group", self.propose(group_confidence="low"))
        self.assertNotIn("group", self.propose(group=4))
        for floors in (None, [], [True], [-1], [0, 2]):
            self.assertNotIn("group", self.propose(group_levels=floors))

    def test_evidence_cannot_release_a_hold(self):
        self.result["issues"] = ["neighbor overlap"]
        self.assertEqual(self.propose()["type"], "unknown")
        self.assertIsNone(self.propose()["finish"])

    def test_upper_count_needs_a_verified_two_storey_shop(self):
        self.review.update(upper_count=2, upper_count_confidence="high")
        self.assertEqual(self.propose()["upper_count"], 2)
        self.assertEqual(self.propose()["upper_count_confidence"], "moderate")
        self.assertNotIn("upper_count", self.propose(upper_count_confidence="low"))
        self.assertNotIn("upper_count", self.propose(type="house"))
        self.assertNotIn("upper_count", self.propose(upper_count=3))
        self.result["entry"]["levels"] = 3
        self.assertNotIn("upper_count", self.propose())


if __name__ == "__main__":
    unittest.main()
