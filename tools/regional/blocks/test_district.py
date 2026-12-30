"""Small offline regressions for road and non-road district edges."""

import unittest
from unittest.mock import patch

if __package__:
    from . import district
else:
    import district


class Boundaries(unittest.TestCase):
    def perimeter(self, *entries):
        links = {
            "1": {"xy": [[0, 0], [4, 0], [4, 3]]},
            "2": {"xy": [[0, 3], [4, 3]]},
            "3": {"xy": [[0, 3], [0, 0]]},
            "4": {"xy": [[8, 2], [8, 3]]},
        }
        with patch.object(district, "read", return_value={"links": links}):
            return dict(district.loops({"X": entries}))["X"]

    def test_road_chain_unchanged(self):
        self.assertEqual(
            self.perimeter(1, -2, 3), [[0, 0], [4, 0], [4, 3], [0, 3], [0, 0]]
        )
        with self.assertRaisesRegex(ValueError, "open perimeter"):
            self.perimeter(1, -2)

    def test_direct_and_bent_joins(self):
        self.assertEqual(self.perimeter(1, -2, {"close_xy": []}), self.perimeter(1, -2, 3))
        ring = self.perimeter(1, {"close_xy": [[1, 2], [0, 2]]})
        self.assertTrue(district.inside(ring, (0.5, 1.5)))
        self.assertFalse(district.inside(ring, (0.5, 2.5)))
        self.assertEqual(self.perimeter(-1, {"close_xy": []}), [[4, 3], [4, 0], [0, 0], [4, 3]])

    def test_real_break_not_repaired(self):
        with self.assertRaisesRegex(ValueError, "break"):
            self.perimeter(1, 4, {"close_xy": []})

    def test_invalid_connector_rejected(self):
        for args in (
            ({"close_xy": []},),
            (1, {"close_xy": []}, -2),
            (1, {"close_xy": [], "extra": True}),
            (1, {"close_xy": None}),
            (1, {"close_xy": [[1, float("inf")]]}),
            (1, {"close_xy": [[float("nan"), 2]]}),
            (1, {"close_xy": [[False, 2]]}),
            (1, {"close_xy": [1, 2]}),
            (1, {"close_xy": [[1, -1]]}),
            (1, {"close_xy": [[4, 3]]}),
            (4, {"close_xy": []}),
        ):
            with self.subTest(args=args), self.assertRaises(ValueError):
                self.perimeter(*args)


if __name__ == "__main__":
    unittest.main()
