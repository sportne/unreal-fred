"""Offline checks for the R20G camera schedule."""
import math
import unittest

import night_views
from renderer_route import FPS, PHOTO, ROUTES


class RendererRouteTest(unittest.TestCase):
    def test_continuous_motion(self):
        speeds = {"Caroline": 4.5, "William": 1.5, "Lafayette": 90}
        self.assertEqual(FPS, 60)
        self.assertEqual(ROUTES.keys(), speeds.keys())
        for name, route in ROUTES.items():
            with self.subTest(route=name):
                self.assertEqual(len(route), 151)
                poses = [list(map(float, pose.split())) for pose in route]
                for p in poses:
                    self.assertEqual(len(p), 6)
                    self.assertTrue(all(map(math.isfinite, p)))
                    self.assertEqual(p[3:], poses[0][3:])
                    self.assertEqual(p[5], 0)
                for i, (a, b) in enumerate(zip(poses, poses[1:]), 1):
                    speed = math.dist(a[:2], b[:2]) * FPS / 100
                    self.assertAlmostEqual(speed, speeds[name], delta=.001)
                    # Check every axis against uniform interpolation to catch
                    # reversals, sideways jumps or changes of height.
                    for start, end, value in zip(poses[0][:3], poses[-1][:3], b[:3]):
                        self.assertAlmostEqual(value, start + (end-start)*i/150, delta=.0011)

    def test_matched_views(self):
        self.assertEqual(ROUTES["Caroline"][::2], night_views.path()[:76])
        self.assertEqual(ROUTES["William"][75], "-6153.660 5447.060 759.410 -5 157.703 0")
        self.assertEqual(ROUTES["Lafayette"][75], "-7860 143520 9336 -19.38 -126.79 0")
        self.assertEqual(PHOTO["Lafayette"], ROUTES["Lafayette"][75])
        self.assertEqual(set(PHOTO), {f"MS0{i}" for i in range(1, 7)}
                         | {"Shop", "Lamp", "Lee703", "Skyline", "Lafayette"})
        for pose in PHOTO.values():
            self.assertEqual(len(pose.split()), 6)
            self.assertTrue(all(math.isfinite(float(n)) for n in pose.split()))
            self.assertEqual(pose.split()[-1], "0")


if __name__ == "__main__":
    unittest.main()
