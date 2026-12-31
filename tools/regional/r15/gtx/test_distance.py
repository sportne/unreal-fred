"""Offline regression checks for fixed and moving distance experiments."""

import unittest

import distance as d
import occlusion


def sample(plan):
    log = []
    for s in sorted(plan["commands"].split(","), key=lambda item: int(item.split(":")[0])):
        tick, cmd = s.split(":", 1)
        if cmd.startswith("BugItGo "):
            x, y, z = map(float, cmd.split()[1:4])
        if not cmd.startswith("Fred.Distance"):
            continue
        log.append(f'LogCsvProfiler: Display: CSVEvent "CsvExecCommand : {cmd}" [Frame {tick}]')
        if cmd == "Fred.Distance.Status":
            log.append("LogFredDistance: Display: probe mode=control meters=250 edge=1 "
                       f"scale=1.000 levels=145 drift=0 moved=0 x={x} y={y} z={z+64}")
            for group in (*d.GROUPS, "other"):
                log.append(f"LogFredDistance: Display: group={group} components=12 instances=20 "
                           "limited=2 changed=0 far=8 eligible=5 eligibleInstances=6 slots=0")
        elif cmd.endswith("off"):
            log.append("LogFredDistance: Display: probe off")
        else:
            log.append("LogFredDistance: Display: probe started control 250m")
    return "\n".join(log)


class TestDistance(unittest.TestCase):
    city = d.m.schedules(False, 0, r16="day")["citya"]

    def test_schedules(self):
        for travel in (False, True):
            plan = d.schedule(self.city, "control", 250, travel)
            if travel:
                self.assertEqual(plan["score"], self.city["Lafayette"]["score"])
                self.assertTrue(plan["commands"].startswith(self.city["Lafayette"]["commands"]))
            else:
                self.assertEqual(plan["score"], [[234, 334], [554, 654], [874, 974]])
                for s in plan["commands"].split(","):
                    tick = int(s.split(":")[0])
                    self.assertFalse(any(a <= tick < b for a, b in plan["score"]))
            samples = d.verify_status(sample(plan), plan, "control", 250)
            self.assertEqual(len(samples), 2 if travel else 6)

    def test_moving_static_modes(self):
        for mode in d.STATIC:
            with self.assertRaises(ValueError):
                d.schedule(self.city, mode, 250, True)

    def test_ground_targets_only_roads_and_terrain(self):
        self.assertNotIn("ground", d.DEFAULT)
        plan = d.schedule(self.city, "ground", 250, False)
        text = sample(plan).replace("mode=control", "mode=ground")
        for name in ("roads", "terrain"):
            prefix = f"group={name} components=12 instances=20 limited=2 changed="
            suffix = " far=8 eligible=5 eligibleInstances=6 slots="
            text = text.replace(prefix + "0" + suffix + "0", prefix + "2" + suffix + "3")
        samples = d.verify_status(text, plan, "ground", 250)
        self.assertEqual(samples[0]["groups"]["roads"]["slots"], 3)
        for a, b in (("changed=0", "changed=1"), ("slots=0", "slots=1"), ("slots=3", "slots=1")):
            with self.subTest(field=a), self.assertRaises(ValueError):
                d.verify_status(text.replace(a, b, 1), plan, "ground", 250)

    def test_occlusion_queries(self):
        log = ('r.InstanceCulling.OcclusionCull = "1" LastSetBy: Console\n'
               'r.CullInstances = "1" LastSetBy: Constructor')
        d.check_occlusion(log, 1)
        with self.assertRaises(ValueError):
            d.check_occlusion(log, 0)
        with self.assertRaises(ValueError):
            d.check_occlusion(log.splitlines()[0], 1)
        with self.assertRaises(ValueError):
            d.check_occlusion(log, 1, True)
        d.check_occlusion(log + '\nr.InstancedStaticMeshes.GpuLod = "1" LastSetBy: Constructor', 1, True)

    def test_occlusion_screen(self):
        pairs = occlusion.plans()
        day = d.m.schedules(False, 0, r16="day")
        self.assertEqual(len(pairs["on"]), 6)
        for name, source in occlusion.ROUTES.items():
            off, on = (pairs[key][name] for key in ("off", "on"))
            original = day[source][name]
            self.assertEqual(off["score"], original["score"])
            self.assertTrue(off["commands"].startswith(original["commands"]))
            self.assertEqual(off, dict(on, commands=on["commands"].replace(
                f"10:{d.OCCLUSION} 1", f"10:{d.OCCLUSION} 0")))
            self.assertLess(len(off["commands"]), 14000)
            ticks = [s.split(":")[0] for s in off["commands"].split(",")]
            for tick in ("10", "27", "29", "30"):
                self.assertEqual(ticks.count(tick), 1)

    def test_static_population_and_event_guards(self):
        plan = d.schedule(self.city, "control", 250, False)
        before, after = d.verify_status(sample(plan), plan, "control", 250)[:2]
        d.verify_hold([{}, {"adds": 0}], before, after)
        for event in ("adds", "removes"):
            with self.assertRaises(ValueError):
                d.verify_hold([{}, {event: 1}], before, after)
        after["groups"]["buildings"]["eligible"] -= 1
        with self.assertRaises(ValueError):
            d.verify_hold([{}], before, after)

    def test_reject_bad_evidence(self):
        plan = d.schedule(self.city, "control", 250, False)
        text = sample(plan)
        for a, b in (("drift=0", "drift=1"), ("moved=0", "moved=1"), ("edge=1", "edge=0"),
                     ("changed=0", "changed=2"), ("Frame 222", "Frame 223"),
                     ("mode=control", "mode=trees"), ("meters=250", "meters=75"),
                     ("group=other", "group=trees"), ("x=-17400", "x=-17499"),
                     ("eligible=5", "eligible=12")):
            with self.subTest(field=a), self.assertRaises(ValueError):
                d.verify_status(text.replace(a, b, 1), plan, "control", 250)


if __name__ == "__main__":
    unittest.main()
