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
