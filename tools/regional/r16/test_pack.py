"""Small boundary fixtures. Real inputs have their own placement audits."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from tools.regional.r16 import pack as p

np = p.np


class FinishPack(TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.data = self.root / "lee"
        self.data.mkdir()
        self.base = self.data / "surfaces.npz"
        self.tri = np.array([[-60., 3., 327.5, 0., 0.], [60., 12., 327.5, 0., 1.],
                             [24., -8., 327.6, 1., 0.]])
        (self.data / "materials.json").write_text('{"paint":"@yellow"}')

    def test_crosses_bin_boundary_once_and_keeps_trunk_grounded(self):
        near = self.tri
        other = self.tri + [-p.CELL, 0., 0., 0., 0.]
        np.savez(self.base, paint=[near, other])
        tree = dict(mesh="/Game/Example", xyz_cm=[10, 12, 327], rotation=[0, 50, 0],
                    scale=[.8, .9, .8], trunk_cm=[15, 210])
        (self.data / "placements.json").write_text(json.dumps(dict(stem=tree)))
        with patch.object(p.d, "sha", return_value="fake"):
            plan = p.pack(["lee"], self.root)
        self.assertEqual(len(plan["meshes"]), 2)
        self.assertEqual(plan["placements"]["Trunk_stem"]["xyz_cm"], [10, 12, 432])
        self.assertEqual(plan["placements"]["Trunk_stem"]["scale"], [.30, .30, 2.10])
        self.assertEqual(plan["cells"]["X100Y100"]["groups"]["Plant_0"]["distance"], 40_000)
        for key, source in [("X100Y100", near), ("X99Y100", other)]:
            mesh = "Finish_" + key
            self.assertEqual(plan["meshes"][mesh]["slots"], [[p.YELLOW, 1]])
            raw = np.fromfile(self.root / "pack" / (mesh + ".bin"), dtype="<f4").reshape((3, 8))
            pivot = plan["cells"][key]["pivot"]
            np.testing.assert_allclose(raw[:, :3] + pivot, source[:, :3], atol=.003)
            np.testing.assert_array_equal(raw[:, 3:5], source[:, 3:5])

    def test_rejects_backfaces_and_nonfinite_input(self):
        for sample in [self.tri[::-1], self.tri * np.nan]:
            np.savez(self.base, paint=[sample])
            with self.assertRaises(AssertionError):
                list(p.read_surfaces(self.data))
