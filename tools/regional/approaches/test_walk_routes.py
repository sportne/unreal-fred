"""Run python -B tools/regional/approaches/test_walk_routes.py. No UE installation required."""

import math
import unittest

import walk_routes as routes

DOOR = {
    "ray": {"impact": [100, 0, 110]},
    "surfaces": {"15": {"impact": [85, 0, 30]}},
    "expected": "/Game/R11E/SM_Collision_0123.SM_Collision_0123",
}
TURN = {
    "status": "fit",
    "kind": "turn",
    "steps": 1,
    "step_station_m": 3,
    "toe": [0, 0, 10.15],
    "via": [-2, 0, 10],
    "end": [-2, -2, 10],
    "sidewalk": [-2, -2.6, 10],
}
PATH = "/Game/R11Paths/SM_Path_0123"


def plan(row=TURN, full=False):
    trips, commands, _ = routes.plan({"a": row}, {"a": {"control": False}}, {"a": DOOR}, full)
    return trips["a"], commands


def trace(trip, path=PATH):
    """Synthetic positions with a 15 cm step on the first leg and another at the toe."""
    xyz, modes, floors, collision = {}, {}, {}, {}
    for i, leg in enumerate(trip["legs"]):
        collision[leg.start - 1] = collision[leg.end] = True
        d = leg.target - leg.origin
        for n in range(leg.start, leg.end + 1):
            # Match the scheduler's net six ticks for acceleration and braking.
            advance = min(abs(d), max(0, n - leg.start - 6) * trip["speed"] / routes.HZ)
            p = leg.origin + d * advance / abs(d)
            station = leg.station + (advance if i < 2 else -advance)
            height = (station >= 160) * 15 + (station >= 460) * 15
            xyz[n] = p.real, p.imag, 90.15 + height
            if n % routes.FLOOR_INTERVAL:
                continue
            modes[n] = "MOVE_Walking"
            floors[n] = "yard" if station < 60 else path if station < 460 else trip["owner"]
    return xyz, modes, floors, collision


