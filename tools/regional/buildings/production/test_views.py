"""Check matched city captures without launching the game."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from production import views


class CityViews(unittest.TestCase):
    def test_before_requires_current_package_and_checkout(self):
        with (patch.object(views.stage, "current_playtest") as marker,
              patch.object(views.playtest, "fingerprint", return_value="new"),
              patch.object(views.playtest, "verify_city") as verify):
            marker.return_value.read_text.return_value = "old"
            with self.assertRaisesRegex(AssertionError, "Stale city"):
                views.verify_source("before")
            marker.return_value.read_text.return_value = "new"
            self.assertEqual(views.verify_source("before"), "new")
            verify.assert_called_once_with(views.stage.REPO / "Fredericksburg.uproject", "new")
            verify.side_effect = RuntimeError("Wrong checkout")
            with self.assertRaises(RuntimeError):
                views.verify_source("before")

    def test_before_launches_city_and_replays_only_city_captures(self):
        poses = {"MS01": "0 1 2 3 4 5"}
        with TemporaryDirectory() as folder, patch.object(views, "OUT", Path(folder).resolve()):
            root = views.OUT / "captures"
            (root / "R8i").mkdir(parents=True)
            (root / "R8i/views.json").write_text("{}")
            with self.assertRaisesRegex(AssertionError, "current city"):
                views.capture_poses("after", [], "Core")
            dest = root / "city"

            def capture(args, **kwargs):
                self.assertEqual(args[1], views.playtest.CITY)
                (dest / "MS01.png").write_bytes(bytes(8001))

            with (patch.object(views, "verify_source", return_value="a" * 64),
                  patch.object(views.playtest, "game_command", return_value=[Path("game")]) as game,
                  patch.object(views.subprocess, "run", side_effect=capture)):
                views.run("before", poses)
                game.assert_called_once_with(views.stage.LOCAL_PLAYTEST / "Windows")
                self.assertEqual((dest / "build.sha256").read_text().strip(), "a" * 64)
                self.assertEqual((root / "R8i/views.json").read_text(), "{}")
                with self.assertRaises(FileExistsError):
                    views.run("before", poses)
            (views.OUT / "live/geometry").mkdir(parents=True)
            (views.OUT / "live/sites.json").write_text("{}")
            (views.OUT / "live/geometry/manifest.json").write_text("{}")
            with patch.object(views, "cameras", return_value=poses):
                self.assertEqual(views.capture_poses("after", [], "Core"), poses)
