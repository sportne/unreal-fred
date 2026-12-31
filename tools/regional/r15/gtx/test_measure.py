"""Offline checks for the R15 schedules and evidence guards."""

import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

import measure


class TestGTX(unittest.TestCase):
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
