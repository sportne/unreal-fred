"""Small, standalone checks on the neighborhood-to-engine handoff."""

import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from production import receipt
from rehearsal import stage, ue_probe
import playtest


class Handoff(unittest.TestCase):
    def test_rejects_stale_package_geometry_or_menu_before_capture(self):
        with TemporaryDirectory() as folder:
            plugin = Path(folder)
            (plugin / "Source").mkdir()
            (plugin / "FredDevMenu.uplugin").write_text("{}")
            cpp = plugin / "Source/Menu.cpp"
            cpp.write_text("first")
            snap = dict(sha="original", input_sha="trial")
            record = dict(snap, menu_sha=receipt.seal(receipt.menu_files(plugin)))
            receipt.check_build(record, snap, plugin)
            editor_test = plugin / "Source/FredDevMenu/Private/FredMenuTest.cpp"
            editor_test.parent.mkdir(parents=True)
            editor_test.write_text("#if WITH_EDITOR\n#endif\n")
            self.assertNotIn("Source/FredDevMenu/Private/FredMenuTest.cpp", receipt.playtest_menu(plugin))
            self.assertIn("Source/FredDevMenu/Private/FredMenuTest.cpp", receipt.menu_files(plugin))
            receipt.check_build(record, snap, plugin)
            extra = plugin / "Source/Unexpected.cpp"
            extra.write_text("trial only")
            with self.assertRaisesRegex(AssertionError, "menu changed"):
                receipt.check_build(record, snap, plugin)
            extra.unlink()
            for key in snap:
                with self.assertRaises(AssertionError):
                    receipt.check_build(record, {**snap, key: "new"}, plugin)
            cpp.write_text("second")
            with self.assertRaisesRegex(AssertionError, "menu changed"):
                receipt.check_build(record, snap, plugin)

    def test_actor_dependency_includes_finish_even_when_cut_is_identical(self):
        manifest = {"House": {"batch": "A", "color": "brick"}, "Other": {"batch": "B"}}
        cuts = {"A": {"removed": [1]}, "B": {"removed": [2]}}
        first = receipt.actor_inputs(manifest, cuts)
        manifest["House"]["color"] = "mist"
        now = receipt.actor_inputs(manifest, cuts)
        self.assertEqual(first["B"], now["B"])
        self.assertNotEqual(first["A"], now["A"])
        cuts["B"]["removed"].append(3)
        self.assertNotEqual(now["B"], receipt.actor_inputs(manifest, cuts)["B"])

    def test_checks_hold_only_and_added_sources_before_loading_ue(self):
        with TemporaryDirectory() as folder:
            path = Path(folder).resolve()
            root, inv = path / "live", path / "inputs"
            (inv / "Area").mkdir(parents=True)
            (root / "geometry").mkdir(parents=True)
            (root / "residual").mkdir()
            batch = inv / "Area/batch.json"
            batch.write_text("{}")
            sources = {"Area/batch.json": receipt.sha(batch), "Area/decisions.json": None,
                       "Area/readings.json": None}
            rows = {"A": {"id": "VGIN:1", "stage": "hold"}}
            files = {
                "block.json": {"batches": ["Area"], "sites": [{"id": "VGIN:1", "ref": "A"}]},
                "run.json": {}, "sites.json": {}, "report.json": {}, "descriptions.json": {},
                "residual/plans.json": {}, "geometry/manifest.json": {}, "geometry/entries.json": {},
                "geometry/contacts.json": {}, "geometry/audit.json": {
                    "outcomes": rows, "files": {}, "inputs": {}},
            }
            for key, obj in files.items():
                (root / key).write_text(json.dumps(obj))
            transfer = dict(batches=["Area"], sites={"VGIN:1": {"ref": "A"}}, sources=sources,
                            files={key: receipt.sha(root / key) for key in files})
            transfer["seal"] = receipt.seal(transfer)
            (root / "receipt.json").write_text(json.dumps(transfer))
            self.assertEqual(receipt.inputs(root, inv, None), ({}, {}, transfer["seal"]))
            decisions = inv / "Area/decisions.json"
            decisions.write_text("{}")
            with self.assertRaisesRegex(AssertionError, "decisions.json"):
                receipt.inputs(root, inv, None)
            decisions.unlink()
            (root / "run.json").write_text('{"other": 1}')
            with self.assertRaisesRegex(AssertionError, "run.json"):
                receipt.inputs(root, inv, None)

    def test_probe_handles_disjoint_areas_and_unplanted_streets(self):
        plans = {"A": {"pivot": [100, 0, 0], "roof_probes": {}},
                 "B": {"pivot": [90000, 0, 0], "roof_probes": {}}}
        houses = {"a": {"batch": "A", "pivot": [50, 0, 0]}}
        with patch.object(ue_probe.stage, "PRODUCTION", True):
            a, b = ue_probe.check_areas(houses, plans)
        self.assertLess(a[1], b[0])
        self.assertEqual(ue_probe.trunk_clearances({"a": ([0, 0, 0], [1, 1, 1])}, []), {})

    def test_trial_matches_current_descriptor_and_keeps_menu_development_only(self):
        current = stage.common.REPO / stage.PROJECT.name
        with TemporaryDirectory() as folder, patch.object(stage, "PROJECT", Path(folder) / current.name):
            stage.PROJECT.write_bytes(current.read_bytes())
            stage.check_project()
            trial = receipt.read(current)
            stage.PROJECT.write_text(json.dumps(dict(trial, Unknown=True)))
            with self.assertRaises(AssertionError):
                stage.check_project()
            menu = next(p for p in trial["Plugins"] if p["Name"] == "FredDevMenu")
            menu["TargetConfigurationDenyList"] = []
            stage.PROJECT.write_text(json.dumps(trial))
            with patch.object(stage.common, "REPO", Path(folder)), self.assertRaises(AssertionError):
                stage.check_project()

    def test_both_development_package_layouts(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            with self.assertRaises(FileNotFoundError):
                playtest.game_command(root)
            generic = root / "Engine/Binaries/Win64/UnrealGame.exe"
            native = root / "Fredericksburg/Binaries/Win64/Fredericksburg.exe"
            for file in (generic, native):
                file.parent.mkdir(parents=True)
                file.write_bytes(b"fixture")
                self.assertEqual(playtest.game_command(root)[0], file)
            self.assertEqual(playtest.game_command(root), [native])


if __name__ == "__main__":
    unittest.main()
