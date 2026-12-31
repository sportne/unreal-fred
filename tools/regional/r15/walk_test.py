"""Offline checks for the packaged walks. Run python -B tools/regional/r15/walk_test.py."""
import json
import math
import unittest

if __package__:
    from . import walk
else:
    import walk


class WalkTest(unittest.TestCase):
    def test_finish_legs_keep_world_directions_and_grade(self):
        trips, events, _ = walk.schedule(None, 150, {
            "Lee711": [[-400, -650], [-404, -653], 16.5],
            "Court": [[100, 80], [100, 110], 44],
        })
        self.assertEqual(set(trips), {"Lee711", "Court"})
        self.assertEqual([trips["Lee711"][k] for k in ("x", "y", "z", "distance")],
                         [-40000, 65000, 650, 500])
        self.assertEqual(trips["Court"]["uy"], -1)
        self.assertEqual(sum(":BugItGo " in e for e in events), 2)
        with self.assertRaises(ValueError):
            walk.schedule(None, 150, {"Missing": [[0, 0], [0, 0], 0]})

    def test_controls(self):
        for speed in (150, 450):
            trips, cmds, frames = walk.schedule(None, speed)
            self.assertEqual(len(trips), 11)
            self.assertEqual(cmds[-1], f"{frames-30}:quit")
            ticks = [int(c.partition(":")[0]) for c in cmds if not c.startswith("r")]
            self.assertEqual(ticks, sorted(set(ticks)))
            self.assertLess(len(",".join(cmds)), 15000)
            for trip in trips.values():
                start, stop, reverse = (trip[k] for k in ("start", "stop", "reverse"))
                self.assertEqual(stop-start, trip["end"]-32-reverse)
                self.assertIn(f"{start}:Input.+key W" + (" 0.333333" if speed == 150 else ""), cmds)
                self.assertIn(f"{reverse}:Input.+key S" + (" 0.333333" if speed == 150 else ""), cmds)
                self.assertAlmostEqual(math.hypot(trip["ux"], trip["uy"]), 1)

    def test_campus_joins(self):
        legs = walk.routes()
        for a, b in (("South", "Bend"), ("Bend", "Core"), ("Palmieri", "Slope"), ("Slope", "Woodard")):
            self.assertEqual(legs[a][1], legs[b][0])
        # HS south view at grid (-1246,158) is 38 m short of the route.
        self.assertAlmostEqual(math.dist(legs["South"][0], (-1185.116, -415.9086)), 38, places=3)

    def test_square_clearance(self):
        # Crown turns signs, leaving the N15 cylinders in place.
        layout = walk.HERE.parents[1] / "phase4a/character.json"
        fixtures = json.loads(layout.read_bytes())["placements"]
        trips, _, _ = walk.schedule(["Signal", "Crown", "George", "Plaza"], 150)
        for name, trip in trips.items():
            gaps = {}
            for r in fixtures:
                for proxy in ("proxy", "proxy2"):
                    if proxy not in r:
                        continue
                    u, v, _ = r.get(proxy+"_position", r["position"])
                    x = (v-2*u)*100/math.sqrt(5) - trip["x"]
                    y = (u+2*v)*100/math.sqrt(5) - trip["y"]
                    ux, uy = trip["ux"], trip["uy"]
                    along, right = x*ux+y*uy, y*ux-x*uy
                    limit = trip["distance"]+50
                    first = walk.TURN if trip["turns"] else limit
                    distance = math.hypot(along-min(first, max(0, along)), right)
                    if trip["turns"]:
                        distance = min(distance,
                            math.hypot(along-first, right-min(walk.OFFSET, max(0, right))),
                            math.hypot(along-min(limit, max(first, along)), right-walk.OFFSET))
                    gap = distance - walk.pilot.RADIUS - 100*r[proxy][0]
                    gaps[r["id"], proxy] = gap
            self.assertEqual(len(gaps), 71)
            self.assertGreater(min(gaps.values()), 10, (name, min(gaps, key=gaps.get)))
            if name in ("Signal", "Crown"):
                target = "S01_W_001" if name == "Signal" else "U02_W_001"
                self.assertLess(gaps[target, "proxy"], 55)

    def test_plaza(self):
        trips, commands, _ = walk.schedule(["Plaza"], 450)
        row = trips["Plaza"]
        self.assertEqual(sum(":BugItGo" in cmd for cmd in commands), 1)
        self.assertEqual([cmd.split()[-1] for cmd in commands if ":Input.+key" in cmd], list("WDWSAS"))
        a, b, c, d = row["turns"]
        start, top, end = row["start"], row["reverse"]-1, row["end"]
        frames = range(start, end+1)
        xyz, floors = {}, {}
        stops = [(start,0,0), (a,6300,0), (b,6300,640), (top,7450,640),
                 (c,6300,640), (d,6300,0), (end,0,0)]
        for (t,u,v),(s,p,q) in zip(stops,stops[1:]):
            for i in range(t,s+1):
                f = (i-t)/(s-t)
                x, y = u+(p-u)*f, v+(q-v)*f
                xyz[i] = (row["x"]+x*row["ux"]-y*row["uy"], row["y"]+x*row["uy"]+y*row["ux"],
                          270+436*x/7450)
                floors[i] = "site/SM_Stairs_Terrace" if 7025 < x < 7297 else "site/floor"
        trace = xyz, dict.fromkeys(frames, "MOVE_Walking"), floors, dict.fromkeys((start-1, top, end), True)
        self.assertFalse(walk.plaza_score(row, trace)["issues"])
        floors.update(dict.fromkeys(range(top,c), "site/SM_MarketTiers"))
        self.assertIn("missing terrace stair contact", walk.plaza_score(row, trace)["issues"])
        xyz[b] = xyz[a]
        self.assertIn("left route", walk.plaza_score(row, trace)["issues"])

    def test_support_and_obstruction(self):
        trips, _, _ = walk.schedule(["Signal"], 150)
        row = trips["Signal"]
        a, b, c, d = (row[k] for k in ("start", "stop", "reverse", "end"))
        frames = range(a, d+1)
        xyz = {}
        for i in frames:
            t = min(i-a, b-a, max(0, c+b-a-i))*row["distance"]/(b-a)
            xyz[i] = row["x"]+t*row["ux"], row["y"]+t*row["uy"], row["z"]+90
        floors = dict.fromkeys(frames, "brick")
        trace = xyz, dict.fromkeys(frames, "MOVE_Walking"), floors, dict.fromkeys((a-1, c-1, d), True)
        self.assertFalse(walk.score(row, trace)["issues"])
        floors[b] = None
        self.assertIn("lost walkable support", walk.score(row, trace)["issues"])
        xyz.update(dict.fromkeys(frames, xyz[a]))
        self.assertIn("missed open route", walk.score(row, trace)["issues"])


if __name__ == "__main__":
    unittest.main()
