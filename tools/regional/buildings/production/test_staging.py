"""Neighborhood isolation and route coverage without starting Unreal."""

import os
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

BUILDINGS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BUILDINGS))
from rehearsal import stage, ue_probe, walk


class Staging(unittest.TestCase):
    def test_seed_reverts_only_the_integrated_houses(self):
        house, downtown = "Content/House.uasset", "Content/Shop.uasset"
        actor = {house: "pre-upgrade"}
        original = actor | {downtown: "old", stage.common.CONFIG: "regional", stage.PROJECT.name: "old"}
        content = {house: "upgraded", downtown: "new", "Content/R12/Mesh.uasset": "integrated"}
        checkout = content | {stage.common.CONFIG: "two maps", stage.PROJECT.name: "menu"}
        baseline = {"Content/": dict(files=len(content), sha256=stage.common.digest(content))}
        with (patch.object(stage, "pins", return_value=original),
              patch.object(stage, "HOUSE_ACTORS", stage.common.digest(actor)),
              patch.object(stage, "read", return_value=baseline) as read,
              patch.object(stage.common, "inventory") as inventory):
            inventory.side_effect = [actor, checkout]
            files, actors, record = stage.seed_plan()
            self.assertEqual(files, original | record["overlay"])
            self.assertEqual(files, actor | {downtown: "new", stage.common.CONFIG: "two maps",
                                            stage.PROJECT.name: "menu"})
            self.assertEqual(stage.source(house, actors), stage.BASE / "house-seed" / house)
            self.assertEqual(stage.source(downtown, actors), stage.common.REPO / downtown)
            inventory.side_effect = [{house: "other"}]
            with self.assertRaisesRegex(AssertionError, "pre-R12"):
                stage.seed_plan()
            inventory.side_effect = [actor, checkout | {downtown: "other"}]
            with self.assertRaisesRegex(AssertionError, "city baseline"):
                stage.seed_plan()
            read.return_value = record
            inventory.side_effect = [files, files | {downtown: "old"}]
            self.assertEqual(stage.audit_trial(), {})
            with self.assertRaises(AssertionError):
                stage.audit_trial()

    def test_trial_requires_both_maps_and_a_matching_streamed_actor(self):
        from baseline import package

        mesh = stage.DEST + "/SM_Near"
        install = dict(sites={}, batches={"A": dict(package="actor", mesh=mesh)})
        rows = {"a": ("A", "actor", ("cell", "key")), "b": ("B", "other", None)}
        files = {name.casefold() + ".umap": 1 for name in (package.MAIN, stage.LEVEL)}
        files[mesh.casefold() + ".uasset"] = 1
        with (patch.object(package, "latest") as latest,
              patch.object(package, "verified_partition", return_value=rows),
              patch.object(package, "listing", return_value=files)):
            result = stage.cooked(install)
            latest.assert_called_once_with(stage.TRIAL)
            self.assertEqual(result["owner_cells"], {"A": "cell (key)"})
            self.assertEqual(result["spatial_actors"], 1)
            for level in (package.MAIN, stage.LEVEL):
                name = level.casefold() + ".umap"
                files.pop(name)
                with self.assertRaises(AssertionError):
                    stage.cooked(install)
                files[name] = 1
            install["batches"]["A"]["package"] = "other"
            with self.assertRaises(AssertionError):
                stage.cooked(install)

    def test_prior_view_checks_the_marker_and_the_installed_files(self):
        from production import views

        prior = views.stage.read(views.HERE / "Core/outcomes.json")["build_sha256"]
        with (patch.object(views, "OUT", Path("R12C")),
              patch.object(views.stage, "current_playtest") as marker,
              patch.object(views.playtest, "fingerprint") as actual):
            for declared, installed in ((prior, prior), ("stale", prior),
                                        (prior, "modified"), ("newer", "newer")):
                with self.subTest(declared=declared, installed=installed):
                    marker.return_value.read_text.return_value = declared + "\n"
                    actual.return_value = installed
                    if declared == installed == prior:
                        views.verify_source("prior")
                    else:
                        with self.assertRaisesRegex(AssertionError, "no longer R12B"):
                            views.verify_source("prior")

    def test_multiple_r12c_batches_use_distinct_verified_baselines(self):
        from production import views

        prior = views.stage.read(views.HERE / "Ring/outcomes.json")["build_sha256"]
        self.assertNotEqual(views.prior_label("Ring"), "R12C")
        self.assertNotEqual(views.prior_label("Ring"), views.prior_label("Core"))
        with self.assertRaises(ValueError):
            views.prior_label("../Ring")
        with (patch.object(views, "OUT", Path("R12C")),
              patch.object(views.stage, "current_playtest") as marker,
              patch.object(views.playtest, "fingerprint", return_value=prior)):
            marker.return_value.read_text.return_value = prior + "\n"
            views.verify_source("prior", "Ring")
            with self.assertRaises(AssertionError):
                views.verify_source("prior", "Core")
            with patch.object(views.receipt, "sha", return_value="substituted"):
                with self.assertRaises(AssertionError):
                    views.verify_source("prior", "Ring")

    def test_replay_includes_group_views_and_withdrawals_in_original_order(self):
        from production import views
        from tempfile import TemporaryDirectory

        with TemporaryDirectory() as folder, patch.object(views, "OUT", Path(folder) / "R12C"):
            root = views.OUT / "captures" / "prior_Ring"
            root.mkdir(parents=True)
            (root / "views.json").write_text('{"LeeWalk":"1 2 3 4 5 6","Arc_1":"0 1 2 3 4 5"}')
            (root / "LeeWalk.png").touch()
            with self.assertRaisesRegex(AssertionError, "Incomplete previous"):
                views.capture_poses("after", [], "Ring")
            (root / "Arc_1.png").touch()
            self.assertEqual(list(views.capture_poses("after", [], "Ring")), ["LeeWalk", "Arc_1"])
            with self.assertRaisesRegex(AssertionError, "Missing named"):
                views.capture_poses("after", [], "Wrong")

    def test_profile_paths_in_fresh_processes(self):
        # As in UE commandlets, the selected profile binds at import time.
        env = os.environ.copy()
        env.pop("FRED_LAFAYETTE", None)
        env.pop("FRED_NEIGHBORHOOD", None)
        script = """
from production import stage, views
from rehearsal import walk
engine = stage.engine
expected = engine.ROLL / sys.argv[1]
assert engine.BASE == engine.ROLL / 'R8i'
assert stage.ROOT == engine.OUT == views.OUT == expected
assert engine.TRIAL == expected / 'region'
assert engine.TRANSFER == expected / 'live'
assert walk.OUT == expected / 'walk'
"""
        for value in (None, "R12A", "R12B", "R12C", "../R8i"):
            with self.subTest(profile=value):
                current = env if value is None else env | {"FRED_NEIGHBORHOOD": value}
                result = subprocess.run(
                    [sys.executable, "-B", "-c", "import sys\n" + script, value or "R12A"],
                    cwd=BUILDINGS, env=current, capture_output=True, text=True,
                )
                if value == "../R8i":
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn("Unknown neighborhood trial", result.stderr)
                else:
                    self.assertEqual(result.returncode, 0, result.stderr)

    def test_short_frontage_is_reported_and_cannot_be_walked(self):
        entry = ue_probe.wolfe.Entry(
            {"frame": {"origin": [0, 0, 10], "right": [1, 0]}, "walk": [-2, -1], "curb_y": -2},
            {"loc": [0, 0, 0], "side": "front", "yaw": 0, "depth": 0.15},
            {"toe": [0, -2]}, "house",
        )
        entry.front = False
        entry.start = 300
        result = ue_probe.from_road(None, entry, {"door": "front"})
        self.assertIn("insufficient street clearance", result["issues"][0])
        with self.assertRaises(AssertionError):
            walk.plan({"Core_1-1-street": result}, 150)

    def test_cumulative_routes_cover_only_exports_and_all_front_yards(self):
        refs = [f"Block{i // 25}_{i}" for i in range(100) if i % 5]
        models = {ref: {"design": {"doors": [{"id": ref, "side": "front"}]}} for ref in refs}
        doors = {ref + "-1": {"door": ref, "approach": "yard"} for ref in refs}
        street = {k + "-street": dict(d, approach="street") for k, d in doors.items()}
        probe = dict(doors=doors, street_doors=street)
        with patch.object(stage, "read", return_value=models):
            groups = list(walk.groups(probe))
            self.assertEqual(sum(map(len, groups)), 160)
            self.assertTrue(all(len(g) <= walk.BATCH for g in groups))
            street.popitem()
            with self.assertRaises(AssertionError):
                list(walk.groups(probe))


if __name__ == "__main__":
    unittest.main()
