"""Offline checks for the regional masonry and finish pass."""
import json
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

if __package__:
    from . import region_walls as w
else:
    import region_walls as w

sys.path.append(str(w.ROOT / "Saved/regional-rollout/R9/sites/lib"))
import numpy as np
from PIL import Image


class RegionalWalls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Keep the running study's prepared texture and UE receipt untouched.
        with TemporaryDirectory() as folder:
            out = w.Path(folder).resolve()
            with patch.multiple(w, OUT=out, PNG=out / w.PNG.name):
                report = w.prepare()
                assert report == json.loads((out / "manifest.json").read_bytes()) == w.manifest()
                with Image.open(w.PNG) as im:
                    cls.tile = np.asarray(im, dtype="f") / 255 - .5

    def test_bond_follows_both_fields(self):
        self.assertEqual(self.tile.shape, (1024, 1024, 4))
        factor = 1 + .72*self.tile[:, :, 2]
        rough = .78 + .42*self.tile[:, :, 3]
        self.assertAlmostEqual(rough.mean(), .78, delta=.001)
        self.assertTrue(.025 < rough.std() < .060)
        self.assertTrue(.035 < factor.std() < .075)
        for key in w.BRICK:
            with Image.open(w.ART / (key + ".png")) as image:
                rgb = np.asarray(image, dtype="f") / 255
            adjusted = rgb * factor[:, :, None]
            np.testing.assert_allclose(adjusted.mean((0, 1), dtype=float),
                                       rgb.mean((0, 1), dtype=float), rtol=.0004)
            # The lime joint stays rougher than the fired face.
            mortar = rgb[:, :, 1] > .30
            self.assertGreater(rough[mortar].mean(), rough[~mortar].mean() + .045)

    def test_relief_and_seams(self):
        for axis in (0, 1):
            rows = self.tile.swapaxes(0, axis)
            seam = abs(rows[0] - rows[-1]).mean(0)
            peak = abs(np.diff(rows, axis=0)).mean(1).max(0)
            self.assertTrue(np.all(seam < peak * 1.10))
        slopes = self.tile[:, :, :2]
        self.assertLess(abs(slopes.mean((0, 1))).max(), .0002)
        self.assertTrue(.10 < np.sqrt((slopes**2).sum(2).mean()) < .17)
        # DirectX V grows down the wall. At the upper edge of each bed the
        # height is falling, then rising again just before the next course.
        troughs = np.rint(np.arange(1, 21) * 1024 / 20 - 3).astype(int)
        self.assertTrue(np.all(slopes[troughs - 2, :, 1].mean(1) > .15))
        self.assertTrue(np.all(slopes[troughs + 2, :, 1].mean(1) < -.15))

    def test_installed_coverage_and_exclusions(self):
        paths = set(w.targets())
        self.assertEqual(len(paths), 11)
        self.assertFalse(paths.intersection(w.f.targets()))
        self.assertFalse(any(p.startswith(("/Game/MarketSquare/", "/Game/R12/")) for p in paths))
        self.assertFalse(any("Atlas" in p or "Glass" in p or "Blue" in p for p in paths))
        for p in paths:
            self.assertTrue((w.ROOT / "Content" / (p[6:] + ".uasset")).is_file())
        directory = w.ROOT / "Content/World/Regional"
        masks = [p.encode() + b"\0" for p in w.PAINT]
        hits = np.zeros(len(masks), dtype=int)
        total = 0
        for file in (directory / "CityBlocks").glob("SM_*Building*.uasset"):
            with file.open("rb") as stream:
                header = stream.read(256*1024)
            found = [mask in header for mask in masks]
            total += int(any(found))
            hits += found
        self.assertEqual(total, 74)
        self.assertEqual(hits.tolist(), [59, 25, 15, 8])
        for k in w.BRICK + w.TRIM:
            file = directory / ("Source/Materials/M_R02_" + k + ".uasset")
            self.assertIn(b"Rough", file.read_bytes())

    def test_original_trim_uv_marker(self):
        """If the original transfer exists, verify the marker in the sampled block."""
        self.assertIn("abs(Panel.x) + abs(Panel.y - 1.)", w.JOINERY)
        batch = "SM_Regional02_0178"
        file = w.ROOT / "Saved/phase4b/procedural/ue02/export" / (batch + ".bin")
        if not file.exists():
            self.skipTest("Optional Regional02 transfer is absent")
        index = w.ROOT / "tools/phase4b/streaming/source/batches.json"
        row = json.loads(index.read_bytes())["rows"][batch]
        self.assertEqual(w.f.digest(file), row["digest"])
        n, data = row["count"], file.read_bytes()
        uv = np.frombuffer(data, "<f4", n*6, 36*n).reshape(n, 3, 2)
        slots = np.frombuffer(data, "<i4", n, 60*n)
        selected = uv[np.isin(slots, [row["materials"].index(k) for k in w.TRIM])]
        constant = (np.ptp(selected, axis=1) == 0).all(1)
        self.assertEqual(constant.sum(), 45008)
        self.assertTrue(np.all(selected[constant] == [0., 1.]))
        self.assertFalse(np.any(np.all(selected[~constant] == [0., 1.], axis=(1, 2))))


if __name__ == "__main__":
    unittest.main()
