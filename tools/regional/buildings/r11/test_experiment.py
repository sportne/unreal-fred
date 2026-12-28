"""Score actual placed roof geometry, including the canopy over an inset porch."""

import unittest

from experiment import np, roof_error
from inspect_fit import ROOFS
from stability import split_returns


class SpatialRefitTests(unittest.TestCase):
    def test_entire_strip_omitted_including_stacked_points(self):
        points = np.array([[0, y, z] for y in range(20) for z in (1, 9)])
        folds = split_returns(points, "VGIN:1", spatial=True)
        self.assertEqual(set(folds), set(range(5)))
        self.assertTrue(np.array_equal(folds[1::2], folds[::2]))
        self.assertTrue((np.diff(folds) >= 0).all())


class RoofScoreTests(unittest.TestCase):
    def test_porch_counts_for_height_but_cannot_close_a_room(self):
        record = {
            "plan": {
                "ground": 0,
                "model": "flat",
                "context": {"seed_top": 7},
                "footprint": [[0, 0], [4, 0], [4, 4], [0, 4]],
            },
            "xyz": [[1, 1, 3.2], [1, 3, 7], [1, 1, 0], [0.1, 1, 7]],
        }
        row = {
            "id": "example/porch/roof",
            "mesh": "r9_porch_roof",
            "loc": [0, 0, 3],
            "yaw": 0,
            "scale": [2, 2, 1],
        }
        lower = dict(row, loc=[0, 0, 2])
        score = roof_error(record, {"auto": [row, lower]})
        self.assertEqual(score["total"], 2)
        self.assertEqual(score["samples"], 1)
        self.assertEqual(score["flat"], 3.8)
        self.assertLess(score["auto"], 0.2)
        self.assertNotIn(row["mesh"], ROOFS)
