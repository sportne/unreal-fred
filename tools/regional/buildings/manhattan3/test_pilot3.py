"""Regressions for fitting related house features and checking each side of the approach."""

import sys
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pilot3

# isort: split
# pilot3 initializes the earlier study and kit import paths.
import apron
from sites import np, sh


class Fits(TestCase):
    def test_donors_cannot_invent_a_door(self):
        obs = {"id": "study", "porch": True, "front_visible": "partial", "stories": 2}
        cues = {"porch": True, "span": "full", "railing": False}
        selected, log = pilot3.borrow(6.05, obs, cues)
        self.assertIn("porch_roof", selected)
        self.assertFalse(selected["railing"])
        self.assertNotIn("entry_side", selected)
        self.assertNotIn("bays", selected)
        self.assertNotIn("posts", selected)
        self.assertTrue(log["example"])
        self.assertEqual(pilot3.borrow(6.05, obs, cues), (selected, log))
        for missing in ({"porch": None}, {"porch": False}, {"front_visible": "no"}):
            self.assertEqual(pilot3.borrow(6.05, {**obs, **missing}, cues), (cues, {}))
        for skip in ({"entry_count": 2}, {"passage": "right"}, {"span": None}):
            self.assertEqual(pilot3.borrow(6.05, obs, {**cues, **skip})[1], {})

    def test_new_examples_are_disjoint(self):
        ids = [d["id"] for d in pilot3.library()]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(len(ids), 14)
        self.assertEqual(
            sum(
                ex["width_m"] < 7 and pilot3.single(ex["cues"])
                for ex in pilot3.library()
            ),
            6,
        )
        for ex in pilot3.library():
            self.assertTrue(ex["source"] and ex["evidence_date"])
            self.assertIn(
                ex["cues"]["entry_side"], ("left", "right", "center", "unknown")
            )


class Street(TestCase):
    def test_short_runs_reject_interior_asphalt_and_keep_full_grade(self):
        for count in (2, 3):
            h = np.zeros((count, 3))
            h[-1, 0] = 0.08
            m = np.full(h.shape, "Terrain", dtype="U16")
            m[-1, 0] = "Asphalt edge"
            rise, lip = apron.run_grade(h, m, 0.2 * (count - 1))
            self.assertAlmostEqual(rise, 0.4)
            self.assertIsNone(lip)
            m[-2, 1] = "Road"
            with self.assertRaisesRegex(ValueError, "Road inside"):
                apron.run_grade(h, m, 0.2 * (count - 1))

    def test_road_does_not_hide_a_steep_dirt_shoulder(self):
        h = np.zeros((5, 3))
        h[-1] = (0, 0.08, 0.10)
        m = np.full(h.shape, "Terrain", dtype="U16")
        m[-1, 1] = "Road"
        slope, step = apron.run_grade(h, m, 1.0)
        self.assertAlmostEqual(step, 0.08)
        self.assertAlmostEqual(slope, 0.40)
        m[-1, 2] = "Asphalt edge"
        self.assertEqual(apron.run_grade(h, m, 1.0), (0, 0.10))
        h[-1, 2] = 0.15
        with self.assertRaises(ValueError):
            apron.run_grade(h, m, 1.0)
        m[-2, 2] = "Road"
        with self.assertRaises(ValueError):
            apron.run_grade(h, m, 1.0)

    @staticmethod
    def ground(xy):
        if xy[0][0] > 1.0:
            raise ValueError("terrain gap")
        return [0.0]

    @staticmethod
    def pavement(name, start):
        xyz = np.array(
            [[[start, -5.0, 0.02], [start + 10.0, 0.0, 0.02], [start, 5.0, 0.02]]]
        )
        return name, xyz, sh.STRtree(sh.polygons(xyz[:, :, :2]))

    def join(self, name, where, length):
        tiles = {"a": {"area": "test", "far": False, "xy": [-5.0, -5.0, 10.0, 10.0]}}
        with (
            patch.object(apron, "surfaces", return_value=[self.pavement(name, where)]),
            patch.object(apron, "load", return_value=tiles),
        ):
            return apron.paved_end(
                {"context": {"tile": "test"}},
                np.zeros(2),
                np.array([length, 0.0]),
                np.zeros(2),
                np.eye(2),
                self.ground,
            )

    def test_sidewalk_connects_but_a_real_hole_holds(self):
        dest, sample = self.join("SiteBrick", 1.0, 4.0)
        self.assertAlmostEqual(dest[0], 1.35)
        self.assertEqual(sample(dest), (0.02, "SiteBrick"))
        _, disconnected = self.join("SiteBrick", 2.0, 4.0)
        with self.assertRaises(ValueError):
            disconnected(np.array([1.4, 0.0]))

    def test_edge_tolerance_is_local_to_each_sample(self):
        _, edge = self.join("Asphalt", 1.000003, 1.0)
        self.assertEqual(edge(np.array([1.0, 0.0])), (0.0, "Asphalt edge"))
        self.assertEqual(edge(np.array([0.92, 0.0])), (0.0, "Terrain"))
        self.assertEqual(edge(np.array([1.01, 0.0])), (0.02, "Asphalt"))
