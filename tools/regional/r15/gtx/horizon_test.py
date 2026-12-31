"""Offline checks for the GTX horizon screen. No game, SSH or recordings required."""

import unittest

import horizon as h


class TestHorizon(unittest.TestCase):
    def test_brackets(self):
        day = h.rhi.launcher_plans("minimal80", "both", woodland=False)
        self.assertNotIn("Woodland", str(day))
        originals = dict(Lafayette=day["citya"]["Lafayette"], Glide=day["first"]["Glide"],
                         WilliamWalk=day["walka"]["WilliamWalk"], Square=day["citya"]["Square"])
        first = ("control", "woodland", "ground", "both", "control")
        orders = dict(long=first + ("both", "ground", "woodland", "control"), street=first)
        batches = h.plans()
        self.assertEqual(set(batches), set(orders))
        for batch, recipes in batches.items():
            routes = ("Lafayette", "Glide") if batch == "long" else ("WilliamWalk", "Square")
            self.assertEqual(list(recipes), [f"r{i}{r}" for i in range(len(orders[batch])) for r in routes])
            for name, p in recipes.items():
                mode, original = orders[batch][int(name[1])], originals[name[2:]]
                self.assertEqual(p, dict(original, commands=p["commands"]))
                self.assertTrue(p["commands"].startswith(original["commands"] + ","))
                extra = p["commands"][len(original["commands"]) + 1:].split(",")
                self.assertEqual(extra[0], f"60:Fred.Horizon {mode}")
                self.assertEqual(len(extra), 1 + 2*len(p["score"]))
                for j, (start, end) in enumerate(p["score"]):
                    before, after = extra[2*j+1:2*j+3]
                    a, b = [int(cmd.removesuffix(":Fred.Horizon.Status")) for cmd in (before, after)]
                    self.assertTrue(60 < a < start < end < b < p["frames"])
                    self.assertTrue(all(t < x or t > y for t in (a, b) for x, y in p["score"]))
        self.assertEqual(sum(end-start for recipes in batches.values() for p in recipes.values()
                             for start, end in p["score"]), 9220)
        bench = h.rhi.bench_text()
        for flag in ("-NoTraceServer", "-UDPMESSAGING_TRANSPORT_ENABLE=false", "-unattended", "-RenderOffscreen"):
            self.assertIn(flag, bench)

    def test_evidence(self):
        p = h.plans()["long"]["r3Glide"]
        text = ('CSVEvent "CsvExecCommand : Fred.Horizon both" [Frame 60]\n'
                'LogFredHorizon: Display: applied mode=both wood=1 ground=1\n'
                'CSVEvent "CsvExecCommand : Fred.Horizon.Status" [Frame 115]\n'
                'LogFredHorizon: Display: status mode=both wood=1 ground=1\n'
                'CSVEvent "CsvExecCommand : Fred.Horizon.Status" [Frame 503]\n'
                'LogFredHorizon: Display: status mode=both wood=1 ground=1\n')
        self.assertEqual(len(h.evidence(text, p, "both")), 3)
        for old, new in (("60", "61"), ("115", "131"), ("503", "1503"), ("mode=both", "mode=control"),
                         ("ground=1", "ground=0"), ("wood=1", "wood=0"), ("status", "applied"),
                         ("Horizon.Status", "Horizon"), ("Horizon both", "Horizon woodland")):
            with self.subTest(old=old), self.assertRaises(ValueError):
                h.evidence(text.replace(old, new, 1), p, "both")
        for malformed in (text + text, text.rsplit("LogFredHorizon", 1)[0]):
            with self.assertRaises(ValueError):
                h.evidence(malformed, p, "both")

    def test_component_checks(self):
        for mode in h.BRACKET:
            wood = int(mode in ("woodland", "both"))
            ground = int(mode in ("ground", "both"))
            log = (f"LogFredWoodland: Display: enabled={wood} ok=1 components=1597 instances=337813 "
                   f"far={wood*125000} batches={wood*120} overlap_cm={wood*1000} setup_ms=123.0\n")
            if ground:
                log += "LogFredGround: Display: ground prepared assets=10 setupMS=94.45\n"
            log += (f"LogFredGround: Display: ground enabled={ground} terrain={ground}/{ground} roads=0/0 "
                    f"city=0/0 before={ground*200} after={ground*150} added={ground} removed=0 "
                    f"switches={ground} errors=0\n")*3
            result = h.coverage(log, mode, 3)
            disabled = ("LogFredWoodland: Display: enabled=0 ok=1 components=0 instances=0 "
                        "batches=0 far=0 singles=0 start_cm=0 overlap_cm=0 max_offset_cm=0.0 "
                        "area_ratio=0.0000 setup_ms=0.0 reason=disabled\n")
            trial = log.replace("LogFredWoodland:", "LogFredHorizonWoodland:")
            for sample in (trial, log):
                self.assertEqual(h.coverage(disabled + sample, mode, 3), result)
                for bad in (disabled.replace("enabled=0", "enabled=1"), disabled.replace("ok=1", "ok=0"),
                            disabled.replace("disabled", "drift"), disabled * 2):
                    with self.assertRaises(ValueError):
                        h.coverage(bad + sample, mode, 3)
            # An otherwise matching production activation alone cannot satisfy the trial.
            with self.assertRaises(ValueError):
                h.coverage(log.replace("setup_ms=123.0", "setup_ms=123.0 reason=applied"), mode, 3)
            self.assertEqual(len(result["snapshots"]), 3)
            self.assertEqual(result["ground"] is not None, bool(ground))
            for bad in (log.replace("errors=0", "errors=1", 1), log.replace("337813", "337812"),
                        log.replace("ok=1", "ok=0"), log.replace("after=", "after=9", 1),
                        log.replace("roads=0/0", "roads=1/0"), log.replace("setup_ms=123.0", "setup_ms=nan")):
                with self.assertRaises(ValueError):
                    h.coverage(bad, mode, 3)


if __name__ == "__main__":
    unittest.main()