class Routes(unittest.TestCase):
    def test_use_actual_straight_walk_or_cross_yard_on_trial_line(self):
        trial = {"a": TURN, "b": TURN}
        straight = dict(
            TURN, via=None, kind="straight", steps=0, end=[-2, 0, 10], sidewalk=[-2.6, 0, 10]
        )
        old = {"a": straight, "b": {"status": "hold"}}
        roster = {"a": {"control": False}, "b": {"control": True}}
        selected = routes.select_routes(trial, trial, old, roster)
        trips, _, _ = routes.plan(selected, roster, {"a": DOOR, "b": DOOR}, False)
        self.assertEqual(trips["a"]["legs"][0].origin, -260)
        self.assertEqual(trips["b"]["legs"][0].origin, -200 + 260j)
        self.assertEqual(len(trips["a"]["legs"]), 2)
        self.assertEqual(len(trips["b"]["legs"]), 4)
        with self.assertRaisesRegex(ValueError, "roster disagree"):
            routes.select_routes(trial, trial, trial, roster)

    def test_measure_control_grade_without_requiring_trial_step(self):
        old = {k: v for k, v in TURN.items() if k not in ("steps", "step_station_m")}
        selected = routes.select_routes(["a"], {"a": TURN}, {"a": old}, {"a": {"control": False}})
        trip, _ = plan(selected["a"])
        self.assertEqual(trip["step"], 160)
        self.assertFalse(trip["raised"])
        self.assertNotIn("step_station_m", old)
        sample = trace(trip)
        xyz = sample[0]
        for frame, (x, y, z) in xyz.items():
            if 40 <= y <= 140:
                xyz[frame] = x, y, 90.15
        report = routes.score(trip, sample, True)
        self.assertEqual(report["rise_across_step_80cm"], [0, 0])
        self.assertEqual(report["issues"], [])

    def test_turn_with_step_and_return(self):
        for full in (False, True):
            trip, schedule = plan(full=full)
            self.assertEqual(len(trip["legs"]), 4)
            self.assertEqual(trip["limits"], (60, 460))
            self.assertEqual(sum(":BugItGo " in s for s in schedule), 1)
            self.assertEqual(
                [s.split()[1] for s in schedule if ":Input.+key" in s], ["A", "W", "S", "D"]
            )
            report = routes.score(trip, trace(trip), True)
            self.assertEqual(report["issues"], [])
            self.assertEqual(report["max_tick_z_cm"], 15)
            self.assertEqual(report["rise_across_step_80cm"], [15, 15])
            self.assertEqual(report["turns"], 1)
            self.assertTrue(min(report["path_contacts"]))
            self.assertEqual([list(c) for c in report["interior_support"]], [[PATH], [PATH]])

    def test_spur_includes_existing_driveway_beyond_cap(self):
        spur = dict(
            TURN,
            kind="spur",
            sidewalk=None,
            driveway_anchor=[-2, -2.7, 10],
            onward_sidewalk=[-5, -2.7, 10],
        )
        trip, _ = plan(spur)
        self.assertEqual(trip["limits"], (370, 770))
        self.assertEqual([leg.target for leg in trip["legs"][:3]], [-200 + 270j, -200, 66])
        self.assertEqual(trip["legs"][-1].target, -500 + 270j)

    def test_diagonal_vector_and_straight_joint(self):
        row = dict(TURN, kind="diagonal", via=None, end=[-2, 1, 10], sidewalk=[-2.6, 1.3, 10])
        trip, commands = plan(row)
        first = str(trip["legs"][0].start)
        keys = {s.split()[1]: float(s.split()[2]) for s in commands if s.startswith(first + ":Input.+")}
        self.assertEqual(set(keys), {"W", "D"})
        self.assertAlmostEqual(math.hypot(*keys.values()), 1 / 3, places=6)
        self.assertAlmostEqual(keys["D"] / keys["W"], 0.5, places=6)
        straight, _ = plan(dict(row, end=[-2, 0, 10], sidewalk=[-2.6, 0, 10]))
        self.assertEqual(len(straight["legs"]), 2)

    def test_controls_and_missing_starts(self):
        hold = {"status": "hold"}
        roster = {"a": {"control": False}, "b": {"control": True}}
        trips, _, _ = routes.plan({"a": TURN, "b": hold}, roster, {"a": DOOR, "b": DOOR}, False)
        self.assertEqual(set(trips), {"a"})
        with self.assertRaisesRegex(ValueError, "Missing"):
            plan(dict(TURN, sidewalk=None))

    def test_yard_is_walkable_but_does_not_count_as_path(self):
        trip, _ = plan()
        yard = trace(trip, "yard")
        self.assertEqual(routes.score(trip, yard, False)["issues"], [])
        self.assertIn("unexpected path support", routes.score(trip, yard, True)["issues"])
        sample = trace(trip)
        self.assertIn("unexpected path support", routes.score(trip, sample, False)["issues"])
        sample[2][trip["legs"][0].start + 50] = "yard"
        self.assertEqual(routes.score(trip, sample, True)["issues"], ["wrong interior support"])

    def test_missing_riser_even_when_support_mesh_is_right(self):
        trip, _ = plan()
        sample = trace(trip)
        xyz = sample[0]
        for frame, (x, y, z) in xyz.items():
            if 40 <= y <= 140:
                xyz[frame] = x, y, 90.15
        self.assertIn("missed raised landing", routes.score(trip, sample, True)["issues"])

    def test_steep_existing_grade_is_not_step_evidence(self):
        trip, _ = plan()
        sample = trace(trip)
        xyz = sample[0]
        for frame, (x, y, z) in xyz.items():
            if 50 <= y <= 150:
                xyz[frame] = x, y, 90.15 + (150 - y) * 0.15
        report = routes.score(trip, sample, True)
        self.assertEqual(report["rise_across_step_80cm"], [12, 12])
        self.assertEqual(report["height_profile_every_20cm"], [[0, 3, 6, 9, 12]] * 2)
        self.assertEqual(report["issues"], ["missed raised landing"])

    def test_detects_collision_loss_and_blockage(self):
        trip, _ = plan()
        sample = trace(trip)
        xyz, modes, floors, collision = sample
        first, door = trip["legs"][:2]
        collision[first.end] = False
        modes[first.start + 4] = "MOVE_Falling"
        floors[door.end - door.end % routes.FLOOR_INTERVAL] = "yard"
        for n in range(first.start + 30, first.start + 40):
            xyz[n] = xyz[first.start + 30]
        xyz[first.end] = -170, 0, 105.15
        issues = routes.score(trip, sample, True)["issues"]
        for issue in (
            "collision off",
            "lost walkable support",
            "wrong landing",
            "left route",
            "missed turn or return",
            "stalled during cruise",
            "movement discontinuity",
        ):
            self.assertIn(issue, issues)


if __name__ == "__main__":
    unittest.main()
