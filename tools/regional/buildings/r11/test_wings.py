"""Synthetic lower additions, using the local kit transfer but no site data."""

import json
import unittest
from copy import deepcopy

from experiment import np, sh

# isort: split
from assembly import assemble
from inspect_fit import inspect_fit
from massing import infer
from wings import _additions, try_wings


def grade(points):
    return [10.0] * len(points)


def house():
    ring = [[0, 0], [12, 0], [12, 6], [4, 6], [4, 11], [0, 11]]
    x, y = np.mgrid[0.25:12:0.5, 0.25:11:0.5]
    inside = sh.contains_xy(sh.Polygon(ring), x, y)
    x, y = x[inside], y[inside]
    z = np.where(y < 6, 16.25 + 0.6 * np.minimum(y, 6 - y), 13.25 + 0.5 * np.minimum(x, 4 - x))
    return {"id": "test", "footprint": ring, "ground": 10, "front": 0}, np.c_[x, y, z]


class WingTests(unittest.TestCase):
    def test_turned_addition_keeps_entry_and_closes_upper_wall(self):
        plan, pts = house()
        rotation = np.array([[0.6, 0.8], [-0.8, 0.6]])
        plan["footprint"] = (plan["footprint"] @ rotation + [70, -35]).tolist()
        pts[:, :2] = pts[:, :2] @ rotation + [70, -35]
        empty = sh.Polygon()
        mass = infer(plan, pts, empty)
        saved = deepcopy(mass)
        original, entry = assemble(plan, mass, grade, empty)
        rows, info = try_wings(plan, pts, mass, grade, empty)
        json.dumps([rows, info], allow_nan=False)
        self.assertEqual(mass, saved)
        self.assertEqual(info["roof_boxes"][1], [0, 6, 4, 11])
        self.assertEqual(info["wing"]["levels"], 1)
        self.assertEqual(info["wing"]["hits"], info["wing"]["samples"])
        self.assertLess(info["wing"]["lower_median_m"], 0.05)
        self.assertEqual(info["threshold"], entry["threshold"])
        self.assertEqual(info["toe_grade"], entry["toe_grade"])
        self.assertTrue(all(p in rows for p in original if p["mesh"] == "fitted_door"))
        (seam,) = (p for p in rows if p["id"].endswith("/junction/panel/0/0"))
        self.assertEqual(seam["scale"][0], 4)
        self.assertAlmostEqual(seam["loc"][2] + seam["scale"][2], mass["eave"])
        checks = inspect_fit(rows, empty, grade)
        self.assertEqual(checks["issues"] + checks["warnings"], [])
        self.assertEqual(checks["windows"], info["windows"])

    def test_sparse_cluster_and_same_height_do_not_change_the_roof(self):
        plan, pts = house()
        main = pts[pts[:, 1] < 6]
        upper = pts.copy()
        upper[upper[:, 1] > 6, 2] += 3
        for xyz in (main, np.vstack((main, [[2, 8, 14]] * 24)), upper):
            mass = infer(plan, xyz)
            self.assertIsNone(try_wings(plan, xyz, mass, grade, sh.Polygon()))

    def test_entry_and_neighbor_holds_remain(self):
        plan, pts = house()
        mass = infer(plan, pts)
        for obstacle in (sh.box(-1, -3, 13, -0.1), sh.box(3, 8, 5, 9)):
            self.assertIsNone(try_wings(plan, pts, mass, grade, obstacle))

        def steep(points):
            return [10 + 0.25 * x for x, y in points]

        self.assertIsNone(try_wings(plan, pts, mass, steep, sh.Polygon()))

    def test_exclude_frontage_and_wraparound_shapes(self):
        main = [0, 3, 12, 10]
        self.assertEqual(list(_additions([main, [0, 0, 6, 5]])), [])
        self.assertEqual(list(_additions([main, [-3, 6, 2, 13]])), [])


if __name__ == "__main__":
    unittest.main()
