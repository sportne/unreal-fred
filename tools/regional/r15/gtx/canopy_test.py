"""Offline checks for the GTX canopy schedule and evidence guards."""

import unittest

import canopy as c


class TestCanopy(unittest.TestCase):
    def test_day_matches_launcher(self):
        day = c.rhi.launcher_plans(c.PROFILE, c.EFFECT, woodland=False)
        self.assertNotIn("Woodland", str(day))
        self.assertEqual(c.plans("day", ["original"]), day)
        self.assertEqual(sum(map(len, day.values())), 41)
        for mode in c.CANOPY:
            trial = c.plans("day", [mode])
            for batch, routes in day.items():
                for name, base in routes.items():
                    p = trial[batch][name]
                    tick = p["frames"] - 5
                    added = f",60:Fred.Canopy {mode},{tick}:Fred.Canopy.Status"
                    self.assertEqual(p, dict(base, commands=base["commands"] + added))
                    self.assertLess(len(p["startup"]) + len(p["commands"]), 15500)
                    self.assertLess(60, min(a for a, _ in p["score"]))
                    self.assertGreater(tick, max(b for _, b in p["score"]))
                    self.assertFalse(any(cmd.startswith(("60:", f"{tick}:")) for cmd in base["commands"].split(",")))

    def test_scope(self):
        for mode in c.CANOPY:
            capped = 7 if mode == "cut" else 0
            hidden = 7 if mode == "off" else 5 if mode in ("groves", "batched") else 0
            fields = f"mode={mode} components=7 instances=337813 capped={capped} hidden={hidden} setupMS=17.25"
            text = (f'CSVEvent "CsvExecCommand : Fred.Canopy {mode}" [Frame 60]\n'
                    f'LogFredCanopy: Display: applied {fields}\n'
                    'CSVEvent "CsvExecCommand : Fred.Canopy.Status" [Frame 484]\n'
                    f'LogFredCanopy: Display: status {fields}\n')
            if mode in c.GROVES:
                text += ('LogFredCanopy: Display: groves meters=450 overlap_cm=1200 max_offset_cm=852.4 '
                         'interior=500 pairs=100 singles=337613 far=337713 hidden=5 created=11 '
                         f'pair_area_ratio=0.86754 setup_ms=11.0 batched={int(mode=="batched")} '
                         f'proxy_batches={2 if mode=="batched" else 5}\n')
                for a, b in (("450", "250"), ("1200", "900"), ("852.4", "1170.0"), ("337713", "337613"),
                             ("pairs=100", "pairs=101"), ("created=11", "created=5"),
                             ("proxy_batches=", "proxy_batches=9"), ("batched=", "batched=9")):
                    with self.subTest(field=a), self.assertRaises(ValueError):
                        c.canopy_evidence(text.replace(a, b), mode, 489)
            self.assertEqual(c.canopy_evidence(text, mode, 489)["mode"], mode)
            for a, b in (("337813", "337812"), ("[Frame 60]", "[Frame 61]"),
                         ("status", "applied"), ("hidden=", "hidden=9"), ("17.25", "nan")):
                with self.assertRaises(ValueError):
                    c.canopy_evidence(text.replace(a, b), mode, 489)
            with self.assertRaises(ValueError):
                c.canopy_evidence(text.replace("17.25", "11.25", 1), mode, 489)

    def test_screen(self):
        original = c.plans("short", ["original"])["screen"]
        self.assertEqual(sum(b-a for p in original.values() for a, b in p["score"]), 1260)
        self.assertEqual(len(c.SQUARE), len(original["Square"]["score"]))
        for mode in ("reuse3", "reuse4"):
            trial = c.plans("short", [mode])["screen"]
            for name, p in original.items():
                change = f",60:{c.INTERVAL} {mode[-1]},69:{c.INTERVAL}"
                self.assertEqual(trial[name], dict(p, commands=p["commands"] + change))

    def test_diagnostics(self):
        original = c.plans("short", ["original"])["screen"]["Lafayette"]
        for suite in ("moving", "fixed"):
            plans = c.plans(suite, ["control", "roads+terrain"])["probe"]
            for p in plans.values():
                self.assertEqual(p["startup"], original["startup"])
                self.assertNotIn("Fred.Canopy", p["commands"])
                if suite == "moving":
                    self.assertEqual(p["score"], original["score"])
                    self.assertTrue(p["commands"].startswith(original["commands"]))
                else:
                    self.assertEqual(p["score"], [[234, 334], [554, 654], [874, 974]])
        with self.assertRaises(ValueError):
            c.plans("moving", ["ground"])
        with self.assertRaises(ValueError):
            c.plans("day", ["roads"])
        long = c.plans("moving", ["trees1", "trees500", "trees1000"])["probe"]
        for plan, meters in zip(long.values(), (1, 500, 1000), strict=True):
            self.assertIn(f"60:Fred.Distance trees {meters},", plan["commands"])

    def test_pass_means_include_zeroes_and_coverage(self):
        row = dict.fromkeys(("ms", "gpu", "gt", "rt", "base", "depth", "tsr", "calls", "prim", "ram"), 1)
        result = c.metrics([dict(row, shadow=0), dict(row, shadow=2, MotionBlur=0.3)])
        self.assertEqual(result["means"]["shadow"], dict(samples=2, ms=1))
        self.assertEqual(result["means"]["MotionBlur"], dict(samples=1, ms=0.3))
        self.assertEqual(result["means"]["Postprocessing"], dict(samples=0, ms=None))
        self.assertEqual(result["means"]["RenderVelocities"], dict(samples=0, ms=None))
        self.assertEqual(result["velocityCalls"], dict(samples=0, average=None, peak=None))

    def test_velocity_bracket(self):
        modes = [*c.NO_VELOCITY, "directional", "sprite", "control"]
        bracket = c.plans("approach", modes)["approach"]
        for mode, p in zip(modes, bracket.values(), strict=True):
            self.assertEqual(p, c.plans("inspect", [mode])["screen"]["Lafayette"])
            self.assertIn("40:r.VelocityOutputPass,41:r.EarlyZPass", p["commands"])
            self.assertEqual(f"38:{c.VELOCITY} 0,69:{c.VELOCITY}" in p["commands"], mode in c.NO_VELOCITY)
            self.assertIn(f"60:Fred.Canopy {mode.removesuffix('NoVel')},", p["commands"])

    def test_resolution_probe(self):
        jobs = c.plans("pixel", [*c.PIXEL, *reversed(c.PIXEL)])["probe"]
        self.assertEqual(len(jobs), 8)
        for mode, p in zip(c.PIXEL, list(jobs.values())[:4], strict=True):
            self.assertEqual(p["frames"], 364)
            self.assertEqual(p["score"], [[234, 334]])
            self.assertEqual(p["commands"].count("Fred.Distance.Status"), 2)
            self.assertEqual(p["commands"].count("BugItGo"), 1)
            self.assertEqual("60:r.ScreenPercentage 60" in p["commands"], mode.endswith("60"))
        with self.assertRaises(ValueError):
            c.plans("fixed", ["control60"])
        text = ('r.ScreenPercentage = "80" LastSetBy: Console\n'
                'CSVEvent "Cmd: r.ScreenPercentage 60" [Frame 60]\n'
                'CSVEvent "Cmd: r.ScreenPercentage" [Frame 69]\n'
                'r.ScreenPercentage = "60" LastSetBy: Console\n')
        clean = c.startup_only(text, "r.ScreenPercentage", "80", "60")
        self.assertEqual(clean.count("LastSetBy:"), 1)
        for a, b in (("69", "68"), ('"60"', '"80"'), ('"80"', '"75"')):
            with self.assertRaises(ValueError):
                c.startup_only(text.replace(a, b), "r.ScreenPercentage", "80", "60")

    def test_moving_glide(self):
        base = c.plans("day", ["original"])["first"]["Glide"]
        for p in c.plans("glide", ["control", "trees", "roads+terrain"])["probe"].values():
            self.assertEqual(p["score"], [[131, 491]])
            self.assertEqual(p, dict(base, commands=p["commands"]))
            self.assertTrue(p["commands"].startswith(base["commands"]))
            self.assertEqual([cmd.split(":")[0] for cmd in p["commands"].split(",") if ":Fred.Distance" in cmd],
                             ["60", "116", "497"])
            self.assertLess(len(p["commands"]) + len(p["startup"]), 15500)

    def test_double_idle_requires_confirmed_flush(self):
        row = dict(ms=321, calls=0, prim=0, depth=0, tsr=0, shadow=0, base=0)
        previous = dict(calls=0, prim=0, gt=251)
        log = ('[256]LogWorldPartition: Streaming performance changed: Slow -> Critical\n'
               '[256]LogStreaming: Display: FlushAsyncLoading(549): 1 QueuedPackages, 24 AsyncPackages\n'
               '[256]LogWorldPartition: Streaming performance changed: Critical -> Good\n'
               '[256]LogCsvProfiler: Display: CSVEvent "Cmd: BugItGo -96000 41100 6300 -5 90 0" [Frame 2255]\n')
        c.check_idle(row, previous, 2256, log, {2256})
        for current, before, text, ticks in (
                (row, previous, log, {2255}),
                (row, previous, log.replace("2255", "1255"), {2256}),
                (row, previous, log.replace("FlushAsyncLoading", "CancelledFlushAsyncLoading"), {2256}),
                (dict(row, ms=12), previous, log, {2256}),
                (dict(row, shadow=None), previous, log, {2256}),
                (row, dict(previous, gt=1), log, {2256})):
            with self.assertRaises(ValueError):
                c.check_idle(current, before, 2256, text, ticks)


if __name__ == "__main__":
    unittest.main()
