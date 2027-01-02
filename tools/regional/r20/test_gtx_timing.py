"""Offline validation of the paired, real-time GTX schedule."""

import math
import unittest

import gtx_timing as timing


class TimingTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = timing.plan("LOCAL")

    def test_profile_and_pairs(self):
        p = self.p
        self.assertTrue(p["paced"])
        self.assertEqual((p["width"], p["height"], p["flags"]), (1920, 1080, ["-d3d11", "-sm5"]))
        self.assertLess(len(p["compact"])+len(p["startup"]), 15500)
        for cmd in ("r.ScreenPercentage 80", "r.AntiAliasingMethod 4", "fred.Woodland 1",
                    "t.MaxFPS 60", "csvprofile STARTFILE=fxh20p"):
            self.assertIn(cmd, p["startup"].split(","))
        self.assertNotRegex(p["commands"], r"(?i)shot|profilegpu|t\.maxfps |fred\.dev clear")
        commands = {int(t): cmd for t, cmd in (s.split(":") for s in p["commands"].split(","))}
        self.assertEqual(commands[12], "t.MaxFPS")
        self.assertEqual([w["site"] for w in p["windows"]], ["Caroline", "William"]*2 + ["Caroline"]*2)
        self.assertEqual(len(p["score"]), 6)
        for w, (a, b) in zip(p["windows"], p["score"], strict=True):
            self.assertEqual(b-a, 120)
            self.assertEqual(commands[a-261], "BugItGo "+w["start"])
            self.assertEqual(commands[a-21], "Fred.Dev status")
            self.assertEqual(commands[a-20], "Fred.Lighting.Status")
            self.assertEqual([w["start"], *w["poses"]], timing.route.ROUTES[w["site"]][15:136])
            previous = [v for t, v in commands.items() if t < a and v.startswith(("Fred.Dev ", "Fred.Rain "))
                        and v != "Fred.Dev status"]
            rain = "soaked" if w["weather"] == "rain" else "dry"
            self.assertEqual(previous[-3:], ["Fred.Dev "+w["clock"], "Fred.Dev overcast", "Fred.Rain "+rain])

    def test_bad_limiter(self):
        with self.assertRaisesRegex(ValueError, "fixed-step"):
            timing.check_profile("-usefixedtimestep -fps=60", "", "")
        for read in ("", 't.MaxFPS = "0" LastSetBy: Console', 't.MaxFPS = "60" LastSetBy: Console\n'*2):
            with self.assertRaisesRegex(ValueError, "limiter"):
                timing.check_profile(read, "", "")

    def test_macro_and_camera_evidence(self):
        p = self.p
        headers = ["EVENTS"]+["View/"+kind+axis for kind in ("Pos", "Forward", "Up") for axis in "XYZ"]
        log = ('LogCsvProfiler: Display: CSVEvent "Cmd: FOV 78" [Frame 28]\n'
               'LogCsvProfiler: Display: CSVEvent "Cmd: Ghost" [Frame 33]\n')
        rows = [[""]+[0]*9 for _ in range(p["frames"])]
        moves = {}
        for entry in p["compact"].split(","):
            t, key = entry.split(":exec ")
            rows[int(t)-1][0] = f"CsvExecCommand : exec {key}##1.0"
            cmd, = p["scripts"][key]
            if cmd.startswith("BugItGo "):
                moves[int(t)] = cmd.split()[1:]
        for i in range(min(moves), len(rows)):
            if i in moves:
                x, y, z, pitch, yaw, _ = map(float, moves[i])
                a, b = math.radians(pitch), math.radians(yaw)
                forward = [math.cos(a)*math.cos(b), math.cos(a)*math.sin(b), math.sin(a)]
                up = [-math.sin(a)*math.cos(b), -math.sin(a)*math.sin(b), math.cos(a)]
            rows[i][1:] = [x, y, z+64, *forward, *up]
        camera = timing.check_cameras(rows, headers, p, log)
        self.assertAlmostEqual(camera["DuskDryWilliam"]["horizontalM"], 3, places=4)
        self.assertAlmostEqual(camera["NightRainCaroline"]["horizontalM"], 9, places=4)
        index = p["score"][1][0]
        rows[index][1:] = rows[index-1][1:]  # Missing 2.5 cm William step.
        with self.assertRaisesRegex(ValueError, "camera mismatch"):
            timing.check_cameras(rows, headers, p, log)
        rows[index][0] = ""
        with self.assertRaisesRegex(ValueError, "Missing exec"):
            timing.check_cameras(rows, headers, p, log)

    def test_keep_slow_frames(self):
        data = [dict(ms=1000/60, gt=3, rt=2, gpu=10) for _ in range(self.p["frames"])]
        camera = {w["name"]: dict(horizontalM=9 if w["site"] == "Caroline" else 3) for w in self.p["windows"]}
        a, b = self.p["score"][0]
        data[a-1]["ms"] = data[b]["ms"] = 1000
        data[b-1].update(ms=50, adds=2)
        results = timing.summarize(data, self.p, camera)
        self.assertEqual(results["All"]["frames"], 720)
        self.assertEqual(results["Rain"]["frames"], 360)
        self.assertEqual(results["Rain"]["over20"], 0)
        self.assertEqual(results["Dry"]["over20"], 1)
        self.assertEqual(results["Dry"]["worst"], 50)
        self.assertEqual(results["Dry"]["adds"], 2)
        self.assertAlmostEqual(camera["DuskDryCaroline"]["elapsedMPS"], 9000/(119*1000/60+50))
        self.assertAlmostEqual(camera["DuskRainWilliam"]["elapsedMPS"], 1.5)
