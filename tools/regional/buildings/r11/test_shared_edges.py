"""Synthetic offline checks for the optional R11 shared-edge retry."""

import json
import sys
import unittest
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[4] / "Saved/regional-rollout/R9/sites/lib"))
import numpy as np
import shapely as sh
from assembly import assemble
from massing import infer
from shared_edges import infer_shared


def site(offset=0):
    ring = [[0, 0], [12, 0], [12, 6], [4, 6], [4, 11], [offset, 11]]
    plan = {"footprint": ring, "front": 0, "ground": 0}
    neighbor = sh.Polygon([(-2, 0), (0, 0), (offset, 11), (-2, 11)])
    xyz = [[x, 1, 4] for x in np.arange(0.15, 12, 0.05)]
    return plan, xyz, neighbor


class SharedEdges(unittest.TestCase):
    def test_already_clear_keeps_first_pass(self):
        plan, xyz, neighbor = site()
        for obs in (None, neighbor, sh.box(-2, 1, 0.015, 7)):
            self.assertEqual(infer_shared(plan, xyz, obs), infer(plan, xyz, obs))

    def test_rotated_plan_refits_both_boxes_and_excludes_trimmed_points(self):
        plan, xyz, neighbor = site(0.22)
        origin = [37, -51]
        axes = np.array([[0.6, 0.8], [-0.8, 0.6]])
        plan["footprint"] = np.roll(plan["footprint"] @ axes + origin, 2, axis=0).tolist()
        plan["front"] = 2
        xyz = np.asarray(xyz)
        xyz[:, :2] = xyz[:, :2] @ axes + origin
        baseline = infer(plan, xyz, neighbor)
        mass = infer_shared(plan, xyz, neighbor)
        json.dumps(mass, allow_nan=False)
        self.assertEqual(mass["shared_edge"]["status"], "adjusted")
        self.assertEqual(mass["shared_edge"]["initial_overlap_m2"], 0.16)
        body = sh.Polygon(mass["outline"])
        self.assertTrue(body.disjoint(neighbor))
        self.assertTrue(sh.Polygon(baseline["outline"]).covers(body))
        self.assertTrue(body.equals(sh.union_all([sh.box(*r) for r in mass["boxes"]])))
        self.assertEqual(len(mass["boxes"]), 2)
        self.assertEqual({r[0] for r in mass["boxes"]}, {body.bounds[0]})
        self.assertAlmostEqual(mass["max_wall_shift_m"], body.bounds[0] - 0.11)
        self.assertGreaterEqual(mass["iou"], 0.95)
        self.assertEqual(mass["roofs"][0]["samples"], len(xyz) - 2)
        self.assertEqual(mass, infer_shared(plan, xyz[::-1], sh.reverse(neighbor)))

    def check_hold(self, plan, xyz, obs):
        mass = infer_shared(plan, xyz, obs)
        report = mass.pop("shared_edge")
        self.assertEqual(report["status"], "held")
        self.assertEqual(mass, infer(plan, xyz, obs))
        with self.assertRaisesRegex(ValueError, "neighbor overlap"):
            assemble(plan, mass, None, obs)
        return report["reason"]

    def test_total_budget_includes_first_pass(self):
        self.assertIn("12 cm", self.check_hold(*site(0.26)))

    def test_unsupported_contacts_and_frontage_stay_held(self):
        plan, xyz, _ = site()
        for obs in (
            sh.box(-2, 1, 0.039, 1.75),  # short fragment
            sh.box(-2, 1, 0.08, 8),  # parallel but far from source
            sh.Polygon([(-2, 1), (0.04, 1), (-0.3, 5), (-2, 5)]),  # crossing
            sh.box(1, -2, 7, 0.039),  # street edge
        ):
            with self.subTest(obs=obs):
                self.check_hold(plan, xyz, obs)

    def test_grid_shift_cannot_hide_separate_conflict(self):
        plan, xyz, neighbor = site(0.22)
        extra = sh.box(0.18, 1, 0.2, 1.75)
        self.check_hold(plan, xyz, neighbor.union(extra))


if __name__ == "__main__":
    unittest.main()
