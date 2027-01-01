"""Offline checks for isolated renderer screens and provenance."""

import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import renderer as s
import rhi


class RendererChecks(unittest.TestCase):
    def test_leg_speed_excludes_turns_and_catches_fast_return(self):
        plan = rhi.paced_plan("minimal80", "both")["paced"]["Fast"]
        sample = dict.fromkeys(s.m.score.COLUMNS, 1)
        data = [dict(sample, prim=1, ms=1000 / 30) for _ in range(plan["frames"])]
        a = plan["sections"][0][0]
        data[a + 800]["ms"] = 500  # Stationary turn
        for row in data[a:a + 800]:
            row["ms"] = 40
        for row in data[a + 814:a + 1614]:
            row["ms"] = 30
        first, second = rhi.lap_times(data, plan)
        self.assertEqual(first["legMPS"], [75, 100])
        self.assertLess(first["movingMPS"], 90)
        self.assertEqual(first["worst"], 500)
        for speed in second["legMPS"]:
            self.assertAlmostEqual(speed, 90)

    def test_reference_readers_are_isolated(self):
        for reference in (False, True, False):
            expected = "NVIDIA GeForce RTX 4090" if reference else "NVIDIA GeForce GTX 1650 SUPER"
            self.assertEqual(s.m.capture_reader(reference).SETTINGS["gpu"], expected)
            reader = rhi.reader_for("D3D11", "SM5", "minimal80", True, reference_4090=reference)
            self.assertEqual(reader.SETTINGS["gpu"], expected)
            self.assertEqual(s.m.score.SETTINGS["gpu"], "NVIDIA GeForce GTX 1650 SUPER")

    def test_host_gates_and_native_reuse(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(s.m, "SCRATCH", Path(tmp)), \
                patch.object(s.m.subprocess, "check_output") as remote, patch.object(s.m.subprocess, "run") as run:
            old = Path(tmp) / "old"
            old.mkdir()
            package = hashlib.sha256(b"{}").hexdigest()
            (old / "inputs.json").write_text(json.dumps({"package": package}))
            (old / "package_files.json").write_bytes(b"{}")
            runner = rhi.bench_text().encode("ascii")
            (old / "bench.ps1").write_bytes(runner)
            for reference, host, other in ((False, "JACK-PC-10-2022", "JACK-PC-02-2024"),
                                           (True, "JACK-PC-02-2024", "JACK-PC-10-2022")):
                folder = Path(tmp) / ("ref" if reference else "gtx")
                args = (folder, folder.name, "alias", "old", {"citya": {}}, True)
                remote.return_value = other
                remote.side_effect = None
                run.reset_mock()
                with self.assertRaisesRegex(ValueError, "Wrong test host"):
                    s.m.launch(*args, reference_4090=reference, native_day=True)
                run.assert_not_called()
                remote.side_effect = [host, "Ready"]
                s.m.launch(*args, reference_4090=reference, native_day=True)
                check = remote.call_args.kwargs["input"].rstrip().splitlines()[-1]
                self.assertIn("-RunnerHash " + hashlib.sha256(runner).hexdigest(), check)
                self.assertEqual("-Reference4090" in check, reference)
                transfer, batch, fetch = [call.args[0] for call in run.call_args_list]
                self.assertEqual(transfer[-2:], [folder / (folder.name + "citya.json"), "alias:FredPlaytest/"])
                self.assertIn("-NativeDay", batch[-1])
                self.assertEqual("-Reference4090" in batch[-1], reference)
                self.assertEqual(fetch[-1], folder)
                self.assertEqual((folder / "bench.ps1").read_bytes(), runner)

    def test_two_thirds_readback(self):
        lines = [
            "LogRHI: RHI D3D12 with Feature Level SM6 is supported and will be used.",
            'LogCsvProfiler: Display: Metadata set : rhiname="D3D12"',
            'LogCsvProfiler: Display: Metadata set : rhifeaturelevel="SM6"',
            'LogCsvProfiler: Display: Metadata set : shaderplatform="PCD3D_SM6"',
        ]
        values = {s.distance.OCCLUSION: 0, "r.CullInstances": 1,
                  s.distance.GPU_LOD: 1, **s.settings("epic")}
        lines.extend(f'{k} = "{v}" LastSetBy: Console' for k, v in values.items())
        lines.append('r.ScreenPercentage = "66.666" LastSetBy: Console')
        log = "\n".join(lines)
        s.check(log, "twothirds", "D3D12", "SM6")
        for replacement in ("66.665", "NaN", "83"):
            with self.assertRaises(ValueError):
                s.check(log.replace("66.666", replacement), "twothirds", "D3D12", "SM6")
        with self.assertRaises(ValueError):
            s.check(log.replace("PCD3D_SM6", "PCD3D_SM5"), "twothirds", "D3D12", "SM6")

    def test_timing_and_settings(self):
        for profile in (*s.PROFILES, *s.SCALED):
            p = s.plans([profile])
            for route in p.values():
                ids = [int(cmd.split(":")[0]) for cmd in route["commands"].split(",")]
                self.assertEqual(len(ids), len(set(ids)))
                self.assertLess(len(route["commands"]), 14000)
            self.assertEqual(p["run00Lafayette"]["score"], [[243, 463]])
            self.assertEqual(p["run00Square"]["score"][-1], [1484, 1604])
            self.assertEqual(s.settings(profile)["r.TSR.History.ScreenPercentage"], 100)
            self.assertEqual(s.settings(profile)["r.AntiAliasingMethod"], 4)
            percent = {"scaled83": 83, "medium83": 83, "twothirds": 66.667, "scaled75": 75,
                       "scaled80": 80, "medium75": 75, "medium80": 80, "noflicker80": 80,
                       "minimal80": 80}.get(profile, 100)
            self.assertEqual(s.settings(profile)["r.ScreenPercentage"], percent)

    def test_rejection_isolation(self):
        profiles = [s.settings(name) for name in ("scaled80", "noflicker80", "minimal80")]
        for left, right, key in zip(profiles, profiles[1:],
                                     ("r.TSR.ShadingRejection.Flickering", "r.TSR.Resurrection")):
            self.assertEqual([k for k in left if left[k] != right[k]], [key])
            self.assertEqual(right[key], 0)

    def test_elapsed_tails_include_all_samples(self):
        times = [10, 14.5, 17, 33, 33.1, 50, 100, 101]
        rows = [dict.fromkeys([*s.m.score.COLUMNS, "prim"], 1) for _ in times]
        for row, ms in zip(rows, times):
            row["ms"] = ms
        output = s.metrics(rows)
        self.assertEqual(output["70fps"]["frames"], 7)
        self.assertEqual(output["60fps"]["frames"], 6)
        self.assertEqual(output["33ms"]["frames"], 4)
        self.assertEqual(output["50ms"]["frames"], 2)
        self.assertEqual(output["100ms"]["frames"], 1)
        self.assertAlmostEqual(output["50ms"]["elapsedPercent"], 20100 / sum(times))
        self.assertAlmostEqual(output["fps"], 8000 / sum(times))

    def test_trunk_pair(self):
        pair = rhi.range_pair("dx12sm6")
        base = pair["default"]["Fast"]
        wide = pair["wide"]["Fast"]
        self.assertEqual(wide, dict(base, commands=f"9:{s.m.TRUNK}," + base["commands"]))
        self.assertEqual(base["score"], [[1721, 3349]])
        self.assertLess(len(wide["commands"]), 14000)
        self.assertNotIn("r.ScreenPercentage 83", base["commands"])

    def test_full_day_keeps_cameras(self):
        base = s.m.schedules(False, 0, r16="day")
        plans = rhi.day_plans("dx12sm6", "medium83", True)
        totals = [0, 0]
        for batch, routes in plans.items():
            for key, plan in routes.items():
                expected = base[batch][key]
                self.assertEqual(plan["score"], expected["score"])
                self.assertEqual(plan["frames"], expected["frames"])
                self.assertIn(expected["commands"], plan["commands"])
                self.assertLess(len(plan["commands"]), 15290)
                totals[batch in s.m.TOURS] += sum(b-a for a, b in plan["score"])
        self.assertEqual(totals, [14116, 2160])

    def test_launcher_assignments_and_paths(self):
        import playtest
        assignments = dict(rhi.CVARS)
        for key in ("r.ShadowQuality", "r.VSync", "r.GPUCsvStatsEnabled", "t.IdleWhenNotForeground"):
            del assignments[key]
        assignments.update(s.settings("noflicker80"))
        del assignments["r.TSR.History.R11G11B10"], assignments["r.TSR.Resurrection"]
        assignments.update(list(s.effect_settings("both").items())[:4])
        assignments["fred.Woodland"] = 1
        args = [*playtest.launch_args(city=True, gtx=True)[:-1],
                "-ExecCmds=" + ",".join(f"{k} {v}" for k, v in assignments.items())]
        with patch.object(playtest, "launch_args", return_value=args):
            day = rhi.launcher_plans("noflicker80", "both")
            paced = rhi.paced_plan("noflicker80", "both")["paced"]["Fast"]
            fast = day["flight"]["Fast"]
            self.assertEqual(paced, dict(fast, score=fast["sections"], paced=True,
                                        startup=fast["startup"].replace("t.MaxFPS 0", "t.MaxFPS 30")))
            with self.assertRaises(ValueError):
                rhi.launcher_plans("scaled80", "both")
        for batch, routes in s.m.schedules(False, 0, r16="day").items():
            for name, plan in routes.items():
                target = day[batch][name]
                self.assertEqual(target["score"], plan["score"])
                self.assertEqual(target["startup"], args[-1][10:])
                self.assertLess(len(target["commands"]) + len(target["startup"]), 15500)
                self.assertNotIn("r.ScreenPercentage 100", target["commands"])
                for cmd in plan["commands"].split(","):
                    if int(cmd.split(":")[0]) >= 28:
                        self.assertIn(cmd, target["commands"])

    def test_current_gtx_launcher(self):
        import playtest
        flags = playtest.launch_args(city=True, gtx=True)
        commands = flags[-1].removeprefix("-ExecCmds=").split(",")
        assigned = [c for c in commands if " " in c]
        self.assertIn("r.ScreenPercentage 80", assigned)
        self.assertIn("r.TSR.Resurrection 0", assigned)
        self.assertIn("r.TSR.ShadingRejection.Flickering 0", assigned)
        self.assertIn("t.MaxFPS 0", assigned)
        self.assertEqual(assigned[-1], "fred.Woodland 1")
        day = rhi.launcher_plans("minimal80", "both")
        self.assertEqual(sum(map(len, day.values())), 41)
        for routes in day.values():
            for p in routes.values():
                self.assertEqual(p["startup"].split(","), assigned)
                queries = p["commands"] + "\n".join(p.get("macros", {}).values())
                self.assertEqual(queries.count("Fred.Woodland.Status"), 1)
                self.assertNotIn("paced", p)
                self.assertNotIn("OverrideRuntimeLoadingRange", p["commands"])
                self.assertLess(len(p["commands"]) + len(p["startup"]), 15500)
        diagnostic = rhi.paced_plan("minimal80", "both")["paced"]["Fast"]
        self.assertEqual(diagnostic["startup"], ",".join(assigned).replace("t.MaxFPS 0", "t.MaxFPS 30"))
        self.assertEqual(diagnostic["commands"], day["flight"]["Fast"]["commands"])

    def test_woodland_status(self):
        ok = "LogFredWoodland: Display: status enabled=1 ok=1 components=1597\n"
        rhi.check_woodland(ok)
        for text in ("", ok * 2, ok.replace("ok=1", "ok=0"), ok.replace("enabled=1", "enabled=0")):
            with self.assertRaises(ValueError):
                rhi.check_woodland(text)

    def test_untimed_profile(self):
        for driver in rhi.TARGETS:
            recipes = rhi.plans(driver)
            for name, plan in recipes.items():
                self.assertEqual(name == "warm", "ProfileGPU" in plan["commands"])
                self.assertEqual(name == "warm", not plan["score"])
                self.assertEqual(driver, plan["driver"])
            self.assertIn("r.ProfileGPU.ShowUI 0", recipes["warm"]["commands"])

    def test_effects(self):
        recipes = rhi.plans("dx12sm6", ["scaled83"] * 4, s.EFFECTS)
        for i, mode in enumerate(s.EFFECTS):
            p = recipes[f"run{i:02}Lafayette"]
            ids = [int(cmd.split(":")[0]) for cmd in p["commands"].split(",")]
            self.assertEqual(len(ids), len(set(ids)))
            self.assertEqual(p["effects"], mode)
            log = "\n".join(f'{k} = "{v}" LastSetBy: Console'
                            for k, v in s.effect_settings(mode).items())
            s.check_effects(log, mode)
            with self.assertRaises(ValueError):
                s.check_effects(log.replace("r.GTAO.SpatialFilter", "r.Invalid"), mode)

    def test_isolation(self):
        original = s.m.score.SETTINGS.copy()
        for r, level in rhi.TARGETS.values():
            reader = rhi.reader_for(r, level)
            self.assertEqual(reader.SETTINGS["rhifeaturelevel"], level)
            self.assertEqual(reader.SETTINGS["rhiname"], r)
            self.assertEqual(s.m.score.SETTINGS, original)
            self.assertIsNot(s.m.score.check_log, reader.check_log)
        self.assertIn("Unrecognized explicit renderer", rhi.bench_text())
        self.assertIn("'-d3d11','-windowed'", s.m.BENCH.read_text(encoding="ascii"))
        with self.assertRaises(ValueError):
            s.check("LogRHI: RHI D3D11 with Feature Level SM5 is supported and will be used.",
                    "epic", "D3D12", "SM6")


if __name__ == "__main__":
    unittest.main()
