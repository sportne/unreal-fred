"""Run with python -B tools/regional/buildings/r11/test_inspect_fit.py."""

import json
import unittest

from inspect_fit import ROLLOUT, axes, inspect_fit, intersects

# isort: split
# The preceding import locates the project-local R9 dependencies.
import numpy as np
import shapely as sh
from shapely.geometry import shape


class TriangleTests(unittest.TestCase):
    def test_sloping_plane_and_thin_obstruction(self):
        tris = np.array(
            [
                [[0, 3, 0], [3, 0, 0], [0, 3, 1]],  # bounds intersect, face misses
                [[0, 1, 0], [1, 0, 0], [0, 1, 1]],
                [[0.999, -1, 0], [0.999, 2, 0], [0.999, 0, 2]],
            ]
        )
        np.testing.assert_array_equal(intersects(tris, np.zeros(3), np.ones(3)), [False, True, True])


PLACEMENTS = ROLLOUT / "R11/fit/placements.json"
INPUTS = ROLLOUT / "R11/auto/inputs.json"


@unittest.skipUnless(PLACEMENTS.exists() and INPUTS.exists(), "needs local R11 hand fits and sample")
class ControlTests(unittest.TestCase):
    def setUp(self):
        from experiment import AMELIA, CAROLINE, grade

        self.grade = grade
        placements = json.loads(PLACEMENTS.read_bytes())
        data = json.loads(INPUTS.read_bytes())
        self.cases = [
            ([p for p in placements if p["site"] == k], shape(data[k]["neighbors"]))
            for k in (AMELIA, CAROLINE)
        ]

    def test_hand_fits(self):
        for (rows, near), expected in zip(self.cases, [(3439, 19, 1), (4953, 23, 1)]):
            report = inspect_fit(rows, near, self.grade)
            json.dumps(report, allow_nan=False)
            self.assertEqual(report["issues"] + report["warnings"], [])
            self.assertEqual((report["triangles"], report["windows"], report["doors"]), expected)
        self.assertAlmostEqual(report["toe_above_grade_m"][0], 0.154, places=3)

    def test_post_in_caroline_window(self):
        rows, near = self.cases[1]
        post = next(p for p in rows if p["id"].endswith("porch/post/3"))
        post["loc"] = (post["loc"] + axes(post)[0] * 0.48).tolist()
        report = inspect_fit(rows, near, self.grade)
        self.assertIn("blocked opening", report["issues"])
        self.assertIn(post["id"], report["obstructions"]["VGIN:2317425/east/e1/opening/b0_l0"])
        post["loc"] = (post["loc"] - axes(post)[1] * 3).tolist()
        report = inspect_fit(rows, near, self.grade)
        self.assertNotIn("blocked opening", report["issues"])
        self.assertIn(post["id"], report["distant_hits"]["VGIN:2317425/east/e1/opening/b0_l0"])

    def test_removed_roof_and_shifted_window(self):
        rows, near = self.cases[0]
        rows = [p for p in rows if not p["id"].endswith("body/roof/front")]
        window = next(p for p in rows if p["mesh"] == "r9_sash")
        window["loc"] = (window["loc"] - axes(window)[1] * 0.3).tolist()
        report = inspect_fit(rows, near, self.grade)
        self.assertIn("roof or base coverage", report["issues"])
        self.assertIn(window["id"], report["detached"])
        self.assertTrue(report["eave_gap_samples"])

    def test_porch_does_not_count_as_enclosed_roof(self):
        rows, near = self.cases[1]
        renamed = [dict(p, id=p["id"].replace("/body/hip", "/porch/other")) for p in rows]
        self.assertIn("roof or base coverage", inspect_fit(renamed, near, self.grade)["issues"])

    def test_missing_grade_and_neighbor_over_step(self):
        rows, _ = self.cases[0]
        step = next(p for p in rows if p["id"].endswith("steps/1"))
        near = sh.Point(step["loc"][:2]).buffer(0.2)

        def gap(points):
            raise ValueError("terrain gap")

        report = inspect_fit(list(reversed(rows)), near, gap)
        self.assertIn("grade unavailable", report["issues"])
        self.assertIn(step["id"], report["encroachments"])
        self.assertIn("neighbor within 3 m of opening", report["warnings"])

    def test_missing_landing_and_high_terrain(self):
        rows, near = self.cases[0]
        rows = [p for p in rows if not p["id"].endswith("/landing")]
        report = inspect_fit(rows, near, lambda xy: [20.0] * len(xy))
        self.assertIn("entry threshold lacks landing", report["issues"])
        self.assertIn("buried step or landing", report["issues"])
        self.assertIn("low sill", report["issues"])


if __name__ == "__main__":
    unittest.main()
