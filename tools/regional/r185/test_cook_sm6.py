"""Offline tests for the isolated renderer cook. Never run Unreal or the game."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from tools.regional.r185 import cook_sm6 as cook


class ExperimentalCook(unittest.TestCase):
    def test_only_generated_intermediate_is_filtered(self):
        with TemporaryDirectory() as temp:
            repo = Path(temp).resolve()
            tree = Path("Content/RegionalVegetation/Intermediate/atlas.uasset")
            plugin = Path("Plugins/FredLighting")
            generated = plugin / "Intermediate/build.obj"
            source = plugin / "Source/FredLighting.cpp"
            for name in (tree, generated, source, plugin / "FredLighting.uplugin", Path(cook.NAME)):
                (repo / name).parent.mkdir(exist_ok=True, parents=True)
                (repo / name).write_bytes(b"fixture")
            for folder in ("Config", "Build", "Binaries", "Intermediate/Source", "Saved"):
                (repo / folder).mkdir(parents=True)
            (repo / cook.stage.CONFIG).write_bytes((cook.stage.REPO / cook.stage.CONFIG).read_bytes())
            root = repo / "Saved/R185SM6"
            project = root / "Project"
            with patch.object(cook.stage, "REPO", repo), patch.object(cook, "ROOT", root), \
                    patch.object(cook, "PROJECT", project):
                cook.prepare()
                self.assertFalse((project / generated).exists())
                self.assertEqual((project / tree).read_bytes(), b"fixture")
                cook.check_inputs()
                (project / source).write_bytes(b"altered")
                with self.assertRaises(ValueError):
                    cook.check_plugins()
                (project / tree).write_bytes(b"altered")
                with self.assertRaises(ValueError):
                    cook.check_inputs()
                with self.assertRaises(FileExistsError):
                    cook.prepare()

    def test_renderer(self):
        source = (cook.stage.REPO / cook.stage.CONFIG).read_text(encoding="utf-8-sig")
        result = cook.experimental_config(source)
        for line in ("DefaultGraphicsRHI=DefaultGraphicsRHI_DX11", "+D3D11TargetedShaderFormats=PCD3D_SM5",
                     "r.Shadow.Virtual.Enable=0", "r.AllowStaticLighting=False"):
            self.assertIn(line, source)
            self.assertIn(line, result)
        self.assertIn("!D3D12TargetedShaderFormats=ClearArray\n+D3D12TargetedShaderFormats=PCD3D_SM6", result)
        self.assertIn("r.GenerateMeshDistanceFields=True", result)
        self.assertIn("r.RayTracing=True", result)
        self.assertIn("r.SkinCache.CompileShaders=True", result)
        with self.assertRaises(ValueError):
            cook.experimental_config(source + source)

    def test_display_failure_even_after_success(self):
        cook.check_log("BUILD SUCCESSFUL")
        with self.assertRaises(ValueError):
            cook.check_log("LogCook: Display: Missing package /Game/Water\nBUILD SUCCESSFUL")
        with self.assertRaises(ValueError):
            cook.check_log("LogCook: Display: Package /Game/Cell has a dependency on package "
                           "/Game/RegionalVegetation/Intermediate/M_Tree_Mid which does not exist.\n"
                           "BUILD SUCCESSFUL")
        with self.assertRaises(ValueError):
            cook.check_log("Compiling shaders")

    def test_receipt_covers_whole_game(self):
        with TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            windows = root / "Windows"
            windows.mkdir()
            (windows / "file").write_bytes(b"original")
            receipt = root / "audit.json"
            receipt.write_text(json.dumps({"package": cook.stage.digest(cook.stage.inventory(windows, True))}))
            with patch.object(cook, "OUTPUT", root), patch.object(cook, "RECEIPT", receipt):
                self.assertEqual(cook.verify(), windows)
                (windows / "other").write_bytes(b"extra")
                with self.assertRaises(ValueError):
                    cook.verify()


if __name__ == "__main__":
    unittest.main()
