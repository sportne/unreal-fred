"""Run offline with python -B tools/regional/r19/test_detail.py."""
import sys
import unittest

import detail

sys.path.insert(0, str(detail.ROOT / "Saved/regional-rollout/R9/sites/lib"))
import numpy as np


def rms(xy):
    return np.sqrt(np.mean(np.sum(xy ** 2, axis=-1)))


def response(rgb, points):
    """Estimate the shader's two samples on level earth before BC7 or mip filtering."""
    def sample(uv):
        col, row = np.floor((uv % 1.) * detail.SIZE).astype(int).T
        return rgb[row, col]

    axes = np.array([[.8, .6], [-.6, .8]])
    a = sample(points / 4.096)
    b = sample(points @ axes.T / 7.31 + [.31, .73])
    slopes = detail.SLOPE_RANGE * (.72 * a[:, :2] + .44 * (b[:, :2] @ axes))
    rough = .87 + .085 * (.62 * a[:, 2] + .38 * b[:, 2])
    return slopes, rough


class GroundDetail(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rgb = np.asarray(detail.tile()).astype("f") / 127.5 - 1

    def test_slopes(self):
        y, x = np.indices((10, 10))
        east, south = detail.slopes((x - 2 * y) * detail.PITCH_MM)
        np.testing.assert_array_equal(east[:, 1:-1], -1)
        np.testing.assert_array_equal(south[1:-1], 2)
        np.testing.assert_array_equal(east[:, (0, -1)], 4)
        np.testing.assert_array_equal(south[(0, -1), :], -8)

    def test_wrap(self):
        self.assertEqual(self.rgb.shape, (1024, 1024, 3))
        self.assertEqual(detail.SIZE * detail.PITCH_MM, 4096)
        for tile in (self.rgb, self.rgb.transpose(1, 0, 2)):
            steps = (tile - np.roll(tile, 1, axis=0)) ** 2
            ratio = np.sqrt(steps[0].mean(axis=0) / steps.mean(axis=(0, 1)))
            self.assertTrue((abs(ratio - 1) < .2).all(), ratio)

    def test_mips(self):
        tile = self.rgb
        self.assertLess((abs(tile) == 1).mean(), .01)
        self.assertLess(abs(tile[:, :, :2].mean(axis=(0, 1))).max(), .001)
        previous = 1
        for level in range(7):
            strength = detail.SLOPE_RANGE * rms(tile[:, :, :2])
            self.assertLess(strength, previous)
            if level == 3:  # 32 mm blocks
                self.assertTrue(.06 < strength < .1)
            previous = strength
            n = len(tile) // 2
            tile = tile.reshape(n, 2, n, 2, 3).mean(axis=(1, 3))
        self.assertLess(strength, .02)

    def test_combined_response(self):
        points = np.random.default_rng(19).uniform(-50, 50, (100000, 2))
        slope, rough = response(self.rgb, points)
        self.assertTrue(.12 < rms(slope) < .15)
        self.assertLess(np.quantile(np.linalg.norm(slope, axis=1), .99), .33)
        self.assertAlmostEqual(rough.mean(), .87, delta=.002)
        self.assertTrue(.02 < rough.std() < .03)
        self.assertTrue(.78 <= rough.min() < rough.max() <= .96)
        # The secondary layer should visibly break the primary repeat.
        shifted, _ = response(self.rgb, points + [4.096, 0])
        self.assertGreater(rms(slope - shifted), .08)


if __name__ == "__main__":
    unittest.main()
