"""Pure checks for the Wolfe commandlet's route calculations."""

import math
import unittest

if __package__:
    from . import ue_probe as probe
    from . import walk
else:
    import ue_probe as probe
    import walk


def example(yaw=0):
    site = {
        "frame": {"origin": [3, -5, 12], "right": [0.8, 0.6]},
        "walk": [-3.2, -2],
        "curb_y": -3.4,
        "walk_material": "SiteSlab",
    }
    door = {
        "loc": [0, 0, 0],
        "side": "front" if yaw == 0 else "right",
        "yaw": yaw,
        "depth": 0.145,
        "landing": {"tread": 0.3},
    }
    landing = {
        "toe": [0, -1.5] if yaw == 0 else [1.5, 0],
        "extent": 1.3,
        "depth": 1.2,
        "steps": 2,
        "step": 0.16,
    }
    return probe.Entry(site, door, landing, "new")


class ContactTest(unittest.TestCase):
    def test_service_door_uses_transformed_right_wall(self):
        front, side = example(), example(90)
        self.assertEqual(side.origin, (300, 500, 200))
        self.assertEqual(side.start, 250)
        self.assertAlmostEqual(math.dist(side.at(100, 0, 0), front.at(0, 100, 0)), 0)
        self.assertAlmostEqual(
            math.dist(side.at(150, 0, 0), probe.xyz(side.site, 1.5, 0, 0)), 0
        )

    def test_round_foot_clears_nose_but_does_not_lift_over_whole_stair(self):
        floor = [0] * 10 + [18] * 5 + [36] * 5
        feet = list(probe.capsule_feet(floor, 5))
        self.assertEqual(feet[0], 0)
        self.assertAlmostEqual(feet[9], 36 - 34 + math.sqrt(34**2 - 25**2))
        self.assertLess(feet[10], 36)
        self.assertAlmostEqual(feet[7], 18 - 34 + math.sqrt(34**2 - 10**2))
        self.assertEqual(feet, list(reversed(list(probe.capsule_feet(floor[::-1], 5)))))

    def test_each_riser_uses_surface_below_it(self):
        e = example()

        def sample(a, b):
            out = sum((x - y) * d for x, y, d in zip(a, e.origin, e.out))
            z = 198.8 if out < 120 else 182.8 if out < 155 else 165
            return probe.Hit("shared", "new", (*a[:2], z), 1, a[2] - z, None)

        issues = []
        self.assertEqual(probe.stair_check(sample, e, issues), [16, 17.8])
        self.assertEqual(issues, [])

    def test_skewed_joint_checks_slab_and_paving_across_width(self):
        e = example()
        joint = [[-0.5, -1.96, 0], [0.1, -1.90, 0], [0.5, -1.98, 0]]

        def trace(a, b, material=False):
            dx, dy = (a[i] - e.origin[i] for i in (0, 1))
            out, side = 0.6 * dx + 0.8 * dy, 0.8 * dx - 0.6 * dy
            edge = 191 - 0.1 * side if side <= 10 else 188 + 0.2 * side
            if side > 40:
                edge += overrun
            if out < edge:
                return probe.Hit("house", "new", (*a[:2], 199 + lift), 1, 0, None)
            return probe.Hit("ground", "old", (*a[:2], 199), 1, 0, "MI_3M_SiteSlab")

        for overrun, lift, error in (
            (0, 0, None),
            (30, 0, "missing sidewalk"),
            (-8, 0, "missing paving"),
            (0, 4, "changes height"),
        ):
            issues = []
            edges, delta = probe.joint_check(trace, e, joint, issues)
            self.assertAlmostEqual(edges[0], 191)
            self.assertAlmostEqual(edges[48], 197.6)
            if error:
                self.assertIn(error, issues[0])
            else:
                self.assertFalse(issues)
                self.assertEqual(delta, 0)

    def sample_route(self, floor, edge=200):
        e = example()

        def trace(a, b, capsule=False):
            if a[:2] == b[:2]:
                mesh, z, up = floor(math.dist(a[:2], e.origin[:2]))
                return probe.Hit("shared", mesh, (*a[:2], z), up, 0, None)
            if capsule and math.dist(a[:2], b[:2]) < 6:
                return None
            dist = 34 if capsule else 68 if a[0] > b[0] else 35.8
            return probe.Hit("shared", "new", a, 1, dist, None)

        issues = []
        probe.route(trace, e, 0, issues, edge)
        return issues

    def test_floor_alone_cannot_pass_for_the_new_walk(self):
        issues = self.sample_route(lambda out: ("old", 198.8, 1))
        self.assertEqual(len(issues), 1)
        self.assertIn("wrong path support", issues[0])

    def test_route_follows_measured_edge_instead_of_nominal_walk(self):
        floor = lambda out: ("old" if out > 192 else "new", 198.8, 1)
        self.assertFalse(self.sample_route(floor, edge=192))
        self.assertIn("wrong path support", self.sample_route(floor, edge=200)[0])

    def test_clear_sweep_cannot_hide_ledge_or_steep_floor(self):
        self.assertFalse(self.sample_route(lambda out: ("new", 198.8, 1)))
        ledge = self.sample_route(lambda out: ("new", 145 if out > 150 else 198.8, 1))
        slope = self.sample_route(lambda out: ("new", 198.8, 0.68))
        self.assertIn("exceeds walker limit", ledge[0])
        self.assertIn("exceeds walker limit", slope[0])


class WalkTest(unittest.TestCase):
    def setUp(self):
        self.trip = {
            "start": 20,
            "stop": 85,
            "reverse": 105,
            "release": 145,
            "end": 157,
            "sx": 0,
            "sy": 0,
            "sz": 0,
            "ux": 1,
            "uy": 0,
            "length": 134,
            "path": 35,
            "speed": 150,
            "landing": 15,
            "ground": "slab",
            "owner": "house",
        }
        xyz, modes, floors, collision = {}, {}, {}, {19: True, 104: True, 157: True}
        for frame in range(20, 158):
            along = 2.5 * max(0, min(frame - 20, 40, 145 - frame))
            xyz[frame] = (along, 0, 90.15 + 0.15 * along)
            floors[frame] = "slab" if along < 25 else "house"
            modes[frame] = "MOVE_Walking"
        self.trace = xyz, modes, floors, collision

    def test_round_trip_and_each_direction_of_path_contact(self):
        self.assertFalse(walk.score(self.trip, self.trace)["issues"])
        for frame in (34, 131):
            self.trace[2][frame] = "slab"
            self.assertIn(
                "missed paved walk", walk.score(self.trip, self.trace)["issues"]
            )
            self.trace[2][frame] = "house"
        self.trace[2][40] = "slab"
        self.assertEqual(
            walk.score(self.trip, self.trace)["issues"],
            ["interrupted path or stair support"],
        )

    def test_wrong_pawn_state_or_landing(self):
        self.trace[3][19] = False
        self.trace[1][29] = "MOVE_Falling"
        self.trace[2][91] = "neighbour"
        issues = walk.score(self.trip, self.trace)["issues"]
        self.assertIn("collision off", issues)
        self.assertIn("lost walkable support", issues)
        self.assertIn("wrong landing", issues)


if __name__ == "__main__":
    unittest.main()
