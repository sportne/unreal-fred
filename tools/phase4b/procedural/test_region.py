"""Synthetic tests. No geographic caches or editor required beyond NumPy and Shapely."""
from pathlib import Path
import tempfile
import unittest
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import region
from region import np, sh


class TestRegion(unittest.TestCase):
    def setUp(self):
        self.v = np.array([[-4., -6.], [4., -6.], [4., 6.], [-4., 6.]])
        self.xy = np.mgrid[-3.5:3.6:.3, -5.5:5.6:.3].reshape(2, -1).T

    def model(self, z):
        return region._model(self.v, np.column_stack((self.xy, z)))

    def test_roof_surfaces(self):
        x, y = self.xy.T
        for expected, z in [("flat", 12 + 0*x), ("shed", 12 + x*.05),
                            ("gable", 12 - abs(x)*.4), ("gable", 12 - abs(y)*.4)]:
            with self.subTest(model=expected):
                out = self.model(z)
                self.assertEqual(out["model"], expected)
                tri = np.asarray(out["roof"])
                normals = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
                self.assertTrue(np.all(normals[:, 2] > 0))
                self.assertAlmostEqual(normals[:, 2].sum()/2, 96)
                for i, edge in enumerate(out["eaves"]):
                    np.testing.assert_allclose(edge[0][:2], self.v[i])
                    self.assertEqual(edge[-1], out["eaves"][(i+1)%4][0])
                    for p in edge:
                        self.assertTrue(np.any(np.all(tri == p, axis=2)))

    def test_skip(self):
        with self.assertRaisesRegex(ValueError, "insufficient"):
            region._model(self.v, np.ones((20, 3)))
        with self.assertRaisesRegex(ValueError, "profile"):
            self.model(np.where(self.xy[:, 0] > 0, 15, 10))
        obj = dict(id="VGIN:1", source="vgin_city")
        for protected in [set(), {"VGIN:1"}]:
            self.assertTrue(region._reason("building", obj, sh.Polygon(self.v), [0, 10], protected, True))

    def test_index(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "work").mkdir()
            rows = [[-1, 0, 11, 1, 2], [1, -1, 13, 6, 3], [1, -1, 6, 2, 2]]
            for suffix in ("9_0", "0_9"):
                np.save(base / f"work/ept_d{suffix}_play.npy", np.array(rows, dtype="f4"))
            grid = region._index(base)
            self.assertEqual(set(grid), {(-1, 0), (0, -1)})
            self.assertEqual(sum(len(idx) for cell in grid.values() for _, idx in cell), 2)
            del grid


if __name__ == "__main__":
    unittest.main()
