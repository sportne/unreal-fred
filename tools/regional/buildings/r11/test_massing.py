"""Synthetic R11 checks. Run directly in the inventory.py environment."""

import json
import sys
import unittest
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[4] / "Saved/regional-rollout/R9/sites/lib"))
import numpy as np
import shapely as sh
from massing import infer

RECT = [[0, 0], [12, 0], [12, 8], [0, 8]]
ELL = [[0, 0], [12, 0], [12, 6], [4, 6], [4, 11], [0, 11]]


def grid(ring):
    x, y = np.mgrid[0.25:12:0.5, 0.25:12:0.5]
    inside = sh.contains_xy(sh.Polygon(ring), x, y)
    return x[inside], y[inside]


class Massing(unittest.TestCase):
    def check(self, mass):
        json.dumps(mass, allow_nan=False)
        outline = mass["outline"]
        self.assertNotEqual(outline[0], outline[-1])
        for a, b in zip(outline, outline[1:] + outline[:1]):
            self.assertNotEqual(a[0] == b[0], a[1] == b[1])
        body = sh.Polygon(outline)
        self.assertTrue(body.is_valid and body.exterior.is_ccw)
        boxes = [sh.box(*r) for r in mass["boxes"]]
        self.assertTrue(body.equals(sh.union_all(boxes)))
        areas = [b.area for b in boxes]
        self.assertEqual(areas, sorted(areas, reverse=True))
        self.assertEqual(len(boxes), len(mass["roofs"]))
        self.assertTrue(all(mass["eave"] < r["peak"] <= mass["peak"] for r in mass["roofs"]))

    def test_turned_cross_gables_with_canopy(self):
        x, y = grid(ELL)
        z = 16.25 + np.where(y < 6, 0.6 * np.minimum(y, 6 - y), 0.5 * np.minimum(x, 4 - x))
        rotation = np.array([[0.6, 0.8], [-0.8, 0.6]])
        origin = [317, -83]
        ring = np.roll(ELL @ rotation + origin, 2, axis=0)
        plan = {"footprint": ring.tolist(), "front": 2, "ground": 10}
        xyz = np.column_stack((np.column_stack((x, y)) @ rotation + origin, z))
        noisy = np.vstack((xyz, xyz[::3] + [0, 0, 11], xyz[1::5] - [0, 0, 6]))
        mass = infer(plan, noisy)
        self.check(mass)
        self.assertAlmostEqual(mass["iou"], 1)
        self.assertTrue(sh.Polygon(mass["outline"]).equals(sh.Polygon(ELL)))
        self.assertEqual(mass["levels"], 2)
        self.assertAlmostEqual(mass["eave"], 16.25, delta=0.11)
        self.assertAlmostEqual(mass["peak"], 18.05, delta=0.11)
        self.assertEqual(
            [(r["kind"], r["axis"]) for r in mass["roofs"]], [("gable", "x"), ("gable", "y")]
        )
        self.assertEqual(mass, infer(plan, noisy[::-1]))

    def test_hip_and_low_returns(self):
        x, y = grid(RECT)
        z = 7.25 + 2.4 * np.minimum(np.minimum(x, 12 - x) / 3.8, np.minimum(y, 8 - y) / 4)
        porch = [[1, 0.5, 5], [7, 1, 4.9], [3, 3, 5]]
        mass = infer({"footprint": RECT, "front": 0, "ground": 1}, np.vstack((np.c_[x, y, z], porch)))
        self.check(mass)
        self.assertEqual(mass["roofs"][0]["kind"], "hip")
        self.assertEqual((mass["low_front"], mass["low_front_span"]), (2, 6))
        self.assertEqual(mass["roofs"][0]["support"], len(x))

    def test_unequal_runs(self):
        x, y = grid(RECT)
        z = 7.25 + 1.6 * np.minimum(y / 2, (8 - y) / 6)
        mass = infer({"footprint": RECT, "front": 0, "ground": 1}, np.c_[x, y, z])
        self.check(mass)
        roof = mass["roofs"][0]
        self.assertEqual((roof["kind"], roof["axis"], roof["ridge_fraction"]), ("gable", "x", 0.25))
        self.assertEqual(roof["support"], len(x))

    def test_flat_stepped_and_recessed(self):
        for ring in (
            [[0, 0], [12, 0], [12, 4], [8, 4], [8, 10], [3, 10], [3, 4], [0, 4]],
            [[0, 0], [12, 0], [12, 8], [9, 8], [9, 4], [3, 4], [3, 8], [0, 8]],
            [[0, 0], [8, 0], [8, 1], [12, 1], [12, 7], [9, 7], [9, 10], [1, 10], [1, 6], [0, 6]],
        ):
            x, y = grid(ring)
            mass = infer({"footprint": ring, "front": 0, "ground": 10}, np.c_[x, y, x * 0 + 13.5])
            self.check(mass)
            self.assertEqual(mass["iou"], 1)
            self.assertTrue(all(r["kind"] == "flat" for r in mass["roofs"]))
            self.assertAlmostEqual(mass["peak"], 13.5)

    def test_clipped_sliver(self):
        plan = {"footprint": ELL, "front": 0, "ground": 0}
        x, y = grid(ELL)
        neighbor = sh.box(3.985, 7, 9, 11)
        mass = infer(plan, np.c_[x, y, x * 0 + 4.0], neighbor)
        self.check(mass)
        self.assertEqual(mass["max_wall_shift_m"], 0.02)
        self.assertTrue(sh.Polygon(mass["outline"]).disjoint(neighbor))
        self.assertGreater(mass["iou"], 0.99)

    def test_refusals(self):
        xyz = [[1, 1, 5]] * 12
        for ring in (RECT[::-1], [[0, 0], [9, 0], [4, 5]], [[0, 0], [6, 0], [0, 6], [6, 6]]):
            with self.assertRaises(ValueError):
                infer({"footprint": ring, "front": 0, "ground": 0}, xyz)
        for bad in ([], xyz[:4], [[1, 1, float("nan")]], [[1, 1, 1]] * 20):
            with self.assertRaises(ValueError):
                infer({"footprint": RECT, "front": 0, "ground": 0}, bad)


if __name__ == "__main__":
    unittest.main()
