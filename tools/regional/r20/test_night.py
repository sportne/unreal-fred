"""Offline schedule and light telemetry checks. No game or hardware required."""
import unittest

import ambient
import night_views
import transition


REPORT = """LogFredLighting: Display: status sky=1 factor=1 pools=1 gain=1 pending=0 active=2
LogFredNight: Display: night mode=2 fill=1 intensity=0.04500 mips=5
LogFredLighting: Display: slot=1 mesh=SM_Fred_CurbLantern cm=(X=1011.150 Y=3346.052 Z=508.826) weight=1 target=1 intensity=3.0500 radius=1150 shadows=0
LogFredLighting: Display: slot=4 mesh=SM_Fred_CurbLantern cm=(X=2223.546 Y=5764.136 Z=494.890) weight=1 target=1 intensity=3.0500 radius=1150 shadows=0
"""


def read(log):
    return night_views.verify(log, [(2, "night")])[0]


class NightTest(unittest.TestCase):
    def test_schedules(self):
        plans, names = ambient.design("Night")
        plan = plans["light"]["Ambient"]
        self.assertNotIn("Fred.Air ", plan["commands"])
        self.assertIn("Fred.Dev night", plan["commands"])
        self.assertEqual([b-a for a, b in plan["score"]], [100]*18)
        self.assertEqual(set(names), {(key, mode) for key in night_views.SITES for mode in range(3)})
        for mode in range(3):
            sweep = transition.recipe("test", "", mode, night=True)
            self.assertNotIn("Fred.Air ", sweep["events"])
            self.assertEqual(sweep["report"]["poses"][117], dict((v[0], v[2]) for v in night_views.VIEWS)["Gap"])

    def test_lamps(self):
        baseline = read(REPORT)
        reassigned = read(REPORT.replace("slot=1", "slot=5"))
        self.assertEqual(night_views.selection("Gap", baseline), night_views.selection("Gap", reassigned))
        night_views.check_sweep([baseline, reassigned]*90)
        moved = read(REPORT.replace("1011.150", "1061.150"))
        with self.assertRaisesRegex(ValueError, "Missing lamp"):
            night_views.selection("Gap", moved)
        with self.assertRaisesRegex(ValueError, "jumped"):
            night_views.check_sweep([baseline, moved] + [baseline]*178)

    def test_wrong_settings(self):
        for original, changed in (("fill=1", "fill=0"), ("0.04500", "0.10000"), ("mode=2", "mode=1"),
                                  ("slot=4", "slot=1"), ("radius=1150", "radius=780"),
                                  ("3.0500", "2.8000"), ("target=1", "target=0")):
            with self.subTest(original=original), self.assertRaises(ValueError):
                read(REPORT.replace(original, changed))
        with self.assertRaises(ValueError):
            read(REPORT.split("LogFredLighting: Display: slot=")[0].replace("active=2", "active=0"))

    def test_reach(self):
        extended = REPORT.replace("active=2", "active=3 reach=1 budget=24 rangeCM=8500") + (
            "LogFredLighting: Display: slot=23 mesh=SM_Fred_CurbLantern cm=(X=3498.999 Y=5618.344 Z=469.166) "
            "weight=1 target=1 intensity=3.0500 radius=1150 shadows=0\n")
        sample, = night_views.verify(extended, [(2, "night")], reach=1)
        self.assertEqual(night_views.check_sweep([sample]*180), 0)
        for bad in ("slot=23", "rangeCM=8500", "budget=24", "reach=1"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                read(extended.replace(bad, bad+"0"))
        with self.assertRaises(ValueError):
            night_views.verify(REPORT, [(2, "night")], reach=1)
        with self.assertRaisesRegex(ValueError, "Late Caroline light at frame 0"):
            night_views.check_sweep([read(extended.replace("3498.999", "3490.999"))]*180)
        partial = read(extended.replace("469.166) weight=1 target=1 intensity=3.0500",
                                        "469.166) weight=.95 target=.95 intensity=2.8975"))
        with self.assertRaisesRegex(ValueError, "Late Caroline light at frame [1-9]"):
            night_views.check_sweep([partial]*180)


if __name__ == "__main__":
    unittest.main()
