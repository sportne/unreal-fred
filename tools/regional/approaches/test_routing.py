"""Run python -B tools/regional/approaches/test_routing.py from the project root."""

import json
import unittest
from collections import defaultdict
from unittest.mock import patch

import fit
import routing
from fit import np, sh


def rectangle(x0, y0, x1, y1, slope=0):
    a, b = [x0, y0, y0 * slope], [x1, y0, y0 * slope]
    c, d = [x1, y1, y1 * slope], [x0, y1, y1 * slope]
    return np.array([[a, b, c], [a, c, d]], dtype=float)


class Geometry(unittest.TestCase):
    def setUp(self):
        self.rows = [
            {
                "id": "test/landing",
                "mesh": "molding",
                "solid": True,
                "yaw": 0,
                "loc": [-0.55, 0, -0.15],
                "scale": [1.10, 1.0, 0.30],
            }
        ]
        self.route = {
            "road": "street",
            "toe": [0, 0],
            "destination": [0, -6],
            "mode": "road",
            "obstacles": [],
            "blocking_surfaces": [],
            "pitch_m": 0.20,
            "missing": [],
        }
        self.site = {
            "plan": {"footprint": sh.get_coordinates(sh.box(-3, 0, 3, 5))},
            "neighbors": sh.geometry.mapping(sh.Polygon()),
        }
        self.context = fit.Context.__new__(fit.Context)
        self.context.ids = []
        self.context.solids = sh.STRtree([])
        self.context.trunks = sh.STRtree([sh.Point(10, 10)])
        self.context.radii = np.array([0.15])
        self.context.hard = lambda *args: 1.0
        self.road = sh.box(-10, -9, 10, -6)
        self.enterContext(patch.object(routing, "streets", lambda: sh.STRtree([self.road])))
        self.slope = 0.0
        self.enterContext(patch.object(fit, "terrain", self.ground))
        self.enterContext(patch.object(fit, "grade", self.heights))
        self.walks = fit.Sidewalks(rectangle(-5, -5.6, 5, -4), ["brick"] * 2)

    def ground(self):
        tri = rectangle(-10, -9, 10, 2, self.slope)
        return tri, sh.STRtree(sh.polygons(tri[:, :, :2]))

    def heights(self, xy):
        return np.asarray(xy).reshape(-1, 2)[:, 1] * self.slope

    def solve(self, **options):
        return routing.solve(self.site, self.rows, self.route, self.walks, self.context, **options)

    def test_surface_choice_without_hard_exclusion(self):
        row, plan = self.solve(width_m=0.96, material="concrete")
        self.assertTrue(plan.is_valid)
        self.assertEqual((row["material"], row["sidewalk_material"]), ("concrete", "brick"))
        self.assertEqual((row["width_m"], row["hard_fraction"]), (0.96, 1.0))
        self.assertEqual((row["kind"], row["steps"]), ("straight", 0))
        self.assertEqual(self.solve()[0]["material"], "brick")

    def test_hold_across_road_and_missing_ground(self):
        self.road = sh.box(-10, -3.0, 10, -2.9)
        self.assertIsNone(self.solve()[1])
        self.road = sh.box(-10, -9, 10, -6)
        self.route["missing"] = [10]
        self.assertIsNone(self.solve()[1])
        self.route["missing"] = []
        self.walks = fit.Sidewalks(rectangle(-5, -12, 5, -10), ["brick"] * 2)
        self.assertIsNone(self.solve()[1])

    def test_no_join_on_narrow_sliver(self):
        self.walks = fit.Sidewalks(rectangle(-0.7, -4.25, 0.7, -4), ["brick"] * 2)
        self.assertIsNone(self.solve()[1])

    def test_sidewalk_end_and_blocked_returns(self):
        self.walks = fit.Sidewalks(rectangle(3.2, -5.5, 6, -3.8), ["concrete"] * 2)
        self.assertIsNone(self.solve(allow_offset=False)[1])
        row, shape = self.solve()
        self.assertEqual(row["kind"], "turn")
        self.assertIn(row["via"], row["centerline"])
        self.assertAlmostEqual(row["end"][0], 3.2)
        self.assertLess(shape.intersection(sh.box(3.2, -5.5, 6, -3.8)).area, 1e-6)
        self.context.trunks = sh.STRtree([sh.Point(2.4, -4.6)])
        self.assertIsNone(self.solve()[1])
        self.context.trunks = sh.STRtree([sh.Point(10, 10)])
        self.site["neighbors"] = sh.geometry.mapping(sh.box(2.2, -5, 2.7, -4.4))
        self.assertIsNone(self.solve()[1])

    def test_oblique_spur_stops_in_yard(self):
        args = self.site, self.rows, self.route, self.walks, self.context
        row, shape = routing.spur(*args, [1.1, -2.0])
        self.assertIsNone(row["sidewalk"])
        np.testing.assert_allclose(row["end"], [1.1, -2.0, 0.004])
        self.assertGreater(shape.area, 2.0)
        self.assertIsNone(routing.spur(*args, [1.1, -4.2])[1])
        self.assertIsNone(routing.spur(*args, [0.0, 1.2])[1])

    def test_step_only_on_a_matched_drop(self):
        self.slope = 0.14
        self.walks = fit.Sidewalks(rectangle(-5, -5.6, 5, -4, self.slope), ["concrete"] * 2)
        row, _ = self.solve()
        self.assertEqual(row["steps"], 1)
        np.testing.assert_allclose(row["riser_m"], [0.1344, 0.1344])
        self.assertEqual(self.solve(allow_steps=False)[0]["steps"], 0)
        self.slope = 0.20
        self.walks = fit.Sidewalks(rectangle(-5, -5.6, 5, -4, self.slope), ["concrete"] * 2)
        self.assertEqual(self.solve()[0]["steps"], 0)


