"""Offline schedule and log checks. No game process or installed package required."""
import math
from pathlib import Path
import subprocess
import unittest

if __package__:
    from . import travel
else:
    import travel


def william():
    loc = "LogCheatManager: ?BugLoc=X=-8049.840 Y=4695.740 Z=798.000?BugRot=P=-4.00 Y=-26.565 R=0.00"
    return {
        280: loc, 294: loc,
        289: ".BP_MarketWalker_C_0.CharMoveComp.MovementMode = MOVE_Walking",
        290: (".BP_MarketWalker_C_0.CharMoveComp.CurrentFloor = (bBlockingHit=True,bWalkableFloor=True,"
              "FloorDist=2.150000,HitResult=(ImpactPoint=(X=-8049.8,Y=4695.7,Z=707.85),"
              "bStartPenetrating=False,Component=\"/Script/Engine.StaticMeshComponent'/Game/Sidewalk'\"))"),
        291: ".BP_MarketWalker_C_0.bActorEnableCollision = True",
        292: " mode=1 collision=1 day=280.00 playing=0 weather=10.00 playing=0 shadows=1",
        293: ("LogFredLighting: Display: status sky=1 solarZ=-0.8660 factor=1.0000 pools=1 gain=1.00 "
              "hazeDensity=0.00220 levels=1 pending=0 fixtures=20 active=1\n"
              "LogFredLighting: Display: ambient mode=1 active=0 intensity=0.00000 solarZ=-0.8660 coverage=0.5 mips=0\n"
              "LogFredLighting: Display: slot=1 mesh=SM_Fred_RoadwayArm cm=(X=-7960.74 Y=5573.57 Z=1537.11) "
              "weight=1.0000 target=1.0000 intensity=4.7500 radius=1390 shadows=0"),
    }


def regional(log):
    header, slots = log.split("\n", 1)
    return (header.replace("fixtures=20", "fixtures=1652") + " reach=1 budget=24 rangeCM=8500\n"
            "LogFredNight: Display: night mode=1 fill=0 intensity=0.00000 mips=0\n"
            + slots.replace("radius=740", "radius=850").replace("radius=780", "radius=1150")
            .replace("intensity=2.8 ", "intensity=3.05 ").replace("4.7500 radius=1390", "4.2500 radius=2050"))


