"""Run offline with python -B tools/regional/r19/test_normals.py."""

import unittest

from normals import np, smooth


A = [0, 0, 0]
B = [0, 100, 0]
C = [300, 0, 0]
D = [-100, 0, 50]
PAIR = np.array([[A, B, C], [B, A, D]], dtype=float)


def unit(v):
    return v / np.linalg.norm(v)


class TerrainNormals(unittest.TestCase):
    def test_angle_weighting_and_corner_order(self):
        triangles = PAIR.copy()
        normals = smooth(triangles)
        np.testing.assert_array_equal(triangles, PAIR)
        self.assertEqual(normals.shape, PAIR.shape)
        self.assertEqual(normals.dtype, np.float32)
        up = np.array([0., 0., 1.])
        west = unit(np.array([1., 0., 2.]))
        at_a = unit(up + west)
        at_b = unit(up * np.arctan(3) + west * np.arctan(np.hypot(1, 0.5)))
        np.testing.assert_allclose(normals[0, 0], at_a)
        np.testing.assert_allclose(normals[0, 1], at_b)
        np.testing.assert_array_equal(normals[0, :2], normals[1, 1::-1])
        self.assertFalse(normals[:, 2].any())

    def test_subdivision_and_batch_order(self):
        mid = (np.array(B) + C) / 2
        split = np.array([[A, B, mid], [A, mid, C], [B, A, D]])
        expected = smooth(PAIR)
        normals = smooth(split)
        np.testing.assert_allclose(normals[2], expected[1])
        np.testing.assert_array_equal(normals[0, 0], normals[1, 0])
        np.testing.assert_array_equal(smooth(split[::-1]), normals[::-1])

    def test_cross_batch_roundoff_and_distinct_layers(self):
        triangles = PAIR + [180000., -245000., 1234.]
        triangles[0] -= 0.02
        triangles[1] += 0.02
        np.testing.assert_allclose(smooth(triangles), smooth(PAIR))
        # Two surfaces on the same XY grid should each keep their own slope.
        upper = PAIR + [0, 0, 0.15]
        upper[1, 2, 2] += 20
        both = smooth(np.concatenate((PAIR, upper)))
        np.testing.assert_array_equal(both[:2], smooth(PAIR))
        np.testing.assert_array_equal(both[2:], smooth(upper))

    def test_non_manifold_and_point_contacts(self):
        self.assertFalse(smooth(np.concatenate((PAIR, PAIR[:1]))).any())
        self.assertFalse(smooth(np.repeat(PAIR[:1], 2, axis=0)).any())
        separate = [A, [0, -100, 0], [-100, 0, 25]]
        self.assertFalse(smooth([PAIR[0], separate]).any())

    def test_submillimetre_edge_in_clipped_triangle(self):
        # Keep the two distinct points on an extremely narrow wedge of land.
        tip = [-0.02, 100.01, 0.]
        triangles = [[A, B, C], [B, A, tip], [tip, A, D]]
        normals = smooth(triangles)
        np.testing.assert_array_equal(normals[0, 0], normals[1, 1])
        np.testing.assert_array_equal(normals[1, 1], normals[2, 1])
        self.assertGreater(normals[0, 0, 2], 0)
        self.assertFalse(np.array_equal(normals[1, 0], normals[1, 2]))

    def test_steep_crease_vertical_reverse_and_collapsed_faces(self):
        # Two individually eligible faces meeting at a 62 degree crease.
        fold = np.array([[A, B, [100, 0, 60]], [B, A, [-100, 0, 60]]])
        self.assertFalse(smooth(fold).any())
        steep = np.array([[A, B, [100, 0, 400]], [A, [100, 0, 400], [100, -100, 400]]])
        self.assertFalse(smooth(steep).any())
        self.assertFalse(smooth(PAIR[:, ::-1]).any())
        self.assertFalse(smooth([[A, A, B], [B, A, [0, 0, 100]]]).any())

    def test_closed_ring_preserves_crease_at_center(self):
        ring = [B, [100, 0, 60], [100, -100, 85], [0, -100, 60],
                [-100, -100, 85], [-100, 0, 60]]
        normals = smooth([[A, ring[i - 1], ring[i]] for i in range(len(ring))])
        self.assertFalse(normals[:, 0].any())
        self.assertTrue((normals[1:, 2, 2] > 0).all())

    def test_empty_and_invalid_input(self):
        self.assertEqual(smooth(np.empty((0, 3, 3))).shape, (0, 3, 3))
        with self.assertRaises(ValueError):
            smooth(PAIR[0])
        with self.assertRaises(ValueError):
            smooth(np.full((1, 3, 3), np.nan))


if __name__ == "__main__":
    unittest.main()
