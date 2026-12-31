"""Offline quality gates on the actual encoded R16 maps. Run after surface.py."""
import json
import unittest

import numpy as np
from PIL import Image

from surface import read, relief, slopes
from surface_plan import BINDINGS, DEST, OUT, ROOT, SIZE, TILES, filename, inputs, manifest, original, textures


def reduced(a, width):
    return a.reshape(SIZE // width, width, SIZE // width, width, -1).mean((1, 3))


def metrics(rgb, rough, normal, width):
    luma = reduced(rgb, width) @ np.array([.2126, .7152, .0722], dtype="f")
    slopes_xy = reduced(normal[:, :, :2], width)
    return np.array([luma.std() / luma.mean(), reduced(rough, width).std(),
                     np.sqrt(np.square(slopes_xy).sum(2).mean())])


def result(key):
    color, normal = [np.asarray(Image.open(filename(t)), dtype="f") / 255 for t in textures(key)]
    assert color.shape == (SIZE, SIZE, 4) and normal.shape == (SIZE, SIZE, 3)
    rgb = color[:, :, :3]
    linear = np.where(rgb > .04045, ((rgb + .055) / 1.055) ** 2.4, rgb / 12.92)
    return linear, color[:, :, 3] * TILES[key].gain, normal * 2 - 1


def seam_ratio(a, axis):
    """Compare edge derivative to strong interior seams like stair and slate joints."""
    boundary = np.abs(a.take(-1, axis) - a.take(0, axis)).mean()
    interior = np.abs(np.diff(a, axis=axis)).mean(axis=1-axis)
    return float(boundary / max(float(np.quantile(interior, .999)), .0001))


class SurfaceTest(unittest.TestCase):
    def test_inputs(self):
        report = json.loads((OUT / "manifest.json").read_bytes())
        self.assertEqual(report, manifest())
        self.assertEqual(len(report["textures"]), 27)
        self.assertEqual(set(report["materials"]), set(BINDINGS))
        self.assertEqual(set(k for k, _ in BINDINGS.values()), set(TILES))
        self.assertEqual(inputs("Seat")[1].read_bytes(), inputs("Paver")[1].read_bytes())
        for material, (key, _) in BINDINGS.items():
            self.assertTrue(all(a.startswith(DEST + "/T_R16_") for a in textures(key)))
            for a in (material, *original(material)):
                self.assertTrue((ROOT / "Content" / (a[len("/Game/"):] + ".uasset")).is_file(), a)

    def test_detect_seam(self):
        # A ramp has a discontinuity only at the repeat. A cosine wraps smoothly.
        i = np.arange(SIZE, dtype="f") / SIZE
        for axis in (0, 1):
            ramp = np.broadcast_to(i, (SIZE, SIZE))
            ramp = ramp.T if axis == 0 else ramp
            self.assertGreater(seam_ratio(ramp, axis), 10)
            self.assertLess(seam_ratio(np.cos(2 * np.pi * ramp), axis), .01)

    def test_relief_registration(self):
        tile = TILES["Slab"]
        i = np.arange(SIZE, dtype="f") * (2 * np.pi / SIZE)
        # Unequal U and V periods catch axis swaps. A flipped channel must invert the cut.
        z = np.cos(42 * i[:, None]) + np.sin(98 * i[None, :])
        h = relief(tile, *slopes(z, tile))
        # Known response of each wavelength to the 1.8 to 25 mm band pass.
        def gain(cycles, span):
            freq = (cycles * 2 * np.pi / span) ** 2
            central = (np.sin(cycles * 2 * np.pi / SIZE) * SIZE / span) ** 2
            return ((np.exp(-1.62 * freq) - np.exp(-312.5 * freq))
                    * central / (central + .0001))
        expected = (np.cos(42 * i[:, None]) * gain(42, tile.height)
                    + np.sin(98 * i[None, :]) * gain(98, tile.width))
        self.assertLess(float(np.max(abs(h - expected))), .0001)

    def test_maps(self):
        for key in TILES:
            with self.subTest(key=key):
                old = read(key)
                rgb, rough, normal = result(key)
                self.assertLess(float(abs(np.linalg.norm(normal, axis=2) - 1).max()), .007)
                self.assertGreater(float(normal[:, :, 2].min()), .24)
                # The original bevels must point in the same direction. Detect
                # a flipped green channel even on surfaces with shallow relief.
                for ch in (0, 1):
                    xy = normal[:, :, ch]
                    source = old[2][:, :, ch]
                    self.assertGreater(float((xy * source).mean() / (source * source).mean()), .80)
                self.assertGreater(float(rough.min()), .53)
                self.assertLess(float(rough.max()), .991)
                means = [a.mean((0, 1), dtype=np.float64) for a in (rgb, old[0])]
                self.assertLess(float(np.max(abs(means[0] / means[1] - 1))), .002)
                base = metrics(*old, 8)
                final = metrics(rgb, rough, normal, 8)
                fine = metrics(rgb, rough, normal, 1)
                broad = metrics(rgb, rough, normal, 32)
                print(key, "matte", round(float(rough.mean()), 3), "luma variation / roughness SD / normal XY RMS",
                      np.round(np.r_[base, final, fine, broad], 3))
                self.assertGreater(final[2], base[2])
                self.assertLess(fine[2], .31)
                if key in ("Slab", "Formed", "Asphalt", "Walk"):
                    self.assertGreater(final[1], 1.35 * base[1])
                    self.assertLess(broad[0], .10)
                if key == "Asphalt":
                    self.assertGreater(final[0], 2 * base[0])
                    self.assertGreater(final[2], 2 * base[2])
                    # Keep chip contrast at 4 mm without reintroducing the
                    # dark blotches visible after 125 mm averaging.
                    self.assertGreater(fine[0], .16)
                    self.assertLess(broad[0], .04)
                    self.assertLess(final[0], .14)
                # Only new modulation should be free of edge stripes. The original
                # maps have deliberate border joints, e.g. the herringbone trim.
                changes = (rgb[:, :, 0] / old[0][:, :, 0].clip(.004), rough - old[1],
                           normal[:, :, 0] - old[2][:, :, 0], normal[:, :, 1] - old[2][:, :, 1])
                for a in changes:
                    for axis in (0, 1):
                        self.assertLess(seam_ratio(a, axis), 1.3)


if __name__ == "__main__":
    unittest.main()
