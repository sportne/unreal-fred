"""Offline geometry checks. No stage or game launch required."""

from math import hypot, isfinite
from pathlib import Path
import unittest
from unittest.mock import patch

if __package__:
    from . import lowplants as p
else:
    import lowplants as p


def normal(xyz):
    a, b, c = xyz
    return p.cross(p.add(c, a, -1), p.add(b, a, -1))  # Unreal winding


class PlantTests(unittest.TestCase):
    def test_envelopes_and_grade(self):
        for mesh, (x, y, z) in p.SIZES_CM.items():
            for seed in (16, 2, 7, 10, 14):
                groups = p.geometry(mesh, seed)
                axes = zip(*(v for faces in groups.values() for xyz, _, _ in faces for v in xyz))
                self.assertEqual([(min(a), max(a)) for a in axes],
                                 [(-x/2, x/2), (-y/2, y/2), (0, z)])
                self.assertEqual(min(v[2] for xyz, _, _ in groups[p.PALETTE] for v in xyz), 0)
                if mesh != p.CLUMP:
                    self.assertGreater(min(v[2] for xyz, _, _ in groups[p.LEAF] for v in xyz), 0)

    def test_triangle_quality(self):
        for mesh in p.SIZES_CM:
            groups = p.geometry(mesh)
            self.assertLess(sum(map(len, groups.values())), 1300)
            for path, faces in groups.items():
                for xyz, uv, colors in faces:
                    self.assertTrue(all(isfinite(x) for pt in xyz for x in pt))
                    self.assertGreater(hypot(*normal(xyz)), .1)
                    a, b, c = uv
                    self.assertGreater(abs((b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1])), .01)
                    self.assertTrue(all(0 <= x <= 1 for pt in uv+colors for x in pt))
                    if path == p.LEAF:
                        # A triangle cannot span multiple atlas quadrants.
                        for axis in zip(*uv):
                            self.assertFalse(min(axis) < .5 < max(axis))

    def test_orientation(self):
        for mesh in (p.HEDGE, p.SHRUB):
            groups = p.geometry(mesh)
            # First stem's +X/-Y edge faces outwards and cap faces up.
            x, y, _ = normal(groups[p.PALETTE][2][0])
            self.assertTrue(x > 0 and y < 0)
            self.assertGreater(normal(groups[p.PALETTE][8][0])[2], 0)
            # Upper texture edge follows the growing tip on the center seam.
            for xyz, uv, _ in groups[p.LEAF][::4]:
                self.assertGreater(xyz[2][2], xyz[1][2])
                self.assertLess(uv[2][1], uv[1][1])
        faces = p.geometry(p.CLUMP)[p.PALETTE]
        for front, back in zip(faces[::2], faces[1::2]):
            self.assertEqual(front[0][::-1], back[0])
            self.assertEqual(front[2][::-1], back[2])

    def test_reproducible_transfer_and_atlas_dependency(self):
        folder = Path(__file__).resolve().parent
        with patch.object(Path, "stat") as stat, patch.object(Path, "read_bytes") as read:
            stat.return_value.st_size = 1500
            read.return_value = b"same"
            a = p.digest(p.HEDGE, folder)
            p.geometry.cache_clear()
            self.assertEqual(a, p.digest(p.HEDGE, folder))
            read.side_effect = [b"same", b"same", b"changed atlas"]
            self.assertNotEqual(a, p.digest(p.HEDGE, folder))
        with self.assertRaises(KeyError):
            p.geometry("/Game/LeePlants/SM_Lee_Unknown")


if __name__ == "__main__":
    unittest.main()
