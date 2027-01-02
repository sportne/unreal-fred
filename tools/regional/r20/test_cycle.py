"""Offline coverage and negative controls for the integrated R20 captures."""

import unittest

import cycle
import renderer_route


class CycleTest(unittest.TestCase):
    def test_schedule_and_cameras(self):
        plan = cycle.schedule("local", "package", "gpu")
        report = plan["report"]
        events = plan["events"].split(",")
        self.assertEqual(report["fps"], 30)
        self.assertNotIn("score", plan)
        self.assertEqual([e.partition("Fred.Dev ")[2] for e in events
                          if "Fred.Dev " in e and not e.endswith(" status")],
                         ["noon", "clear", "dayplay", "weatherplay", "overcast",
                          "rain", "storm", "overcast", "weatherplay"])
        self.assertNotIn("Fred.Rain", plan["events"])
        self.assertLess(len(plan["startup"])+len(plan["events"].replace("@OUT@", "x"*100)), 15000)
        self.assertGreater(report["shots"]["ReturnMS01"]-4, cycle.START+480*30)
        self.assertGreater(report["shots"]["ClearNightMS01"]-4, cycle.START+1+180*30)
        for site in ("MS01", "MS02", "MS03", "MS04", "MS05", "MS06", "Lamp", "Shop", "Lee703"):
            for phase in ("Sun", "Dry", "Rain"):
                key = phase+site
                tick = report["shots"][key]
                pose = renderer_route.PHOTO[site]
                self.assertEqual(report["poses"][key], pose)
                self.assertIn(f"{tick-130}:BugItGo {pose}", events)
                self.assertIn(f"{tick-4}:Fred.Dev status", events)
                self.assertIn(f"{tick-3}:Fred.Lighting.Status", events)
                self.assertIn(f"{tick-1}:LogLoc", events)
                self.assertIn(f"{tick}:shot -nosuffix filename=@OUT@/{key}.png", events)
                day, playing, clouds, drifting = cycle.clocks(tick-4)
                if phase == "Sun":
                    self.assertEqual((day, playing, clouds, drifting), (40, False, 130, False))
                else:
                    self.assertTrue(230 < day < 341 and playing and clouds == 56 and not drifting)

    def test_independent_clocks(self):
        self.assertEqual(cycle.clocks(cycle.tick(50)+1)[2:], (0, True))
        self.assertEqual(cycle.clocks(cycle.tick(440))[:2], (0, True))
        self.assertEqual(cycle.clocks(cycle.tick(480)), (40, True, 130, True))
        t = cycle.tick(112)
        sky = ("0", "0", "0.00000", "0.092", "1.0000", "0")
        air = dict(mode="1", haze="1", shadows="1", sun="1", clouds="0", volume="0", fade="0",
                   seconds="165.267", cap=".34")
        clock = (151.87, 1, 61.83, 1)
        cycle.check_sky("DuskMS01", t, clock, sky, air)
        for changed in [(151.87, 0, 61.83, 1), (151.87, 1, 61.83, 0),
                        (151.87, 1, 56, 1), (152, 1, 61.83, 1)]:
            with self.assertRaises(ValueError):
                cycle.check_sky("DuskMS01", t, changed, sky, air)
        with self.assertRaises(ValueError):
            cycle.check_sky("DuskMS01", t, clock, (*sky[:4], ".5", "0"), air)

    def test_drying_and_shelter(self):
        row = dict(rain="0", shower="0", field="0", wet=".3", film=".300", puddles="0",
                   fillPools="0", wetSlots="584", wetVariants="12", rainError="0",
                   streaks="0", storm="0", strength="0", stormStreaks="0")
        cycle.check_weather("DampMS01", row)
        for name in ("Restored", "Film", "Drain"):
            with self.assertRaises(ValueError):
                cycle.check_weather(name+"MS01", row)
        row.update(rain="1", shower="1", field="1", wet="1", film="1", puddles="1",
                   fillPools="1", streaks="450", sheltered="1", blocked="27")
        cycle.check_weather("RainLee703", row)
        with self.assertRaises(ValueError):
            cycle.check_weather("RainLee703", dict(row, blocked="0"))
        with self.assertRaises(ValueError):
            cycle.check_weather("RainShop", dict(row, sheltered="0"))
        row.update(storm="1", stormStreaks="600", strength="1", flash=".92", strikes="1")
        cycle.check_weather("FlashMS01", row)
        with self.assertRaises(ValueError):
            cycle.check_weather("StormMS01", row)
