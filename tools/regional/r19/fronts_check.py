"""Offline R19B/F checks. Run with python -B fronts_check.py after fronts.py."""
import json
import re
import sys
import unittest

if __package__:
    from . import fronts as f
else:
    import fronts as f

sys.path.append(str(f.ROOT / "Saved/regional-rollout/R9/sites/lib"))
import numpy as np
from PIL import Image


def read(path):
    with Image.open(path) as image:
        return np.asarray(image, dtype="f") / 255


def linear(rgb):
    return ((rgb + .055) / 1.055) ** 2.4


class Fronts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = json.loads((f.OUT / "manifest.json").read_bytes())

    def test_reviewed_paint(self):
        self.assertEqual(f.manifest(), {k: self.report[k] for k in ("sources", "textures")})
        norm = read(f.filename("Paint_N")) * 2 - 1
        self.assertLess(abs(np.linalg.norm(norm, axis=2) - 1).max(), .006)
        for key, gain in f.walls.SOFT.items():
            rgba = read(f.filename(key))
            luminance = linear(rgba[:, :, 0]) * 2
            self.assertAlmostEqual(luminance.mean(), 1, delta=.001)
            self.assertTrue(.035 < luminance.std() / gain < .075)
            self.assertAlmostEqual(rgba[:, :, 3].mean() * 1.74, .87, delta=.005)

    def test_shared_siding(self):
        rgba = read(f.filename("Lap_C"))
        lap = 2 * linear(rgba[:, :, 0])
        rows = np.ceil(np.arange(12) * 512 / 12).astype(int)
        grooves = read(f.walls.source("siding_N"))[:, :, 1].mean(1)
        np.testing.assert_array_equal(np.flatnonzero(grooves > .7), np.sort(np.r_[rows, (rows-1) % 512]))
        self.assertTrue(np.all((lap[rows - 1] - lap[rows]).mean(1) > .25))
        for key in f.walls.WOOD:
            old = linear(read(f.walls.source(key)))
            new = lap[:, :, None] * self.report["shades"][key]
            np.testing.assert_allclose(new.mean((0, 1)), old.mean((0, 1), dtype=float), rtol=.001)
        dry = rgba[:, :, 3] * 1.68
        self.assertAlmostEqual(dry.mean(), .84, delta=.005)
        self.assertTrue(.06 < dry.std() < .11)
        for axis in (0, 1):
            lines = rgba.swapaxes(0, axis)
            seam = abs(lines[0] - lines[-1]).mean(0)
            self.assertTrue(np.all(seam < 1.2 * abs(np.diff(lines, axis=0)).mean(1).max(0)))

    def test_keys(self):
        keys = re.findall(r"oldFinish - float4\((.*?)\)", f.PORCH)
        colors = np.array([list(map(float, k.split(","))) for k in keys])
        for key in ("c7bfb1", "987c6b", "f3efe4", "253d46", "f3e9d4"):
            rgb = linear(np.array(list(bytes.fromhex(key))) / 255)
            nearest = np.max(abs(colors[:, :3] - rgb), axis=1)
            self.assertEqual(np.count_nonzero(nearest < .0004), int(key not in ("253d46", "f3e9d4")))
        np.testing.assert_allclose(colors[:, 3], .65)

    def test_cast_avoids_box_edge_shading_on_walks(self):
        self.assertNotIn("contact", f.PORCH)
        self.assertIn("1. + 1.85*tone", f.PORCH)
        self.assertIn(".24*polished", f.PORCH)

    def test_references(self):
        # These are package references in the 5be9e528 sources, not pixel counts.
        def hits(files, targets):
            names = []
            for file in files:
                data = file.read_bytes()
                if any(p.encode() + b"\0" in data for p in targets):
                    names.append(file.stem)
            return names

        houses = list((f.ROOT / "Content/R12").glob("SM_*.uasset"))
        self.assertEqual(len(hits(houses, [f.PALETTE])), 134)
        self.assertEqual(len(hits(houses, f.base.SIDING)), 102)
        mist = hits(houses, [p for p, k in f.base.SIDING.items() if k == "mist"])
        for site in ("2311747", "2311775"):
            self.assertTrue(any(site in name for name in mist))
        blocks = (f.ROOT / "Content/World/Regional/CityBlocks").glob("SM_*_Building*.uasset")
        self.assertEqual(len(hits(blocks, f.base.PAINT)), 182)


if __name__ == "__main__":
    unittest.main()
