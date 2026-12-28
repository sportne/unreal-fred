"""Synthetic ownership, footprint, approach and geometry checks for short returns."""

from copy import deepcopy
import json
from pathlib import Path
import sys
from unittest import TestCase

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from automatic.test_generator import neighbor, street
from combinations import engine, returns
from combinations.returns import sh
from production import fit

CUES = dict(floors=2, porch="full", bays=3, roof="front_gable")
HINTS = dict(steps="right", porch_roof="dark")


def fixture(both=True):
    site = street(6.2, 13, walk=-5)
    site.update(address="Unit", eligible_sides=["left", "rear", "right"])
    site["envelope"] = [[0, 0], [6.2, 0], [6.2, .9], [7.3, .9], [7.3, 13]]
    site["envelope"] += [[-.65, 13], [-.65, .9], [0, .9]] if both else [[0, 13]]
    ring = [[-.65 if both else .1, -1.5], [7.3, -1.5], [7.3, .9], [6.2, .9], [6.2, 0]]
    ring += [[0, 0], [0, .9], [-.65, .9]] if both else [[.1, 0]]
    site["auxiliary"].append(neighbor(ring, linked=True, inventory_parent=site["id"],
                                      has_owner=True, addressed=False))
    return site


class Returns(TestCase):
    def test_one_or_two_returns_replay_and_leave_the_approach_open(self):
        for both in (True, False):
            site = fixture(both)
            before = deepcopy(site)
            self.assertEqual(fit.revisit.describe(site, CUES, HINTS)["hold"], returns.BLOCKED)
            record = returns.recover(site, CUES, HINTS)
            model = engine.assemble(site, record)
            self.assertEqual(model, engine.assemble(site, json.loads(json.dumps(record))))
            self.assertEqual(site, before)
            self.assertEqual(record["decisions"]["porch_id"], "other")
            self.assertEqual(record["wing_canopy"]["skin"], "ink")
            shape = sh.Polygon(site["auxiliary"][0]["footprint"])
            roof = sh.Polygon(record["wing_canopy"]["outline"])
            self.assertTrue(roof.equals(shape))
            self.assertTrue(roof.exterior.is_ccw)
            tops = [sh.Polygon([p[:2] for p in xyz]).area
                    for part in model["economy"] if part["id"].endswith("attachment/porch/cover")
                    for slot, xyz, _ in model["definitions"][part["mesh"]] if slot == "iron"]
            self.assertAlmostEqual(sum(tops), roof.area)
            pad, = model["design"]["landings"]
            center, toe = pad["toe"]
            self.assertGreater(center, site["width"] * .57)
            self.assertAlmostEqual(record["surround"]["paving"][0][3], toe + .04)
            half = pad["extent"] / 2
            stair = sh.box(center - half, toe, center + half, 0)
            courses = record["courses"]
            deck = sh.union_all([sh.box(x, y, r, t)
                                 for x, y, _, r, t, _ in courses["deck"]["boxes"]])
            self.assertAlmostEqual(stair.intersection(deck).area, 0)
            self.assertGreater((deck | stair).intersection(shape).area / shape.area, .9)
            for x, y, _, r, t, _ in courses["collars"]["boxes"]:
                self.assertTrue(deck.contains(sh.box(x, y, r, t)))
                self.assertFalse(stair.intersects(sh.box(x, y, r, t)))

    def test_preserve_separate_owners_and_tall_parts(self):
        for change in (dict(addressed=True), dict(inventory_parent="elsewhere"),
                       dict(linked=False), dict(has_owner=False), dict(eave=5.1)):
            site = fixture()
            site["auxiliary"][0].update(change)
            with self.subTest(change=change), self.assertRaises(ValueError):
                returns.recover(site, CUES, HINTS)
        site = fixture()
        site["neighbors"].append(dict(site["auxiliary"][0], id="different"))
        with self.assertRaisesRegex(ValueError, "one linked"):
            returns.recover(site, CUES, HINTS)

    def test_preserve_hold_for_another_principal(self):
        site = fixture()
        row = dict(id=site["id"], ref=site["ref"], address=site["address"], auxiliary_ids=["other"])
        raw = dict(cues=CUES, features=HINTS, source="Test", date="2026-03-25",
                   confidence="high", terms="Test only")
        result = fit.draft(row, site, raw, {site["id"], "other"}, None, None)
        self.assertEqual(result["record"]["hold"], returns.BLOCKED)
        self.assertIn("exclusive", result["report"]["return_declined"])

    def test_reject_same_bounds_rectangle_and_neighbor_at_return(self):
        site = fixture()
        site["auxiliary"][0]["footprint"] = [[-.65, -1.5], [7.3, -1.5], [7.3, .9], [-.65, .9]]
        with self.assertRaisesRegex(ValueError, "occupied outline"):
            returns.recover(site, CUES, HINTS)
        site = fixture()
        # Same bounding box and nearly identical total area, but a thin
        # spike replaces most of the left return.
        site["auxiliary"][0]["footprint"][-1][0] = -.05
        with self.assertRaisesRegex(ValueError, "full return"):
            returns.recover(site, CUES, HINTS)
        site = fixture()
        site["neighbors"].append(neighbor([[7.25, .1], [8, .1], [8, .7], [7.25, .7]],
                                          id="retained", addressed=True))
        with self.assertRaisesRegex(ValueError, "another outline"):
            returns.recover(site, CUES, HINTS)

    def test_rising_return_and_observation_conflicts(self):
        site = fixture()
        for cues in ({"porch": "none"}, {"porch": "partial"}, {"floors": 1}):
            with self.assertRaises(ValueError):
                returns.recover(site, CUES | cues, HINTS)
        for row in site["grade_mm"]:
            row[-1] = 1800
        with self.assertRaisesRegex(ValueError, "grade"):
            returns.recover(site, CUES, HINTS)
        # A high survey sample entirely inside the right return. The front
        # landing and the perimeter of the raised deck still clear grade.
        site = fixture()
        site["stations"].insert(-1, 6.75)
        for row in site["grade_mm"]:
            row.insert(-1, -310)
        site["grade_mm"][6:6] = [[.45, -340, -340, -330, -310, 100, -310],
                                 [.9, -340, -340, -330, -310, -310, -310]]
        with self.assertRaisesRegex(ValueError, "grade"):
            returns.recover(site, CUES, HINTS)