class TravelChecks(unittest.TestCase):
    def test_plan(self):
        for key, level in travel.MAPS.items():
            out = travel.OUT / "test" / key
            args = travel.arguments(Path("Fredericksburg.exe"), out, key)
            self.assertEqual(args[1], level)
            self.assertIn("-RenderOffscreen", args)
            self.assertIn("-fps=30", args)
            self.assertLess(len(subprocess.list2cmdline(args)), 16000)
            commands, samples = travel.schedule(out, key == "city")
            self.assertEqual(max(commands), 1140)
            self.assertEqual(len(samples), 11)
            self.assertEqual(len([x for x in commands.values() if x.startswith("shot ")]), len(travel.SHOTS))
            self.assertNotRegex(args[-1].lower(), r"ghost|bugitgo")
            self.assertEqual(commands[460], "Input.+key W")
            self.assertEqual(commands[533], "Input.-key W")
            self.assertEqual(samples[575], ("AlleyWalk", "alley_walk", "night"))
            self.assertEqual(commands[745], "Fred.Dev sunken" if key == "city" else "Fred.Dev market")
            self.assertEqual(commands[910], "Fred.Dev back")
            old, stops = travel.schedule(out, key == "city", prior_pool=True)
            self.assertEqual((max(old), len(stops)), (1020, 10))
            self.assertNotIn("Input.+key W", old.values())

    def test_landing_required(self):
        commands = {55: "GetAll CapsuleComponent CapsuleRadius", 56: "GetAll CapsuleComponent CapsuleHalfHeight",
                    70: "Fred.Dev william"}
        log = f"LogLoad: LoadMap: {travel.MAPS['main']}?Name=Player\n"
        replies = [".BP_MarketWalker_C_0.CollisionCylinder.CapsuleRadius = 34.0",
                   ".BP_MarketWalker_C_0.CollisionCylinder.CapsuleHalfHeight = 88.0",
                   "LogFredDev: Display: action=william map=L_MarketSquare_Main mode=5 collision=1 landing=pending\n"
                   "LogFredDev: Display: action=landed map=L_MarketSquare_Main mode=1 collision=1 landing=moved"]
        for (frame, cmd), reply in zip(commands.items(), replies, strict=True):
            log += f'CSVEvent "CsvExecCommand : {cmd}" [Frame {frame}]\n{reply}\n'
        self.assertIn(70, travel.blocks(log, travel.MAPS["main"], commands))
        for bad in (log.replace("landed", "landing-failed"), log.replace("Frame 70", "Frame 71")):
            with self.assertRaises(ValueError):
                travel.blocks(bad, travel.MAPS["main"], commands)

    def test_william(self):
        row = travel.sample(william(), 295, "william", "night", False)
        self.assertTrue(math.isclose(row["mast_gap_cm"], .756))
        self.assertEqual(row["floor"], "/Game/Sidewalk")
        for frame, old, new in [
            (280, "4695.740", "4808.400"), (294, "798.000", "802.000"),
            (289, "Walking", "Flying"), (290, "bWalkableFloor=True", "bWalkableFloor=False"),
            (290, "707.85", "600.0"), (291, "True", "False"),
            (293, "active=1", "active=9"), (293, "pending=0", "pending=3"),
            (293, "shadows=0", "shadows=1"), (293, "5573.57", "5700.0"),
            (293, "target=1", "target=0"), (293, "fixtures=20", "fixtures=16"),
        ]:
            data = william()
            data[frame] = data[frame].replace(old, new)
            with self.subTest(old=old), self.assertRaises(ValueError):
                travel.sample(data, 295, "william", "night", False)

    def test_noon_disables_pool(self):
        log = william()[293].replace("-0.8660", "0.8660").replace("factor=1", "factor=0")
        with self.assertRaises(ValueError):
            travel.lighting(log, travel.POSES["william"], "william", "noon", True)
        day = log.split("levels=")[0] + "levels=0 pending=0 fixtures=0 active=0"
        self.assertFalse(travel.lighting(day, travel.POSES["william"], "william", "noon", True)["slots"])

    def test_map_defaults(self):
        log = regional(william()[293]).replace("slot=1", "slot=23")
        pos = (-8049.84, 4695.74, 798)
        self.assertIn(23, travel.lighting(log, pos, "william", "night", True)["slots"])
        for old, new in [("slot=23", "slot=24"), ("mode=1", "mode=0"), ("fill=0", "fill=1"),
                         ("reach=1", "reach=0"), ("budget=24", "budget=8"), ("rangeCM=8500", "rangeCM=6500"),
                         ("radius=2050", "radius=1390"), ("4.2500", "4.7500")]:
            with self.subTest(old=old), self.assertRaises(ValueError):
                travel.lighting(log.replace(old, new), pos, "william", "night", True)
        main = william()[293].replace("active=1", "active=1 reach=0 budget=8 rangeCM=6500")
        self.assertIn(1, travel.lighting(main, pos, "william", "night", False)["slots"])
        with self.assertRaises(ValueError):
            travel.lighting(main.replace("reach=0", "reach=1"), pos, "william", "night", False)

    def test_alley_walk(self):
        log = "?BugLoc=X=302.867 Y=4474.115 Z=316.300?BugRot=P=6.00 Y=153.590 R=0.00"
        self.assertEqual(travel.pose(log, "alley_walk")[0], 302.867)
        for bad in (log.replace("302.867", "1225.370"), log.replace("4474.115", "4504.115"),
                    log.replace("153.590", "160.000")):
            with self.assertRaises(ValueError):
                travel.pose(bad, "alley_walk")

    def test_alley_lamps(self):
        # Regional entrance lights from the first release, with nonconsecutive slots reused.
        street = [(1243.254, 1111.326, 493.636), (2289.734, 3204.285, 481.428),
                  (2223.546, 5764.136, 494.89), (1011.15, 3346.052, 508.826),
                  (3498.999, 5618.344, 469.166)]

        def log(indices, city=True):
            header = william()[293].splitlines()[0].replace("active=1", "active=8")
            lines = [header.replace("fixtures=20", "fixtures=1652") if city else header]
            coords = [travel.ALLEY_LIGHTS[i] for i in indices] + street[:8-len(indices)]
            for n, (x, y, z) in enumerate(coords):
                wall = n < len(indices)
                mesh = "SM_3L_Alley_South" if wall else "SM_Fred_CurbLantern"
                lines.append(f"LogFredLighting: Display: slot={n*3%8} mesh={mesh} cm=(X={x} Y={y} Z={z}) "
                             f"weight=1.0000 target=1.0000 intensity={2.0 if wall else 2.8} "
                             f"radius={740 if wall else 780} shadows=0")
            return "\n".join(lines)

        def alley(text, city=True, walk=False, **kwargs):
            pos = (302.867, 4474.115, 316.3) if walk else (1225.37, 4015.98, 269.957)
            return travel.lighting(text, pos, "alley_walk" if walk else "alley", "night", city, **kwargs)

        three = log([2, 0, 1])
        self.assertEqual(len(alley(three)["slots"]), 8)
        extended = regional(three).replace("active=8", "active=9") + (
            "\nLogFredLighting: Display: slot=18 mesh=SM_3L_Alley_South cm=(X=-1315.019 Y=5600.927 Z=560.3) "
            "weight=1.0000 target=1.0000 intensity=2.0000 radius=850 shadows=0")
        self.assertEqual(len(alley(extended)["slots"]), 9)
        for bad in (regional(three), extended.replace("radius=850", "radius=740"),
                    extended.replace("X=-1315.019", "X=-1312.019")):
            with self.assertRaises(ValueError):
                alley(bad)
        for city in (True, False):
            four = log([3, 0, 2, 1], city)
            self.assertEqual(len(alley(four, city)["slots"]), 8)
            self.assertEqual(len(alley(four, city, walk=True)["slots"]), 8)
            with self.assertRaises(ValueError):
                alley(log([0, 1, 2], city), city, walk=True)
        with self.assertRaises(ValueError):
            alley(log([0, 1, 2], False), city=False)
        for bad in (log([0, 1, 3]), log([0, 1, 2, 2]), three.replace("560.3", "577.15"),
                    three.replace("intensity=2.0", "intensity=1.9"), three.replace("radius=740", "radius=750"),
                    three.replace("SM_3L_Alley_South", "SM_MarketAlleyLamps"),
                    three.replace("3498.999", "4800.0")):
            with self.assertRaises(ValueError):
                alley(bad)
        old = william()[293].replace("fixtures=20", "fixtures=16").replace(
            "X=-7960.74 Y=5573.57 Z=1537.11", "X=-446.713 Y=640.517 Z=990.430")
        self.assertEqual(len(alley(old, city=False, prior_pool=True)["slots"]), 1)
        dusk = three.replace("-0.8660", "0.0905").replace("1.0000", "0.6037").replace("intensity=2.0", "intensity=1.2074")
        pos = (1225.37, 4015.98, 269.957)
        self.assertEqual(len(travel.lighting(dusk, pos, "alley", "dusk", True)["slots"]), 8)
        with self.assertRaises(ValueError):
            travel.lighting(dusk.replace("1.2074", "2.0"), pos, "alley", "dusk", True)


if __name__ == "__main__":
    unittest.main()
