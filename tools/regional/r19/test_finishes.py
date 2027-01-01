"""R19 brick and concrete checks on decoded PNGs before UE compression."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

import finishes as f
import ue_finishes as ue

sys.path.append(str(f.ROOT / "Saved/regional-rollout/R9/sites/lib"))
import numpy as np
from PIL import Image


def tile(name):
    with Image.open(f.filename(name, FinishStudy.first)) as im:
        return np.asarray(im, dtype="f") / 255


def linear(color):
    return ((color[:, :, :3] + .055) / 1.055) ** 2.4


class FinishStudy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not (f.OUT / "manifest.json").is_file():
            scratch = tempfile.TemporaryDirectory(prefix="R19Finishes")
            cls.addClassCleanup(scratch.cleanup)
            cls.addClassCleanup(setattr, f, "OUT", f.OUT)
            f.OUT = Path(scratch.name).resolve()
            f.generate()
        cls.report = json.loads((f.OUT / "manifest.json").read_bytes())
        cls.first = cls.report["first"]

    def test_scope(self):
        self.assertEqual(f.manifest(self.first), self.report)
        self.assertEqual([f.plan.BINDINGS[p][0] for p in ue.targets()], list(f.KEYS))
        paths = [{f.filename(k, first) for k in self.report["textures"]} for first in (True, False)]
        self.assertEqual(paths[0] & paths[1], {f.filename("BrickField_" + ch) for ch in "CN"})
        for path, key in zip(ue.targets(), f.KEYS):
            asset = (f.ROOT / "Content" / (path[6:] + ".uasset")).read_bytes()
            original = f.plan.textures(key)
            shipped = [ue.DEST + "/T_R19_BrickField_" + ch for ch in "CN"] if path == ue.BRICK else original
            for expected in shipped:
                self.assertTrue(expected.encode() in asset, (path, expected))
            if path == ue.BRICK:
                self.assertFalse(any(old.encode() in asset for old in original))
            else:
                self.assertFalse(ue.DEST.encode() in asset, path)

    def test_encoded(self):
        for key in f.KEYS:
            color = tile(key + "_C")
            n = 2 * tile(key + "_N") - 1
            self.assertEqual(color.shape, (1024, 1024, 4))
            self.assertEqual(n.shape, (1024, 1024, 3))
            with Image.open(f.plan.inputs(key)[0]) as im:
                source = np.asarray(im, dtype="f") / 255
            np.testing.assert_allclose(linear(source).mean((0, 1), dtype=float),
                                       linear(color).mean((0, 1), dtype=float), atol=.00005)
            rough = color[:, :, 3] * f.plan.TILES[key].gain
            self.assertAlmostEqual(rough.mean(), .84 if key == "BrickField" else .815, delta=.002)
            self.assertTrue(.055 < rough.std() < .08)
            self.assertTrue(.5 < rough.min() and rough.max() < 1)
            self.assertLess(abs(np.linalg.norm(n, axis=2) - 1).max(), .007)
            self.assertGreater(n[:, :, 2].min(), .5)
            for data in (color, n):
                for t in (data, data.transpose(1, 0, 2)):
                    seam = abs(t[0] - t[-1]).mean(0)
                    interior = abs(np.diff(t, axis=0)).mean(1)
                    self.assertTrue((seam < interior.max(0) * 1.05).all(), key)

    def test_bond(self):
        rgb = linear(tile("BrickField_C"))
        hue = rgb[:, :, 1] / rgb[:, :, 0]
        y = rgb @ [.213, .715, .072]
        self.assertTrue(.21 < y[hue > .68].mean() < .23)
        self.assertTrue(.12 < y[hue < .44].mean() < .13)
        # Count mortar runs, including the joint crossing U = 0.
        joint = hue > .59
        self.assertEqual(np.count_nonzero(joint.all(1) & ~np.roll(joint.all(1), 1)), 36)
        for i in range(36):
            row = joint[int((i + .5) * 1024 / 36)]
            self.assertEqual(np.count_nonzero(row & ~np.roll(row, 1)), 12)

    def test_walk(self):
        # Match the 3M4 stagger and keep the ramp free of phantom joints.
        slab = linear(tile("Slab_C"))[:, :, 0]
        for row, shift in enumerate((310, 700)):
            profile = slab[row * 512 + 40:row * 512 + 472].mean(0)
            for i in range(3):
                center = int((shift + 1500 * i) * 1024 / 4500)
                self.assertLess(profile[center], .15)
                self.assertGreater(profile[center + 15], .4)
        ramp = linear(tile("Formed_C"))[:, :, 0]
        self.assertGreater(min(ramp.mean(0).min(), ramp.mean(1).min()), .38)

    def test_streaks(self):
        if self.first:
            self.skipTest("Directional limits apply to the revised finish")
        for key in ("Slab", "Formed"):
            y = linear(tile(key + "_C"))[:, :, 0]
            dims = f.plan.TILES[key]
            valid = np.ones(y.shape, dtype=bool)
            if key == "Slab":
                # Sample panel interiors only, avoiding joint edges in both
                # directions. Check changes over a 14 mm broom mark.
                u = (np.arange(1024)[None, :] + .5) * dims.width / 1024
                v = (np.arange(1024)[:, None] + .5) * dims.height / 1024
                u = u - 310 - 390 * (v // 1750)
                valid = (abs((u + 750) % 1500 - 750) > 90) & (abs((v + 875) % 1750 - 875) > 90)
            across, along = [np.std((y - np.roll(y, round(14 * 1024 / span), axis))[valid])
                             for span, axis in ((dims.width, 1), (dims.height, 0))]
            self.assertLess(abs(across / along - 1), .055, key)
            self.assertLess(np.mean(y[valid] < .35), .004, key)


if __name__ == "__main__":
    unittest.main()
