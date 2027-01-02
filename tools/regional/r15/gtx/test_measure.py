"""Offline checks for the R15 schedules and evidence guards."""

import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import measure
import rhi


class TestGTX(unittest.TestCase):
    def test_stationary_and_paced_travel(self):
        launcher = rhi.launcher_plans("minimal80", "both")
        for plans in (launcher, measure.schedules(False, 0, r16="day")):
            static = {"outa": plans["outa"], "outb": plans["outb"],
                      "citya": {"Square": plans["citya"]["Square"]}}
            self.assertIsNone(measure.check_travel(static))
        shot = dict(frames=150, commands="20:BugItGo 0 0 0 0 0 0,80:BugItGo 1 2 3 4 5 6",
                    score=[[22, 80], [82, 150]])
        self.assertIsNone(measure.check_travel({"cut": {"Static": shot}}))
        light = dict(shot, commands=shot["commands"] + ",19:Fred.Dev clouds,21:Fred.Ambient 1,80:Fred.Air 5,81:Fred.Shade 3"
                     + ",17:Fred.Dev night,18:Fred.Night 2")
        self.assertIsNone(measure.check_travel({"cut": {"Ambient": light}}))
        for extra in ("22:Fred.Ambient 1", "21:Fred.Ambient 7", "21:Fred.Dev fly", "21:t.MaxFPS 0",
                      "21:Fred.Grade 3", "22:Fred.Grade 2", "21:Fred.Shade 4", "22:Fred.Shade 1",
                      "21:Fred.Air 6", "22:Fred.Air 2", "82:Fred.Dev clouds",
                      "21:Fred.Night 3", "22:Fred.Night 1", "82:Fred.Dev night"):
            with self.assertRaises(ValueError):
                measure.check_travel({"cut": {"Ambient": dict(shot, commands=shot["commands"] + "," + extra)}})
        for span in ([5, 15], [20, 50], [21, 50], [78, 81], [80, 85], [81, 85], [82, 151]):
            with self.assertRaisesRegex(ValueError, "transition"):
                measure.check_travel({"cut": {"Static": dict(shot, score=[span])}})
        for bad in (dict(shot, commands=shot["commands"].replace("80:", "79:")),
                    dict(shot, commands=shot["commands"] + ",60:exec travel.txt"),
                    dict(shot, startup="BugItGo 0 0 0 0 0 0"), dict(shot, macros={"a": "x"})):
            with self.assertRaises(ValueError):
                measure.check_travel({"cut": {"Static": bad}})
        paced = rhi.paced_plan("minimal80", "both")
        for name in ("WilliamWalk", "TerraceWalk"):
            walk = launcher["walka"][name]
            paced["paced"][name] = dict(walk, paced=True, startup=walk["startup"].replace("MaxFPS 0", "MaxFPS 30"))
        self.assertEqual(measure.check_travel(paced), rhi.bench_text())
        with self.assertRaises(ValueError):
            measure.check_travel(paced, native_day=True)
        fast = paced["paced"]["Fast"]
        for bad in (dict(fast, startup=fast["startup"].replace("MaxFPS 30", "MaxFPS 0")),
                    dict(fast, macros={}), dict(fast, commands=fast["commands"] + ",60:t.MaxFPS 0"),
                    dict(fast, timeline="other"), dict(walk, paced=True, commands="20:BugItGo 0 0 0 0 0 0")):
            with self.assertRaises(ValueError):
                measure.check_travel({"paced": {"Fast": bad}})

    def test_cap_independent_of_recipe_generator(self):
        fast = rhi.paced_plan("minimal80", "both")["paced"]["Fast"]
        for mutation in (
            dict(startup=fast["startup"].replace("t.MaxFPS 30", "t.MaxFPS 0")),
            dict(startup=fast["startup"].replace("t.MaxFPS 30,", "")),
            dict(startup=fast["startup"] + ",T.MAXFPS 30"),
            dict(commands=fast["commands"] + ",44:t.MaxFPS 0"),
            dict(macros={"90_0.txt": "DEFER t.MaxFPS 60"}),
        ):
            plans = {"paced": {"Fast": dict(fast, **mutation)}}
            with patch.object(rhi, "paced_plan", return_value=plans), self.assertRaisesRegex(ValueError, "30 Hz"):
                measure.check_travel(plans)

    def test_fast_step_independent_of_recipe_generator(self):
        plans = rhi.paced_plan("minimal80", "both")
        fast = plans["paced"]["Fast"]
        # A vertical offset on a 300 cm horizontal step exceeds the 3D limit.
        fast["timeline"] = fast["timeline"].replace("-119700 6300", "-119700 6301", 1)
        with patch.object(rhi, "paced_plan", return_value=plans), self.assertRaisesRegex(ValueError, "300 cm"):
            measure.check_travel(plans)

    def test_travel_blocked_before_contact(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(measure, "SCRATCH", Path(tmp)), \
                patch.object(measure.subprocess, "check_output") as contact, patch.object(measure.subprocess, "run") as send:
            for plans in (measure.schedules(False), measure.schedules(False, 0, r16="day"),
                          rhi.launcher_plans("minimal80", "both"), rhi.paced_plan("minimal80", "both")):
                with self.assertRaises(ValueError):
                    measure.launch(Path(tmp) / "new", "new", "alias", "missing", plans, True)
            contact.assert_not_called()
            send.assert_not_called()

    def test_cameras_and_intervals(self):
        original = measure.routes.batches()
        for batch, views in measure.TOURS.items():
            original[batch] = {"Outside": measure.holds.tour(views)}
        for focus, count, frames in [(False, 41, 14116), (True, 9, 3328)]:
            for scale in (None, 0, 1):
                plans = measure.schedules(focus, scale)
                self.assertEqual(sum(map(len, plans.values())), count)
                core = outward = 0
                for batch, names in plans.items():
                    for name, plan in names.items():
                        expected = original[batch][name].copy()
                        if scale is not None:
                            prefix = "25:r.Shadow.LODDistanceFactor.CascadeScale,"
                            if scale:
                                prefix = "8:r.Shadow.LODDistanceFactor.CascadeScale 1.0," + prefix
                            expected["commands"] = prefix + expected["commands"]
                        self.assertEqual(plan, expected)
                        n = sum(b - a for a, b in plan["score"])
                        if name == "Outside":
                            outward += n
                        else:
                            core += n
                self.assertEqual((core, outward), (frames, 2160))

    def test_shadow_readback(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "Lafayette.log"
            command = f'{measure.CASCADE} = "1.0"\n'
            query = f'{measure.CASCADE} = "1"     LastSetBy: Console\n'
            path.write_text(command + query)
            measure.check_cascade(path, 1)
            for text in (command, query * 2, query.replace('"1"', '"0"')):
                path.write_text(text)
                with self.assertRaises(ValueError):
                    measure.check_cascade(path, 1)

    def test_changed_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "package_files.json"
            path.write_text('{"file": "digest"}')
            package = hashlib.sha256(b'{"file":"digest"}').hexdigest()
            (root / "inputs.json").write_text(json.dumps({"package": package}))
            measure.verify(root)
            path.write_text('{"file": "replacement"}')
            with self.assertRaises(ValueError):
                measure.verify(root)

    def test_tsr_probe(self):
        probe = measure.schedules(True, 0, True)
        for batch, names in measure.schedules(True, 0).items():
            for name, base in names.items():
                plan = probe[batch][name].copy()
                cmds = plan["commands"].split(",")
                for i, (variable, value) in enumerate(measure.TSR_PROBE.items()):
                    cmds.remove(f"{29+i}:{variable} {value}")
                    cmds.remove(f"{35+i}:{variable}")
                plan["commands"] = ",".join(cmds)
                self.assertEqual(plan, base)

    def test_reference_flush_after_direct_move(self):
        prior = dict(gt=602.8954, calls=3, prim=10)
        row = dict(ms=662.0796, calls=0, prim=0, base=0, depth=0, tsr=0, shadow=0)
        move = "BugItGo -34140 108480 9336 -19.38 -126.79 0"
        event = f"FlushAsyncLoading##2.796599;CsvExecCommand : {move}##3.452595;Cmd: {move}##3.452652"
        log = (
            '[446]LogCsvProfiler: Display: CSVEvent "Cmd: BugItGo -33960 108720 9336 -19.38 -126.79 0" [Frame 445]\n'
            "[446]LogCheatManager: BugItGo to: X=-33960.000 Y=108720.000\n"
            "[446]LogWorldPartition: Streaming performance changed: Slow -> Critical\n"
            "[446]LogStreaming: Display: FlushAsyncLoading(271,263): 12 QueuedPackages, 31 AsyncPackages\n"
            "[446]LogWorldPartition: Streaming performance changed: Critical -> Good\n"
            f'[447]LogCsvProfiler: Display: CSVEvent "CsvExecCommand : {move}" [Frame 446]\n'
            f'[447]LogCsvProfiler: Display: CSVEvent "Cmd: {move}" [Frame 446]\n'
        )
        measure.validate_stall(row, prior, 446, log, reference_events=event, after_move=True)
        for trace, evidence in (
            (log.replace("[Frame 445]", "[Frame 1445]"), event),
            (log.replace("[447]", "[448]"), event), (log.replace("Critical -> Good", ""), event),
            (log.replace("FlushAsyncLoading", "Other"), event),
            (log, event.replace("108480", "108481", 1)), (log, event.replace("108480", "108481")),
        ):
            with self.assertRaises(ValueError):
                measure.validate_stall(row, prior, 446, trace, reference_events=evidence, after_move=True)
        with self.assertRaises(ValueError):
            measure.validate_stall(row, prior, 446, log)

    def test_streaming_stall_guard(self):
        row = dict(ms=149, calls=3, prim=10, base=0, depth=0, tsr=0, shadow=0)
        log = (
            "[ 56]LogWorldPartition: Streaming performance changed: Slow -> Critical\n"
            "[ 56]LogStreaming: Display: FlushAsyncLoading(549): 1 QueuedPackages, 24 AsyncPackages\n"
            "[ 56]LogWorldPartition: Streaming performance changed: Critical -> Good\n"
            '[ 56]LogCsvProfiler: Display: CSVEvent "Cmd: BugItGo -96000 -18900 6300 -5 90 0" [Frame 2055]\n'
        )
        measure.validate_stall(row, row, 2056, log)
        start, flush, recovery, move = log.splitlines(keepends=True)
        later = start + flush + move + move + recovery.replace("[ 56]", "[ 57]") + (
            move.replace("[ 56]", "[ 57]").replace("2055", "2056"))
        measure.validate_stall(row, row, 2056, later)
        event = "FlushAsyncLoading##12.597255;Cmd: BugItGo -96000 -18900 6300 -5 90 0##13.519992"
        deferred = move.replace("[ 56]", "[ 57]").replace("Cmd: BugItGo", "Cmd: DEFER BugItGo")
        split = later.replace("[ 57]LogWorldPartition", deferred + "[ 57]LogWorldPartition")
        prior = dict(row, gt=864, calls=2, prim=4)
        spike = dict(row, ms=928.5059, calls=0, prim=0)
        for prev, cur in (((2, 4), (0, 0)), ((0, 0), (2, 4)), ((3, 6), (0, 0)),
                          ((3, 6), (3, 6)), ((3, 8), (3, 6)), ((4, 8), (2, 4)),
                          ((0, 0), (3, 8)), ((0, 0), (6, 18)), ((6, 20), (3, 10))):
            measure.validate_stall(dict(spike, calls=cur[0], prim=cur[1]),
                                   dict(prior, calls=prev[0], prim=prev[1]), 2056, split,
                                   reference_events=event)
        with self.assertRaises(ValueError):
            measure.validate_stall(spike, prior, 2056, log)
        for calls, prim in ((0, 0), (0, 4), (1, 2), (2.5, 6), (2, 10), (6, 10),
                            (6, 19), (6, 22), (7, 14), (None, 4), (2, None)):
            with self.assertRaises(ValueError):
                measure.validate_stall(spike, dict(prior, calls=calls, prim=prim), 2056, log,
                                       reference_events=event)
        active = dict(spike, calls=1200, prim=45000, tsr=1, base=2, shadow=1, depth=3)
        measure.validate_resumed(active, prior, 2056, split, event, reference=True)
        with self.assertRaises(ValueError):
            measure.validate_resumed(active, prior, 2056, log, event)
        for current, before, trace, evidence in (
            (spike, prior, log, ""), (spike, prior, log, event.replace("13.519992", "12.600000")),
            (spike, prior, log, event.replace("-18900", "-18000")),
            (spike, prior, split.replace("DEFER ", ""), event),
            (spike, prior, split.replace("Critical -> Good", "Critical -> Slow"), event),
            (dict(spike, base=1), prior, log, event), (spike, dict(prior, gt=4), log, event),
            (spike, dict(prior, prim=5), log, event), (dict(spike, ms=7), prior, log, event),
        ):
            with self.assertRaises(ValueError):
                measure.validate_stall(current, before, 2056, trace, reference_events=evidence)
        for bad in (later.replace("2056", "1056"), later.replace("[ 57]", "[ 58]"),
                    later.replace("Critical -> Good", "Critical -> Slow")):
            with self.assertRaises(ValueError):
                measure.validate_stall(row, row, 2056, bad)
        idle = dict(row, calls=0, prim=0)
        measure.validate_stall(idle, row, 2056, log)
        measure.validate_stall(row, idle, 2056, log)
        resumed = dict(row, calls=9232, prim=20037998, base=7.81, depth=4.17, tsr=6.20, shadow=1.59)
        before = dict(idle, gt=406)
        event = "FlushAsyncLoading##29.799091;Cmd: BugItGo"
        measure.validate_resumed(resumed, before, 2056, log, event)
        for bad_row, bad_before, bad_log, bad_event in (
            (dict(resumed, tsr=0), before, log, event), (resumed, dict(before, calls=1), log, event),
            (resumed, dict(before, gt=4), log, event), (resumed, before, log.replace("2055", "1055"), event),
            (resumed, before, log, event.replace("FlushAsyncLoading", "CancelledFlushAsyncLoading")),
        ):
            with self.assertRaises(ValueError):
                measure.validate_resumed(bad_row, bad_before, 2056, bad_log, bad_event)
        with self.assertRaises(ValueError):
            measure.validate_stall(idle, idle, 2056, log)
        measure.validate_stall(row, dict(row, calls=6, prim=20), 2056, log)
        with self.assertRaises(ValueError):
            measure.validate_stall(row, dict(row, calls=6, prim=19), 2056, log)
        measure.validate_stall(dict(row, calls=6, prim=20), dict(row, calls=0, prim=0), 2056, log)
        with self.assertRaises(ValueError):
            measure.validate_stall(dict(row, calls=6, prim=20), row, 2056, log)
        for invalid in (dict(row, base=1), dict(row, ms=12), dict(row, prim=500),
                        {k: v for k, v in row.items() if k != "tsr"}):
            with self.assertRaises(ValueError):
                measure.validate_stall(invalid, row, 2056, log)
        for invalid in (log.replace("2055", "1055"), log.replace("FlushAsyncLoading", ""),
                        log.replace("FlushAsyncLoading(", "FlushAsyncLoadingCancelled("),
                        log.replace('Display: CSVEvent "Cmd: BugItGo -96000 -18900 6300 -5 90 0"',
                                    "Warning: Missing data"),
                        log.replace("Critical", "Good"), log.replace("56]", "55]")):
            with self.assertRaises(ValueError):
                measure.validate_stall(row, row, 2056, invalid)

    def test_repeat_streaming_limit(self):
        base = measure.schedules(False, 0)["flight"]["Fast"]
        for cells in (None, 4, 8, 12):
            plans = measure.schedules(False, 0, repeat_flight=True, stream=cells)
            extra = (f"10:{measure.STREAM} {cells}," if cells else "") + f"26:{measure.STREAM},"
            self.assertEqual(plans, {"flight": {"Fast": dict(base, commands=extra + base["commands"])}})

    def test_paired_night(self):
        day = measure.schedules(False, 0, r16="day")
        on = measure.schedules(False, 0, r16="on")
        off = measure.schedules(False, 0, r16="off")
        self.assertEqual(sum(map(len, on.values())), 5)
        for batch, names in on.items():
            for name, plan in names.items():
                control = off[batch][name]
                commands = plan["commands"].replace("Fred.Lighting.Pools 1", "Fred.Lighting.Pools 0")
                self.assertEqual(control, dict(plan, commands=commands))
                self.assertTrue(commands.endswith(day[batch][name]["commands"]))
                self.assertIn("26:wp.Runtime.MaxLoadingStreamingCells,", commands)
                self.assertEqual(plan["score"], day[batch][name]["score"])
                for a, _ in plan["score"]:
                    self.assertIn(f"{a-12}:Fred.Lighting.Status,", commands)

    def test_night_readback(self):
        text = (
            "LogFredDev: Display: action=night map=L_RegionalStream day=280.00 playing=0 weather=1\n"
            'CSVEvent "CsvExecCommand : Fred.Lighting.Status" [Frame 223]\n'
            "LogFredLighting: Display: status sky=1 solarZ=-0.8660 factor=1 pools=1 "
            "active=7 pending=0 fixtures=23\n"
        )
        plan = {"score": [[235, 475]]}
        self.assertEqual(measure.night.verify(text, plan, "on")[0]["active"], 7)
        for bad in (text, text.replace("pools=1", "pools=0")):
            with self.assertRaises(ValueError):
                measure.night.verify(bad, plan, "off")
        for before, after in (("280", "40"), ("223", "222"), ("active=7", "active=9")):
            with self.assertRaises(ValueError):
                measure.night.verify(text.replace(before, after), plan, "on")

        with tempfile.TemporaryDirectory() as tmp:
            plan = {"score": [[235, 236]]}
            (Path(tmp) / "Square.log").write_text(text)
            rows = [{} for _ in range(236)]
            fake = SimpleNamespace(OUT=Path(tmp), OPTIONAL=set(), read=lambda *args: (rows, 0, ()))
            with self.assertRaises(ValueError):
                measure.night.read(fake, "", "Square", plan, set(), "on")
            rows[235]["shadow"] = 0.0
            measure.night.read(fake, "", "Square", plan, set(), "on")
            self.assertEqual(fake.OPTIONAL, set())


if __name__ == "__main__":
    unittest.main()
