"""Engine-independent controls for the downtown geometry and walk checks."""

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import access_walk
import ue_access


def flat(a, b, capsule=False):
    if a[:2] != b[:2]:
        return None
    return dict(actor="pavement", tag="", z=0, normal=1,
                distance=a[2] - (ue_access.HALF if capsule else 0))


class DowntownChecks(unittest.TestCase):
    stations = [(x, 0, 0) for x in range(0, 201, 10)]

    def test_continuous(self):
        result = ue_access.route(flat, self.stations, None)
        self.assertEqual(result["max_step"], 0)
        self.assertEqual(result["samples"], len(self.stations))

    def test_seam_needs_both_edges_and_capsule_support(self):
        for gap in (0, 2):
            def trace(a, b, capsule=False):
                if abs(a[0]-100) <= gap and not capsule:
                    return None
                return flat(a, b, capsule)
            if not gap:
                self.assertEqual(ue_access.route(trace, self.stations, None)["seam_checks"], [10])
            else:
                with self.assertRaisesRegex(ValueError, "Unsupported"):
                    ue_access.route(trace, self.stations, None)

    def test_barrier_and_low_headroom(self):
        for kind in ("Blocked", "Capsule support"):
            def trace(a, b, capsule=False):
                if capsule and (a[0] != b[0]) == (kind == "Blocked"):
                    return {"distance": 0}
                return flat(a, b, capsule)
            with self.assertRaisesRegex(ValueError, kind):
                ue_access.route(trace, self.stations, None)

    def test_solid_requires_correct_owner_and_real_capsule_stop(self):
        data = dict(owner="A", center=(0, 0, 0), height=60, direction=(1, 0))

        def trace(a, b, capsule=False):
            return dict(actor="A", tag="DT_Street", distance=40 if capsule else 74)

        self.assertEqual(ue_access.fixture(trace, data)["stop"], 40)
        with self.assertRaises(ValueError):
            ue_access.fixture(trace, dict(data, owner="B"))
        with self.assertRaises(ValueError):
            ue_access.fixture(lambda a, b, capsule=False: trace(a, b), data)

    def test_support_on_vertical_obstruction(self):
        def raised(a, b, capsule=False):
            if capsule and a[:2] == b[:2]:
                return dict(distance=8, normal=0, tag="", point=[0,0,40])
            return flat(a, b, capsule)
        with self.assertRaisesRegex(ValueError, "Capsule support"):
            ue_access.route(raised, self.stations, None)

    def test_walk_steps_onto_sill_and_stops_at_recessed_leaf(self):
        rows = {name: dict(start=(0, 0, 0), end=(195, 0, 0))
                for name in (*access_walk.OPEN, *access_walk.CLOSED)}
        for key in access_walk.CLOSED:
            rows[key].update(door_distance=139, stop=46.66)
        blockers = {key: dict(start=(0, 0, 0), center=(150, 0, 0), direction=(1, 0), stop=40)
                    for key in access_walk.SOLIDS}
        probe = dict(routes=rows, blockers=blockers)
        trips, _, _ = access_walk.schedule(probe, probe, 150)
        door = trips[access_walk.CLOSED[0]]
        self.assertEqual(door["distance"], 300)
        self.assertEqual(door["stop"] - door["start"], 120 + 32)
        self.assertEqual(door["end"] - door["reverse"], 120 + 6 + 32)
        self.assertEqual(trips[access_walk.OPEN[0]]["distance"], 195)
        self.assertEqual(trips[access_walk.SOLIDS[0]]["distance"], 105)

    def test_walker(self):
        row = dict(start=1, stop=41, reverse=50, end=90, x=0, y=0, z=0, distance=100,
                   ux=1, uy=0, speed=150, open=False)
        frames = range(1, 91)
        xyz = {i: (2.5 * min(i-1, 40, 90-i), 0, 90) for i in frames}
        modes = dict.fromkeys(frames, "MOVE_Walking")
        floors = dict.fromkeys(frames, "slab")
        collision = {0:True, 49:True, 90:True}
        trace = xyz, modes, floors, collision
        self.assertFalse(access_walk.score(row, trace)["issues"])
        roof = {i:(x, y, 9000) for i,(x,y,z) in xyz.items()}
        wrong = roof, modes, dict.fromkeys(frames, "/Game/WrongRoof"), collision
        self.assertIn("wrong starting grade", access_walk.score(row, wrong)["issues"])
        self.assertIn("unexpected blocker position", access_walk.score(dict(row, distance=85), trace)["issues"])
        self.assertIn("missed open route", access_walk.score(dict(row, open=True, distance=130), trace)["issues"])
        modes[20] = "MOVE_Falling"
        self.assertIn("lost walkable support", access_walk.score(row, trace)["issues"])
        collision[49] = False
        self.assertIn("collision disabled or unconfirmed", access_walk.score(row, trace)["issues"])


if __name__ == "__main__":
    unittest.main()
