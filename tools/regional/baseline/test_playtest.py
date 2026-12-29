"""The regional cook also retains the default game and its original launch options."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from tools.regional import playtest


class CityPlaytest(unittest.TestCase):
    def test_two_maps(self):
        with TemporaryDirectory() as tmp, patch.object(playtest.stage, "REPO", Path(tmp).resolve()), \
                patch.object(playtest.stage, "playtest_command", side_effect=lambda p, level: [level]):
            root = playtest.stage.REPO
            project = root / "Fredericksburg.uproject"
            project.touch()
            config = root / playtest.stage.CONFIG
            config.parent.mkdir()
            default = "/Game/MarketSquare/L_MarketSquare_Main"
            config.write_text("GameDefaultMap=" + default + ".L_MarketSquare_Main\n")
            for name in (default, playtest.CITY):
                path = root / "Content" / (name[6:] + ".umap")
                path.parent.mkdir(parents=True)
                if name == playtest.CITY:
                    with self.assertRaises(FileNotFoundError):
                        playtest.plan(project, city=True)
                path.touch()
            self.assertEqual(playtest.plan(project), [default])
            self.assertEqual(playtest.plan(project, city=True), [default + "+" + playtest.CITY])
            config.write_text("GameDefaultMap=" + playtest.CITY + "\n")
            self.assertEqual(playtest.plan(project, city=True), [playtest.CITY])

    def test_map_and_settings_are_opt_in(self):
        default, city = playtest.launch_args(), playtest.launch_args(True)
        self.assertEqual(default[0], city[0])
        self.assertEqual(city[1], playtest.CITY)
        self.assertNotIn(playtest.CITY, default)
        self.assertFalse(any(str(x).startswith("-ExecCmds=") for x in default))
        self.assertIn("-UDPMESSAGING_TRANSPORT_ENABLE=false", city)
        self.assertIn("r.AntiAliasingMethod 4", city[-1])
        self.assertIn("r.Shadow.MaxCSMResolution 1024", city[-1])

    def test_provenance_includes_native_plugin_and_project(self):
        with TemporaryDirectory() as tmp, patch.object(playtest.stage, "LOCAL_PLAYTEST", Path(tmp).resolve()):
            root = playtest.stage.LOCAL_PLAYTEST
            for base in ("trial", "main"):
                project = root / base / "Fredericksburg.uproject"
                for directory in ("Content", "Config", "Plugins/Menu/Source"):
                    (project.parent / directory).mkdir(parents=True)
                project.touch()
                (project.parent / "Plugins/Menu/Menu.uplugin").touch()
                code = project.parent / "Plugins/Menu/Source/Menu.cpp"
                code.touch()
            report = dict(playtest.city_inputs(project), package="known")
            (root / "city.json").write_text(json.dumps(report))
            playtest.verify_city(project, "known")
            with self.assertRaises(RuntimeError):
                playtest.verify_city(project, "other")
            with self.assertRaises(RuntimeError):
                playtest.verify_city(root / "trial" / project.name, "known")
            code.write_text("// changed")
            with self.assertRaises(RuntimeError):
                playtest.verify_city(project, "known")
