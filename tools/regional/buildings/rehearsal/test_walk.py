"""Street extensions over adjoining regional terrain, without launching Unreal."""

import sys
import unittest
from contextlib import nullcontext
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rehearsal import walk

CURB = "/Game/World/C2/Meshes/SM_WP_C2_terrain_block_861a296123a5a2b0"
YARD = "/Game/World/C3/C314/Meshes/SM_WP_C314_terrain_block_fdda08827e3fb9cb"
OTHER = "/Game/World/C3/C315/Meshes/SM_WP_C315_terrain_block_230b4648fe885d70"


def probe(*meshes):
    return {
        "issues": [],
        "approach": "street",
        "routes": {"0": {"start": [0, 0, 0], "door": [334, 0, 15], "landing": [300, 0, 15]}},
        "surfaces": {"start": {"mesh": "road"}, "yard": {"mesh": YARD}},
        "mesh": "house",
        "yaw": 0,
        "transitions": [{"at": i * 40, "mesh": m} for i, m in enumerate(meshes)],
    }


def trace(p):
    xyz, modes, floors = {}, {}, {}
    for n in range(p["start"], p["end"] + 1):
        x = min(300, p["speed"] / walk.HZ * max(0, min(n - p["start"], p["release"] - n)))
        xyz[n] = (x, p["sy"], 90.15 + x * 0.05)
        modes[n] = "MOVE_Walking"
        floors[n] = "road" if x < 40 else CURB if x < 80 else YARD if x < 120 else "house"
        if "yard" not in p and x < 120:
            floors[n] = "road"
    collision = dict.fromkeys([p["start"] - 1, p["reverse"] - 1, p["end"]], True)
    return xyz, modes, floors, collision


class StreetTerrain(unittest.TestCase):
    def setUp(self):
        self.door = probe("road", CURB, YARD, "house")
        trips, _, _ = walk.plan({"street": self.door}, 150)
        self.trip = trips["street"]

    def test_both_directions_and_unchanged_schedule(self):
        result = walk.score(self.trip, trace(self.trip))
        self.assertFalse(result["issues"])
        self.assertEqual(result["supports"], ["road", CURB, YARD, "house", YARD, CURB, "road"])
        single = probe("road", YARD, "house")
        for speed in (150, 450):
            self.assertEqual(walk.plan({"street": self.door}, speed)[1:],
                             walk.plan({"street": single}, speed)[1:])
        trip = walk.plan({"street": single}, 150)[0]["street"]
        self.assertIn("unexpected floor mesh", walk.score(trip, trace(trip))["issues"])

    def test_pending_lanes_use_measured_offsets_and_require_both_round_trips(self):
        street = "B-1-street"
        self.door["door"] = "entry"
        yard = dict(self.door, approach="yard", routes=self.door["routes"].copy())
        data = dict(doors={"B-1": yard}, street_doors={street: self.door}, input_sha="input",
                    failures=[], level=walk.stage.LEVEL)
        self.assertFalse(walk.pending_lanes(data))
        for side in (-8, 0, 8):
            self.door["routes"][str(side)] = dict(
                start=[0, side, 0], door=[336.4 if side else 334, side, 15],
                landing=[300, side, 15], curb_pending_packaged_walk={"rise_cm": 4.1})
        expected = {street, street + "-lane-8", street + "-lane+8"}
        entries = {"B": {"design": {"doors": [{"id": "entry", "side": "front"}]}}}
        with patch.object(walk.stage, "read", return_value=entries):
            group, = walk.groups(data)
        for speed, label in ((150, "walk"), (450, "full")):
            trips, commands, _ = walk.plan(group, speed)
            self.assertEqual(set(trips), expected | {"B-1"})
            traces = ({}, {}, {}, {})
            for key, trip in trips.items():
                side = int(key.split("-lane")[1]) if "-lane" in key else 0
                self.assertEqual((trip["sy"], trip["length"]), (side, 334))
                for dest, src in zip(traces, trace(trip)):
                    dest.update(src)
            files = {
                "entries.json": entries, "probe.json": data,
                "snapshot.json": dict(profile=walk.stage.PROFILE, input_sha="input", doors=1, sha="pkg"),
                f"{label}_00.json": dict(package="pkg", input_sha="input", speed_cm_s=speed,
                                          commands_sha=walk.stage.common.digest(commands)),
            }
            with (patch.object(walk.stage, "read", side_effect=lambda p: files[p.name]),
                  patch.object(walk.stage, "inputs", return_value=(None, None, "input")),
                  patch.object(walk.stage, "PRODUCTION", False),
                  patch.object(walk.stage, "write") as write,
                  patch("playtest.exclusive", return_value=nullcontext()),
                  patch.object(walk.pilot, "parse", return_value=({}, traces))):
                walk.run(speed == 450, True)
                path, report = write.call_args.args
                self.assertEqual(path.name, label + ".json")
                self.assertEqual(report["street_runs"].keys(), expected)
                bad = street + "-lane-8"
                traces[1][trips[bad]["reverse"] + 20] = "MOVE_Falling"
                with self.assertRaises(SystemExit):
                    walk.run(speed == 450, True)
                self.assertIn("lost walkable support", write.call_args.args[1]["street_runs"][bad]["issues"])
        del self.door["routes"]["8"]["curb_pending_packaged_walk"]
        self.assertEqual(set(walk.pending_lanes(data)), {street + "-lane-8"})
        self.door["routes"]["-8"] = self.door["routes"]["0"]
        with self.assertRaises(AssertionError):
            walk.plan(walk.pending_lanes(data), 150)

    def test_reject_unrelated_or_incomplete_probe(self):
        for meshes in (
            ("road", "other_house", YARD, "house"),
            ("road", CURB.replace("terrain", "road"), YARD, "house"),
            ("road", CURB, YARD, CURB, YARD, "house"),
            ("road", YARD, CURB, "house"),
            ("road", CURB, YARD),
            ("other_road", CURB, YARD, "house"),
        ):
            with self.subTest(meshes=meshes), self.assertRaises(AssertionError):
                walk.plan({"street": probe(*meshes)}, 150)
        self.door["transitions"][1]["at"] = 80
        with self.assertRaises(AssertionError):
            walk.plan({"street": self.door}, 150)

    def test_skipped_reordered_and_substituted_support_on_either_leg(self):
        p = self.trip
        for leg in (range(p["start"], p["stop"]), range(p["reverse"], p["end"])):
            for change in ({CURB: YARD}, {YARD: CURB, CURB: YARD}, {CURB: OTHER}):
                with self.subTest(leg=leg, change=change):
                    data = trace(p)
                    for n in leg:
                        data[2][n] = change.get(data[2][n], data[2][n])
                    self.assertIn("unexpected road, yard or stair transition", walk.score(p, data)["issues"])

    def test_extra_support_even_for_one_tick_fails(self):
        p = self.trip
        for mesh in (OTHER, YARD, "other_house", None):
            with self.subTest(mesh=mesh):
                data = trace(p)
                data[2][p["start"] + 20] = mesh
                issues = walk.score(p, data)["issues"]
                self.assertIn("unexpected road, yard or stair transition", issues)
                if mesh != YARD:
                    self.assertIn("unexpected floor mesh", issues)

    def test_walking_mode_and_collision_still_required(self):
        p = self.trip
        data = trace(p)
        data[1][p["start"] + 21] = "MOVE_Falling"
        data[3][p["reverse"] - 1] = False
        issues = walk.score(p, data)["issues"]
        self.assertIn("lost walkable support", issues)
        self.assertIn("collision off", issues)


if __name__ == "__main__":
    unittest.main()