@unittest.skipUnless((fit.E / "full/routes.json").is_file(), "needs local R11E and R2–R8i inputs")
class Installed(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sites = fit.read(fit.E / "selected/inputs.json")
        placements = fit.read(fit.E / "selected/placements.json")
        cls.rows = defaultdict(list)
        for p in placements:
            cls.rows[p["site"]].append(p)
        cls.routes = fit.read(fit.E / "full/routes.json")
        cls.walks, cls.context = fit.Sidewalks.installed(), fit.Context(placements)

    def solve(self, key, **options):
        return routing.solve(
            self.sites[key],
            self.rows[key],
            self.routes[key],
            self.walks,
            self.context,
            **options,
        )

    def test_pitt_prince_edward_kenmore_pierson(self):
        self.assertIsNone(self.solve("VGIN:2324555", allow_offset=False)[1])
        for key, kind, steps in (
            ("VGIN:2324555", "turn", 0),
            ("VGIN:2313075", "diagonal", 0),
            ("VGIN:2312442", "straight", 1),
            ("VGIN:2312394", "straight", 1),
        ):
            with self.subTest(site=key):
                row, plan = self.solve(key)
                self.assertEqual((row["kind"], row["steps"]), (kind, steps))
                self.assertTrue(plan.is_valid)
                self.assertEqual(len(routing.streets().query(plan, predicate="intersects")), 0)
                self.assertGreater(row["cover_mm"][0], 1.0)
                self.assertLess(row["cover_mm"][1], 190 if steps else 85)
                self.assertEqual(row["centerline"][0], row["toe"])
                self.assertEqual(row["centerline"][-1], row["end"])
                json.dumps(row, allow_nan=False)
                if steps:
                    delta = np.diff(np.asarray(row["centerline"]), axis=0)
                    (jump,) = delta[np.linalg.norm(delta[:, :2], axis=1) < 1e-8]
                    self.assertTrue(0.11 < -jump[2] < 0.17)
                    self.assertAlmostEqual(row["run_m"] - row["step_station_m"], 0.80)
                    self.assertEqual(self.solve(key, allow_steps=False)[0]["steps"], 0)
                tri = np.array([face[1:] for face in row["tri"]]).reshape(-1, 3, 5)
                a, b = tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]
                norm = np.cross(a[:, :3], b[:, :3])
                self.assertGreater(np.linalg.norm(norm, axis=1).min(), 1e-8)
                self.assertGreaterEqual(norm[:, 2].min(), -1e-9)
                self.assertAlmostEqual(norm[:, 2].sum() / 2, plan.area, places=6)
                self.assertGreater(abs(a[:, 3] * b[:, 4] - b[:, 3] * a[:, 4]).min(), 1e-8)


if __name__ == "__main__":
    unittest.main()
