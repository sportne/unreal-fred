"""Synthetic R11 houses. No geographic inputs or editor needed."""

import json
import sys
import unittest

from fit import ROLLOUT

sys.path.append(str(ROLLOUT / "R9/sites/lib"))
from assembly import assemble, bases, roof_sections
from shapely import Polygon, box, union_all


def grade(points):
    return [10 + 0.02 * x for x, y in points]


def scene():
    ring = [[0, 0], [9, 0], [9, 6], [4, 6], [4, 11], [0, 11]]
    plan = {
        "id": "synthetic",
        "footprint": ring,
        "front": 0,
        "access": {"door": [4.5, 0], "destination": [4.5, -8]},
    }
    mass = {
        "outline": ring,
        "boxes": [[0, 0, 9, 6], [0, 4, 4, 11]],
        "eave": 16.5,
        "levels": 2,
        "roofs": [
            {"kind": "gable", "axis": "x", "peak": 18.6, "eave": 16.5},
            {"kind": "gable", "axis": "y", "peak": 18.2, "eave": 16.5},
        ],
    }
    return plan, mass


class AssemblyTests(unittest.TestCase):
    def test_displaced_ridge_on_either_axis(self):
        plan, mass = scene()
        for axis, fixed, split in (("x", 1, 1.5), ("y", 0, 2.25)):
            mass["roofs"][0].update(axis=axis, ridge_fraction=0.25)
            rows, info = assemble(plan, mass, grade, Polygon())
            sheds = [p for p in rows if p["mesh"] == "r9_shed"]
            self.assertEqual(len(sheds), 2)
            for p in sheds:
                self.assertAlmostEqual(p["loc"][fixed], split)
                self.assertAlmostEqual(p["loc"][2] + 0.72 * p["scale"][2], 18.6)
                self.assertAlmostEqual(p["loc"][2] - 0.12 * p["scale"][2], 16.5)
            self.assertAlmostEqual(sum(p["scale"][1] * 4 for p in sheds), split * 4)
            self.assertAlmostEqual((sheds[0]["yaw"] - sheds[1]["yaw"]) % 360, 180)
            if axis == "x":
                self.assertEqual(info["roof_boxes"][1][1], split)

    def test_cross_gable_and_grade(self):
        plan, mass = scene()
        rows, info = assemble(plan, mass, grade, Polygon())
        json.dumps([rows, info], allow_nan=False)
        self.assertEqual((rows, info), assemble(plan, mass, grade, Polygon()))
        self.assertEqual(len(rows), len({p["id"] for p in rows}))
        self.assertEqual(sum(w * d for _, _, w, d in bases(mass["outline"])), 74)
        self.assertEqual(info["roof_boxes"][1][1], 3)
        self.assertEqual(mass["boxes"][1][1], 4)
        self.assertFalse(info["porch"])
        (door,) = [p for p in rows if p["mesh"] == "fitted_door"]
        self.assertEqual(door["loc"][:2], [4.5, 0])
        self.assertAlmostEqual(door["loc"][2], info["deck"] + 0.066)
        self.assertAlmostEqual(info["first_rise"][0], 0.139)
        self.assertAlmostEqual(info["first_rise"][1], 0.161)
        self.assertEqual(sum(p["mesh"] == "gable" for p in rows), 4)

    def test_party_wall_and_partial_front(self):
        plan, mass = scene()
        plan["suppress"] = [1]
        # A narrow obstacle overlaps the edge of the central bay, not its center.
        rows, info = assemble(plan, mass, grade, box(4.97, -2, 5.1, -1))
        self.assertNotEqual(info["door_u"], 4.5)
        self.assertFalse(any("/wall/1/opening/" in p["id"] for p in rows))
        with self.assertRaisesRegex(ValueError, "entrance"):
            assemble(plan, mass, grade, box(-2, -2, 12, -1))
        with self.assertRaisesRegex(ValueError, "neighbor overlap"):
            assemble(plan, mass, grade, box(8, 0, 12, 3))

    def test_inset_porch_uses_plan_projection_and_low_returns(self):
        plan, mass = scene()
        plan["footprint"] = mass["outline"] = [[0, 0], [6, 0], [6, 1], [9, 1], [9, 8], [0, 8]]
        mass.update(boxes=[[0, 1, 9, 8], [0, 0, 6, 4]], low_front=10, low_front_span=4)
        mass["roofs"][1]["kind"] = "hip"
        rows, info = assemble(plan, mass, grade, Polygon())
        self.assertTrue(info["porch"])
        self.assertEqual(info["door_y"], 1)
        self.assertEqual(info["landing_y"], 0)
        self.assertEqual(min(r[1] for r in info["roof_boxes"]), 1)
        self.assertEqual(len(info["posts"]), 3)
        for p in rows:
            if "/wall/0/opening/" in p["id"]:
                self.assertTrue(all(abs(x - p["loc"][0]) > 0.81 for x in info["posts"]))
        mass["low_front_span"] = 1
        self.assertFalse(assemble(plan, mass, grade, Polygon())[1]["porch"])

    def test_steep_crossfall_and_incomplete_roof(self):
        plan, mass = scene()
        with self.assertRaisesRegex(ValueError, "entrance"):
            assemble(plan, mass, lambda pts: [10 + 0.2 * x for x, y in pts], Polygon())
        mass["boxes"][1][3] = 10
        with self.assertRaisesRegex(ValueError, "roof coverage"):
            assemble(plan, mass, grade, Polygon())


class FlatRoofTests(unittest.TestCase):
    def test_overlapping_caps_keep_coverage_without_coincident_faces(self):
        rectangles = [[2, 2, 4, 5], [0, 0, 6, 7], [1, 5, 5, 10]]
        flat = {"kind": "flat", "eave": 4, "peak": 4.15}
        pieces = list(roof_sections(rectangles, [flat] * 3))
        self.assertEqual(len({i for i, _, _ in pieces}), len(pieces))
        self.assertAlmostEqual(sum(box(*r).area for _, r, _ in pieces), 54)
        self.assertTrue(
            union_all([box(*r) for _, r, _ in pieces]).equals(union_all([box(*r) for r in rectangles]))
        )


if __name__ == "__main__":
    unittest.main()
