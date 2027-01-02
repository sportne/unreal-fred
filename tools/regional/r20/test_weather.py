"""Offline checks for the R20F city comparison."""
import unittest

import weather


class WeatherTest(unittest.TestCase):
    def test_paired_cameras(self):
        dry, rain = (weather.photo_plan("local", "", v) for v in ("dry", "rain"))
        self.assertEqual(dry["report"], rain["report"])
        self.assertEqual(dry["events"].replace("Fred.Rain dry", "Fred.Rain soaked"), rain["events"])
        self.assertIn("Fred.Dev overcast", rain["events"])
        self.assertIn("Fred.Rain soaked", rain["events"])
        self.assertEqual(len(weather.SHOTS), len(rain["report"]["shots"]))
        walk = [weather.motion_plan("local", "", v) for v in ("clear", "dry", "rain")]
        for p in walk:
            self.assertEqual(p["report"]["poses"], weather.night.path())
            self.assertEqual(p["report"]["fps"], 30)
            self.assertIn("Fred.Dev " + p["report"]["weather"], p["events"])

    def test_balanced_timing(self):
        plans, names = weather.schedule()
        runs = plans["light"]["Ambient"]
        self.assertCountEqual(names, [(s, i) for s in weather.night.SITES for i in range(4)])
        self.assertEqual(len(names), len(runs["score"]))
        for (_, mode), (start, end) in zip(names, runs["score"], strict=True):
            self.assertEqual(end - start, 100)
            if mode == 3:
                self.assertIn("Fred.Dev storm", runs["commands"])
                continue
            self.assertIn(f"{start-132}:Fred.Lighting.Reach {int(mode != 0)},", runs["commands"])
            expected = "soaked" if mode == 2 else "dry"
            self.assertIn(f"{start-130}:Fred.Rain {expected},", runs["commands"])

    def test_material_and_rain_readback(self):
        sample, = weather.weather(
            "LogFredLighting: Display: weather shower=1 wet=1 puddles=1 rain=1 field=1 "
            "film=1 fillPools=1 wetSlots=37 wetVariants=12 rainError=0 streaks=415 "
            "storm=0 strength=0 stormStreaks=0\r\n")
        weather.endpoint(sample, True)
        for key in sample:
            with self.subTest(key=key), self.assertRaises(ValueError):
                weather.endpoint(dict(sample, **{key: "1" if sample[key] == "0" else "0"}), True)
        with self.assertRaises(ValueError):
            weather.endpoint(dict(sample, streaks="1025"), True)
