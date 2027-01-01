"""Offline checks for the R19 trim study. Run after trim.prepare()."""

import json
import runpy
import sys
import unittest

if __package__:
    from . import trim
else:
    import trim

sys.path.append(str(trim.trial.ROOT / "Saved/regional-rollout/R9/sites/lib"))
import numpy as np
from PIL import Image


def read(path):
    with Image.open(path) as im:
        return np.asarray(im, dtype=float) / 255


def linear(s):
    return ((s + .055) / 1.055) ** 2.4


class Trim(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = json.loads((trim.OUT / "manifest.json").read_bytes())
        cls.rgba = read(trim.FILE)
        cls.value = 2 * linear(cls.rgba[:, :, 0])

    def test_tints_and_texture(self):
        self.assertEqual(trim.sources(), self.report["sources"])
        self.assertEqual(trim.fronts.digest(trim.FILE), self.report["texture"])
        self.assertEqual(self.rgba.shape, (512, 512, 4))
        self.assertEqual(np.ptp(self.rgba[:, :, :3], axis=2).max(), 0)
        self.assertEqual(set(trim.base.SIDING.values()), set(self.report["shades"]))
        self.assertEqual(len(trim.base.SIDING), 6)
        for key, tint in self.report["shades"].items():
            original = linear(read(trim.walls.source(key)))
            applied = self.value[:, :, None] * tint
            self.assertLess(applied.max(), 1.)
            np.testing.assert_allclose(original.mean((0, 1)), applied.mean((0, 1)), rtol=.001)

    def test_seam_registration(self):
        rows = np.ceil(np.arange(12) * 512 / 12).astype(int)
        groove = read(trim.walls.source("siding_N"))[:, :, 1].mean(1)
        self.assertTrue(np.all((self.value[rows - 1] - self.value[rows]).mean(1) > .25))
        np.testing.assert_array_equal(np.flatnonzero(groove > .7), np.sort(np.r_[rows, (rows-1) % 512]))

    def test_color_and_roughness(self):
        # Compare against the previous study after removing the shared
        # swatch pattern and the common lap, including sRGB quantization.
        fields = runpy.run_path(str(trim.trial.ROOT / "tools/phase3l/surfaces.py"))
        brush, dry = trim.walls.siding(np, fields)
        signals = []
        for key in trim.walls.WOOD:
            channel = linear(read(trim.walls.source(key)))[:, :, 1]
            signals.append(channel / channel.mean())
        phase = np.arange(512)[:, None] * 12 / 512 % 1
        seam = 1 - .21*np.exp(-12*phase) + .048*np.exp(24*(phase-1))

        def gain(strength):
            field = np.mean(signals, axis=0) * (seam + strength * 1.65 * brush)
            return field / field.mean()

        base = gain(0)
        ratio = (self.value - base).std() / (gain(1) - base).std()
        self.assertTrue(.35 < ratio < .45, ratio)
        roughness = self.rgba[:, :, 3] * 1.68
        self.assertAlmostEqual(roughness.mean(), .84, delta=.001)
        self.assertAlmostEqual(roughness.std() / (dry.std()*1.68), .4, delta=.01)

    def test_localized_wear(self):
        old, new = trim.fronts.PORCH, trim.PORCH
        self.assertEqual(old.split("if (joinery)")[0], new.split("if (joinery)")[0])
        self.assertEqual(old.split("// Cast")[1], new.split("// Cast")[1])
        self.assertEqual(new.count("Texture2DSample"), 1)
        self.assertIn(trim.SILL.strip(), new)
        self.assertIn(trim.ENDS.rstrip(), new)
        self.assertIn("if (nose)", new)
        self.assertNotIn("Time", new)


if __name__ == "__main__":
    unittest.main()
