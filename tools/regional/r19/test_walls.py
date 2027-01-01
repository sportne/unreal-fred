"""Check the encoded tiles before engine compression, even after cleanup."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

import ue_walls
import walls

sys.path.append(str(walls.ROOT / "Saved/regional-rollout/R9/sites/lib"))
import numpy as np
from PIL import Image


def read(path):
    with Image.open(path) as im:
        return np.asarray(im, dtype="f") / 255


def linear(rgb):
    return ((rgb + .055) / 1.055) ** 2.4


class WallStudy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if all((walls.OUT / name).is_file() for name in ('manifest.json', 'soft_manifest.json')):
            return
        scratch = tempfile.TemporaryDirectory(prefix="R19Paint")
        cls.addClassCleanup(scratch.cleanup)
        cls.addClassCleanup(setattr, walls, 'OUT', walls.OUT)
        walls.OUT = Path(scratch.name).resolve()
        walls.generate(False)
        walls.generate(True)

    def test_scope(self):
        self.assertEqual(walls.manifest(), json.loads((walls.OUT / "manifest.json").read_bytes()))
        self.assertEqual(len(set(ue_walls.targets())), 9)
        self.assertEqual(set(ue_walls.SIDING.values()), set(walls.WOOD))
        for path in ue_walls.targets():
            original = walls.ROOT / "Content" / (path.removeprefix("/Game/") + ".uasset")
            self.assertTrue(original.is_file(), path)
            if path in ue_walls.SIDING:
                self.assertIn(ue_walls.GROOVES.encode(), original.read_bytes(), path)

    def test_paint(self):
        color = read(walls.filename("Paint_C"))
        norm = 2 * read(walls.filename("Paint_N")) - 1
        self.assertEqual(color.shape, (1024, 1024, 4))
        self.assertEqual(norm.shape, (1024, 1024, 3))
        np.testing.assert_array_equal(color[:, :, 0], color[:, :, 1])
        np.testing.assert_array_equal(color[:, :, 1], color[:, :, 2])
        tone = 2 * linear(color[:, :, 0])
        self.assertAlmostEqual(tone.mean(), 1, delta=.001)
        self.assertTrue(.035 < tone.std() < .075)
        # Average over 100 mm to catch oversized marks along a long wall.
        self.assertLess(tone.reshape(16, 64, 16, 64).mean((1, 3)).std(), .03)
        rough = 1.74 * color[:, :, 3]
        self.assertAlmostEqual(rough.mean(), .87, delta=.005)
        self.assertTrue(.03 < rough.std() < .07)
        self.assertLess(abs(np.linalg.norm(norm, axis=2) - 1).max(), .006)
        self.assertTrue(.025 < np.sqrt((norm[:, :, :2] ** 2).sum(2).mean()) < .08)

    def test_laps(self):
        # Both steep normal rows straddle each lap in the original swatch.
        rows = np.ceil(np.arange(12) * 512 / 12).astype(int)
        grooves = read(walls.source("siding_N"))[:, :, 1].mean(1)
        np.testing.assert_array_equal(np.flatnonzero(grooves > .7),
                                      np.sort(np.r_[rows, (rows - 1) % 512]))
        for key in walls.WOOD:
            old = read(walls.source(key))
            color = read(walls.filename(key))
            self.assertEqual(color.shape, (512, 512, 4))
            rgb, rough = color[:, :, :3], color[:, :, 3] * 1.68
            means = [linear(a).mean((0, 1), dtype=float) for a in (old, rgb)]
            np.testing.assert_allclose(*means, rtol=.0002)
            self.assertTrue(.02 < (linear(rgb) / linear(old)).std() < .04)
            self.assertTrue(np.all(rgb[rows].mean((1, 2)) < rgb[rows - 1].mean((1, 2)) - .06))
            self.assertAlmostEqual(rough.mean(), .84, delta=.005)
            self.assertTrue(.06 < rough.std() < .11)

    @unittest.skipUnless((walls.OUT / "soft_manifest.json").is_file(), "Run walls.py --soft")
    def test_soft(self):
        self.assertEqual(walls.manifest(True),
                         json.loads((walls.OUT / "soft_manifest.json").read_bytes()))
        base = read(walls.filename("Paint_C"))
        for key, gain in walls.SOFT.items():
            tile = read(walls.filename(key))
            np.testing.assert_array_equal(tile[:, :, 3], base[:, :, 3])
            tone = 2 * linear(tile[:, :, 0])
            self.assertAlmostEqual(tone.mean(), 1, delta=.001)
            self.assertAlmostEqual(tone.std() / (2 * linear(base[:, :, 0])).std(), gain, delta=.003)

    def test_repeat(self):
        # The wrapped board edge should be comparable to other board edges.
        for key in walls.NAMES:
            data = read(walls.filename(key))
            for tile in (data, data.transpose(1, 0, 2)):
                step = abs(tile[0] - tile[-1]).mean(0)
                interior = abs(np.diff(tile, axis=0)).mean(1)
                self.assertTrue(np.all(step < interior.max(0) * 1.2), key)


if __name__ == "__main__":
    unittest.main()
