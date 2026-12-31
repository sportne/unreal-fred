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
        self.assertNotIn("Woodland", city[-1])

    def test_gtx_keeps_native_output_and_logs_settings(self):
        native = playtest.launch_args(city=True)
        args = playtest.launch_args(city=True, gtx=True)
        self.assertEqual(args[:-1], native[:-1])
        for flag in ("-d3d11", "-ResX=1920", "-ResY=1080", "-ForceRes", "-NoVSync"):
            self.assertIn(flag, args)
        commands = args[-1].removeprefix("-ExecCmds=").split(",")
        settings = [c for c in commands if " " in c]
        self.assertEqual(commands[:len(settings)], settings)
        expected = dict(c.split(" ", 1) for c in playtest.CITY_COMMANDS)
        self.assertEqual(expected["r.ScreenPercentage"], "100")
        self.assertEqual(expected["r.TSR.History.ScreenPercentage"], "100")
        self.assertEqual(expected["r.AntiAliasingMethod"], "4")
        expected.update({
            "r.ScreenPercentage": "80",
            "r.TSR.History.UpdateQuality": "3",
            "r.TSR.ShadingRejection.Flickering": "0",
            "r.TSR.RejectionAntiAliasingQuality": "2",
            "r.TSR.ReprojectionField": "1",
            "r.TSR.Resurrection": "0",
            "r.Shadow.CSMShadowDepthReuse.Interval": "2",
            "r.Shadow.CSMShadowDepthReuse": "1",
            "r.AmbientOcclusion.Method": "1",
            "r.GTAO.Downsample": "1",
            "fred.Woodland": "1",
        })
        self.assertEqual(settings, [f"{key} {value}" for key, value in expected.items()])
        inherited = [
            "r.TSR.History.R11G11B10",
            "r.Shadow.CSMShadowDepthReuse.SeparateDynamic", "r.Shadow.CSMCaching",
            "r.GTAO.TemporalFilter", "r.GTAO.SpatialFilter", "r.AmbientOcclusion.Compute",
            "wp.Runtime.MaxLoadingStreamingCells",
        ]
        self.assertCountEqual(commands[len(settings):], [*expected, *inherited])
        self.assertEqual(playtest.gtx_commands(), [c for c in commands if not c.startswith("fred.Woodland")])
        self.assertEqual(playtest.launch_args(city=True), native)

    def test_gtx_only_for_city_play(self):
        with patch.object(playtest, "play") as play:
            playtest.main(["play", "--city", "--gtx"])
            play.assert_called_once_with(city=True, gtx=True)
        for args in (["plan", "--city"], ["cook", "--city"], ["play"]):
            with self.subTest(args=args), patch("sys.stderr"), patch.object(playtest, args[0]) as action:
                with self.assertRaises(SystemExit) as caught:
                    playtest.main([*args, "--gtx"])
                self.assertEqual(caught.exception.code, 2)
                action.assert_not_called()
        with self.assertRaises(ValueError):
            playtest.launch_args(gtx=True)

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
            launcher = project.parent / "tools/regional/playtest.py"
            launcher.parent.mkdir(parents=True)
            launcher.write_text("# launch-only change")
            playtest.verify_city(project, "known")
            with self.assertRaises(RuntimeError):
                playtest.verify_city(project, "other")
            with self.assertRaises(RuntimeError):
                playtest.verify_city(root / "trial" / project.name, "known")
            code.write_text("// changed")
            with self.assertRaises(RuntimeError):
                playtest.verify_city(project, "known")
