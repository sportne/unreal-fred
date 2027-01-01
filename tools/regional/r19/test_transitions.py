"""Offline distance checks on linear texels before BC7 and mip filtering."""
import sys
import unittest
from unittest.mock import patch

import transitions as t
import ue_transitions as ue

sys.path.insert(0, str(t.OUT.parent / "regional-rollout/R9/sites/lib"))
import numpy as np
import shapely as sh


def sample(tex, xy, origin=t.ORIGIN, span=t.SPAN):
    """Bilinear red-channel readback in metres at interior world points."""
    uv = (xy - origin) / span * len(tex) - .5
    ij = np.floor(uv).astype(int)
    col, row = ij.T
    u, v = (uv - ij).T
    value = sum(tex[row + y, col + x, 0] * a * b
                for y, a in enumerate((1-v, v)) for x, b in enumerate((1-u, u)))
    return (value / 127.5 - 1) * t.RANGE


class Shoulders(unittest.TestCase):
    def test_sod_scope(self):
        # blocks_pack groups intact triangles by centroid in 250 m cells.
        cameras = np.array([[-1246.21, 469.93], [-1261.72, 381.20], [-1468.65, -151.16]])
        cells = np.floor(cameras / 250).astype(int) + 100
        self.assertEqual(len(ue.TILES), 3)
        for col, row in cells:
            path, = [p for p in ue.TILES if f"/SM_X{col}Y{row}_Surface00_" in p]
            asset = t.HERE.parents[2] / "Content" / (path[6:] + ".uasset")
            self.assertIn(ue.SOD.encode(), asset.read_bytes())
        self.assertIn("smoothstep(10., 20.", ue.SOD_CODE)
        self.assertNotIn("smoothstep(10., 20.", ue.CODE)

    def test_world_alignment(self):
        origin, span = (-51, -33), (80, 96)
        asphalt = sh.LineString([(-44, -23), (18, 13)]).buffer(1.36)
        walk = sh.box(-39, 30, -17, 32)
        tex = t.bake([asphalt, walk], 128, origin, span)
        self.assertEqual(tex.shape, (128, 128, 3))
        self.assertTrue((tex[[0, -1]] == [255, 0, 0]).all())
        self.assertTrue((tex[:, [0, -1]] == [255, 0, 0]).all())
        self.assertEqual(set(np.unique(tex[:, :, 1])), {0, 155, 255})
        x = np.linspace(-37, -19, 300)
        for dy in (-.2, 0., .22):
            p = np.column_stack((x, np.full_like(x, 32 + dy)))
            np.testing.assert_allclose(sample(tex, p, origin, span), dy, atol=.005)
            p = np.linspace((-44, -23), (18, 13), 400)[25:-25]
            out = np.array([36, -62]) / np.hypot(36, 62)
            q = p + (1.36 + dy) * out
            np.testing.assert_allclose(sample(tex, q, origin, span), dy, atol=.005)

    @unittest.skipUnless((t.OUT / "bank/path.bin").exists() and t.SOURCE.exists(),
                         "R19 readback and shoulder bake are temporary")
    def test_study(self):
        from PIL import Image
        # R16 campus imports the R11 module named finishes. Discovery can
        # have the unrelated R19 module of that name cached already.
        with patch.dict(sys.modules), patch.object(sys, "path", sys.path.copy()):
            sys.modules.pop("finishes", None)
            areas = t.footprints()
        with Image.open(t.SOURCE) as im:
            tex = np.asarray(im)
        np.testing.assert_array_equal(tex, t.bake(areas))
        # The city uses only the asphalt band. Mask and noise in that
        # band must stay identical to the reviewed dual-area study.
        active = tex[:, :, 1] == 255
        canal = t.bake(areas[:1])
        np.testing.assert_array_equal(canal[active], tex[active])
        self.assertTrue((canal[~active] == [255, 0, 0]).all())
        for area, tolerance in zip(areas, (.005, .05)):
            points = sh.get_coordinates(sh.segmentize(area.boundary, .125))
            residual = abs(sample(tex, points))
            self.assertLess(np.quantile(residual, .95), tolerance)
            # Sharp corners and tiny cutouts can lie between four texels.
            self.assertLess(residual.max(), .4)
        outside = np.array([[-1280, -320], [-800, 0], [-550, 150]])
        np.testing.assert_allclose(sample(tex, outside), t.RANGE)


if __name__ == "__main__":
    unittest.main()
