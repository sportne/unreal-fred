import tempfile
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

import metrics
import still


class MatchedTours(unittest.TestCase):
    @patch.object(still.m, "launch")
    def test_stationary_install_and_reuse(self, launch):
        still.main(["abc", "--host", "test"])
        args, kw = launch.call_args
        self.assertFalse(args[5])
        self.assertEqual(args[4], still.schedules(False))
        self.assertIs(kw["prepare"], still.rhi.prepare)
        self.assertEqual(kw["bench"], args[0] / "bench.ps1")
        reuse = ["xyz", "--host", "test", "--replace", "abc"]
        still.main([*reuse, "--static-only"])
        args, kw = launch.call_args
        self.assertTrue(args[5])
        self.assertEqual(list(args[4]), ["static"])
        self.assertNotIn("prepare", kw)
        still.main([*reuse, "--native"])
        args, kw = launch.call_args
        self.assertTrue(kw["native_day"])
        self.assertEqual(args[4], still.schedules(True))

    def test_startup(self):
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / "Cross.log"
            log.write_text("LogLoad: Took 0.935 seconds to LoadMap(/Game/World/Regional/L_RegionalStream)\n"
                           "LogLoad: (Engine Initialization) Total time: 1.48 seconds\n")
            self.assertEqual(metrics.launch_times(log), {"init": 1.48, "city": 0.935})
            log.write_text(log.read_text() * 2)
            with self.assertRaises(ValueError):
                metrics.launch_times(log)

    def test_schedules(self):
        launcher, native = metrics.matched_plans()
        self.assertIsNone(metrics.m.check_travel(launcher))
        self.assertIsNone(metrics.m.check_travel(native, native_day=True))
        self.assertEqual(launcher.keys(), native.keys())
        self.assertEqual(set(launcher), {"citya", "cityb", "outa", "outb", "static"})
        for batch, routes in launcher.items():
            self.assertEqual(len(routes), 1)
            name, = routes
            self.assertIn(name, {"Square", "Outside", "Static"})
            plans = [routes[name], native[batch][name]]
            cuts = []
            for p in plans:
                self.assertNotIn("macros", p)
                cuts.append([cmd for cmd in p["commands"].split(",") if ":BugItGo " in cmd])
                ticks = [int(cmd.split(":")[0]) for cmd in cuts[-1]]
                self.assertEqual(len(ticks), len(metrics.NAMES[batch]))
                for tick, end, (a, b) in zip(ticks, ticks[1:] + [p["frames"]], p["score"], strict=True):
                    self.assertTrue(tick + 60 <= a < b <= end)
            self.assertEqual(cuts[0], cuts[1])
            self.assertEqual(plans[0]["score"], plans[1]["score"])

    def test_flush_and_capture_identity(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "Fast.csv"
            path.write_text("EVENTS,FrameTime\nFlushAsyncLoading##42.0,12\n,89\n"
                            "FlushAsyncLoading##84.0,12\n,55\nEVENTS,FrameTime\n"
                            "[csvid],one,[cpu],ABC,[gpu],DEF\n", encoding="utf8")
            seen, plan = set(), {"score": [[1, 3]]}
            host, events = metrics.evidence(path, plan, seen)
            self.assertEqual(events, {1: 89})
            self.assertEqual(host, {"cpu": "ABC", "gpu": "DEF"})
            with self.assertRaisesRegex(ValueError, "Duplicate"):
                metrics.evidence(path, plan, seen)

    def test_comparison(self):
        sample = dict.fromkeys(metrics.m.score.COLUMNS, 1)
        pooled = metrics.m.score.pool([dict(sample, ms=t) for t in (10, 16.6666, 16.6667, 40)])
        self.assertEqual((pooled["late"], pooled["p95"], pooled["p99"]), (2, 40, 40))
        self.assertAlmostEqual(pooled["fps"], 4000 / 83.3333)
        routes = ["Core", "Square6", "Outside", *metrics.m.TOURS["outa"]]
        totals = {r: {f: pooled[f] for f in metrics.FIELDS} for r in routes}
        run = dict(package="abc", version=["ue", "driver"], label="test", totals=totals,
                   hardware={"cpu": "A", "gpu": "B"}, medianStartup={"init": 1, "city": .5}, confirmedStalls={}, afterFlushMS={})
        paired = {"GTX launcher": run, "GTX native": deepcopy(run)}
        self.assertIn("| Outside | GTX native | 4 | 48.00 |", metrics.compare(paired))
        run["confirmedStalls"] = {"citya/Lafayette": {446: 662.08}}
        run["afterFlushMS"] = {"citya/Lafayette": {446: 662.08, 479: 12.0}}
        self.assertIn("| GTX launcher | citya/Lafayette | 1 | 662.08 | 662.08 | 1 |", metrics.compare(paired))
        for key, value in (("package", "new"), ("version", ["ue", "other"]), ("totals", {})):
            with self.assertRaises(ValueError):
                metrics.compare(dict(paired, **{"GTX native": dict(run, **{key: value})}))


if __name__ == "__main__":
    unittest.main()
