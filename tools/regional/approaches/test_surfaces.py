"""Run python -B tools/regional/approaches/test_surfaces.py."""

import unittest
from collections import Counter
from types import SimpleNamespace
from unittest.mock import patch

import fit
import surfaces
from fit import np, sh


class Evidence(unittest.TestCase):
    def setUp(self):
        self.rows = [
            {
                "id": "A/landing",
                "yaw": 0,
                "mesh": "molding",
                "solid": True,
                "scale": [1, 0.5, 0.16],
                "loc": [0, 0, 0],
            }
        ]
        self.site = {"plan": {"footprint": [[-4, 0], [4, 0], [4, 5], [-4, 5]]}}
        self.context = SimpleNamespace(origin=[-12, -12], finish=np.full((24, 24), 4))
        arrays = tuple(np.full((24, 24), i) for i in (22, 1, 3, 0))
        self.label, self.method, self.confidence, self.veto = arrays
        self.enterContext(patch.object(surfaces, "evidence", return_value=arrays))

    def screen(self, run=5):
        return surfaces.classify(self.site, self.rows, {}, None, self.context, {"run_m": run})

    def options(self):
        _, toe, u, v = fit.lowest(self.rows)
        cells = surfaces.Cells(self.context, sh.box(-8, -10, 9, 0))
        return list(surfaces.targets(self.site, toe, u, v, 9, cells))

    def test_color_alone_cannot_settle_a_hold(self):
        self.assertEqual(self.screen()["confidence"], "high")
        self.assertEqual(self.screen(0.8)["decision"], "review")
        self.method[:] = 5
        self.confidence[:] = 1
        row = self.screen()
        self.assertEqual(row["hard_area_fraction"], 1)
        self.assertEqual(row["inferred_fraction"], 1)
        self.assertEqual(row["decision"], "review")
        self.assertFalse(self.options())

    def test_narrow_path_interrupted_in_turf(self):
        self.context.finish[:] = 1
        self.label[:] = 27
        self.context.finish[8:12, 12] = 4
        self.label[8:12, 12] = 25
        row = self.screen()
        self.assertEqual(row["hard_area_fraction"], 0.8)
        self.assertEqual(row["flank_turf_fraction"], 1)
        self.assertEqual(row["decision"], "work_needed")
        self.assertFalse(self.options())

    def test_reject_road_occupancy_and_grid_wrap(self):
        self.assertTrue(self.options())
        self.veto[:] = 3
        self.assertFalse(self.options())
        self.veto[:] = 0
        self.label[:] = 20
        self.assertFalse(self.options())
        with self.assertRaisesRegex(ValueError, "outside surface"):
            surfaces.Cells(self.context, sh.box(-13, -2, -10, 0))

    def test_interrupted_continuation_or_curb(self):
        target, anchor = np.array([2, -2]), np.array([2.7, -2])
        self.label[7, :] = 26
        cells = surfaces.Cells(self.context, sh.box(-8, -10, 9, 0))
        self.context.clear = lambda *args: None
        xyz = np.array([[[0, -7, 0], [6, -7, 0], [0, -9, 0]], [[0, -9, 0], [6, -7, 0], [6, -9, 0]]])
        walks = fit.Sidewalks(xyz, ["concrete", "concrete"])
        for shapes, reason in [([], "interrupted"), ([sh.box(2, -4, 3, -3)], "curb")]:
            with (
                patch.object(surfaces.routing, "streets", return_value=sh.STRtree(shapes)),
                self.assertRaisesRegex(ValueError, reason),
            ):
                surfaces.continuation(
                    self.site,
                    self.rows[0],
                    target,
                    anchor,
                    np.array([1, 0]),
                    np.array([0, -1]),
                    walks,
                    self.context,
                    cells,
                    7,
                )


@unittest.skipUnless((fit.E / "full/routes.json").is_file(), "needs local R11E and R2–R8i inputs")
class Installed(unittest.TestCase):
    def test_original_holds_and_driveway_alternatives(self):
        sites, placements, grouped, routes = fit.pilot_inputs()
        walks, context = fit.Sidewalks.installed(), fit.Context(placements)
        holds, spurs = {}, {}
        for key, site in sites.items():
            args = site, grouped[key], routes[key], walks, context
            baseline, _ = fit.fit(*args)
            if baseline["reason"] == "mostly hard ground in R4a":
                holds[key] = surfaces.classify(*args, baseline)
            row, plan = surfaces.driveway(*args, baseline)
            if plan is None:
                self.assertEqual(row["status"], "hold")
                self.assertNotIn("tri", row)
                continue
            self.assertIsNone(row["sidewalk"])
            self.assertEqual(row["kind"], "spur")
            anchor = np.array(row["driveway_anchor"][:2])
            self.assertAlmostEqual(np.linalg.norm(anchor - row["end"][:2]), 0.7)
            self.assertEqual(len(walks.tree.query(sh.Point(anchor), predicate="intersects")), 0)
            self.assertFalse(len(surfaces.routing.streets().query(plan, predicate="intersects")))
            heights, _ = walks.sample(np.array([row["onward_sidewalk"][:2]]))
            self.assertAlmostEqual(heights[0], row["onward_sidewalk"][2])
            spurs[key] = baseline["reason"]
        counts = Counter((r["decision"], r["confidence"]) for r in holds.values())
        self.assertEqual(
            counts,
            {
                ("keep_paved", "high"): 14,
                ("keep_paved", "medium"): 10,
                ("review", "low"): 18,
                ("work_needed", "medium"): 3,
            },
        )
        self.assertEqual(holds["VGIN:2321581"]["decision"], "keep_paved")
        self.assertEqual(holds["VGIN:2319912"]["decision"], "work_needed")
        self.assertEqual(len(spurs), 8)
        self.assertEqual([k for k, reason in spurs.items() if reason], ["VGIN:2313075"])
        self.assertEqual(spurs["VGIN:2313075"], "no same-side sidewalk")


if __name__ == "__main__":
    unittest.main()
