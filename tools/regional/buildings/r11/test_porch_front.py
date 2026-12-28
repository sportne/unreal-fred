"""Read-only checks of pinned entries, conditional exclusions and mapped spans."""

import json
import unittest
from copy import deepcopy
from unittest.mock import patch

import porch_front as front
from porch_front import np, sh, shape
from porch_holdout import HERE, LOCKED, TARGET, load


class PinnedEntry(unittest.TestCase):
    def setUp(self):
        self.plan = {
            "id": "host",
            "ground": 10,
            "front": 2,
            "suppress": [0, 1],
            "access": {"mode": "yard"},
            "footprint": [[0, 0], [6, -6], [12, 0], [6, 6]],
        }
        self.strip = {
            "id": "strip",
            "footprint": [[3.8, -3.8], [6, -6], [4.5, -7.5], [2.3, -5.3]],
        }
        self.plans = [self.plan, self.strip]
        self.road = {"name": "Example St", "width": 4, "xy": [[-16, 4], [4, -16]]}
        self.other = sh.box(7, 3, 8, 4)
        neighbors = self.other.union(sh.Polygon(self.strip["footprint"]))
        self.record = {"plan": self.plan, "neighbors": sh.geometry.mapping(neighbors)}
        self.cue = {
            "street": "Example St",
            "porch": True,
            "porch_side": "SW",
            "porch_span": "partial_right",
        }
        self.ref = dict(
            self.cue,
            id="host",
            name="1 Example Street",
            type="house",
            verified=True,
            street_edge=0,
            aerial={
                "id": "host",
                "identified": True,
                "confidence": "high",
                "source": "fixture",
                "pin_check": "checked",
                "dates": {"N": "2026-01-02", "E": "2026-01-02"},
                "features_confidence": "moderate",
            },
        )
        self.enterContext(
            patch.object(
                front, "context", return_value=({"road": self.road}, self.plans)
            )
        )
        self.cloud = self.enterContext(
            patch.object(front, "returns", return_value=np.empty((0, 3)))
        )

    def orient(self):
        return front.orient(self.record, self.cue, self.ref)

    def test_offset_clear_path_no_height_support(self):
        original = deepcopy((self.record, self.ref, self.plans, self.cue))
        site, note, _ = self.orient()
        self.assertEqual(site["plan"]["front"], 0)
        self.assertEqual(site["plan"]["suppress"], [1])
        self.assertEqual(note["attached"], "strip")
        self.assertTrue(note["porch_allowed"])
        self.assertTrue(shape(site["neighbors"]).equals(self.other))
        self.assertEqual(note["low_by_third"], [0, 0, 0])
        self.assertIsNone(note["median_height"])
        self.assertIn("uncertain", note["roof_height"])
        self.assertEqual(original, (self.record, self.ref, self.plans, self.cue))
        json.dumps(note, allow_nan=False)

    def test_visual_support_required_even_when_strip_aligned(self):
        self.ref["porch"] = False
        site, note, _ = self.orient()
        self.assertEqual(site["plan"]["front"], 0)
        self.assertEqual(site["neighbors"], self.record["neighbors"])
        self.assertNotIn("attached", note)
        self.cloud.assert_not_called()

    def test_pin_or_street_disagreement(self):
        for change in ({"street_edge": 1}, {"street_edge": -1}, {"verified": False}):
            with self.assertRaises(ValueError):
                front.orient(self.record, self.cue, dict(self.ref, **change))
        self.road["name"] = "Other St"
        with self.assertRaisesRegex(ValueError, "named road"):
            self.orient()
        self.road.update(name="Example St", xy=[[-3, -9], [-8, -14]])
        with self.assertRaisesRegex(ValueError, "named road"):
            self.orient()

    def test_overlapping_neighbor_even_if_union_unchanged(self):
        self.plans.append(
            {"id": "smaller", "footprint": [[4, -5], [4.5, -5], [4, -5.5]]}
        )
        with self.assertRaisesRegex(ValueError, "overlapping"):
            self.orient()
        self.plans[-1] = dict(self.strip, id="duplicate")
        with self.assertRaisesRegex(ValueError, "ambiguous"):
            self.orient()

    def test_merged_component_never_cut_away(self):
        neighbor = sh.box(4.3, -8, 6.5, -6.2)
        merged = shape(self.record["neighbors"]).union(neighbor)
        self.record["neighbors"] = sh.geometry.mapping(merged)
        site, note, _ = self.orient()
        self.assertNotIn("attached", note)
        self.assertTrue(shape(site["neighbors"]).equals(merged))

    def test_route_still_blocked(self):
        blocked = shape(self.record["neighbors"]).union(sh.box(-1, -7, 1, -5))
        self.record["neighbors"] = sh.geometry.mapping(blocked)
        with self.assertRaisesRegex(ValueError, "obstructed"):
            self.orient()

    def test_notch_and_width_limits(self):
        facade = np.array([[0, 0], [8, 0], [8, -9], [0, -9]])
        notch = sh.box(0, 0, 8, 2).difference(sh.box(1, 0.5, 4, 3))
        self.assertIsNone(front.strip_fit(notch, facade, 8, "full"))
        fit = front.strip_fit(sh.box(5.4, 0, 8, 2), facade, 8, "partial_right")
        self.assertIn("porch_reason", fit)
        self.assertNotIn("span", fit)


@unittest.skipUnless(
    (TARGET / "base/inputs.json").exists(), "requires local porch holdout"
)
class Replay(unittest.TestCase):
    def test_locked_eight(self):
        inputs = load(TARGET / "base/inputs.json")
        refs = load(HERE / "porch_evidence.json")
        approaches = load(HERE / "porch_approaches.json")
        self.assertEqual(list(inputs), LOCKED)
        plans = {p["id"]: p for p in front.context()[1]}
        notes = []
        for k, i in zip(LOCKED, [2, 1, 1, 1, 1, 1, 1, 1], strict=True):
            ref = dict(refs[k], **approaches[k])
            cue = {
                key: ref[key] for key in ("street", "porch", "porch_side", "porch_span")
            }
            site, note, _ = front.orient(inputs[k], cue, ref)
            self.assertEqual(
                (site["plan"]["front"], note["front"], note["host"]), (i, i, k)
            )
            self.assertTrue(note["conditional_clearance"])
            self.assertNotIn(note["attached"], inputs)
            poly = sh.Polygon(plans[note["attached"]]["footprint"])
            before = shape(inputs[k]["neighbors"])
            self.assertTrue(any(poly.equals(q) for q in sh.get_parts(before)))
            self.assertTrue(shape(site["neighbors"]).equals(before.difference(poly)))
            self.assertGreaterEqual(note["span"][1] - note["span"][0], 2.8)
            self.assertGreaterEqual(note["deck_coverage"], 0.90)
            notes.append(note)
        self.assertEqual(len({n["attached"] for n in notes}), 8)
        self.assertIn("clipped", notes[2])
        self.assertIn("span_uncertainty", notes[6])
        self.assertGreater(notes[-1]["span"][0], 4.6)
        self.assertEqual(notes[-1]["low_by_third"], [5, 9, 0])
