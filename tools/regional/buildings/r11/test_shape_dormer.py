"""Exercise automatic roof openings on a rotated synthetic house."""

import unittest
from copy import deepcopy

from shape_dormer import add_dormer

# isort: split
from assembly import assemble
from fit import ROLLOUT
from inspect_fit import inspect_fit, sh


def grade(points):
    return [10] * len(points)


def house(kind="hip", rise=3.2):
    ring = [[0, 0], [9, 0], [9, 20], [0, 20]]
    plan = {
        "id": "sample",
        "footprint": [[90 - y, 20 + x] for x, y in ring],
        "front": 0,
        "access": {"door": [90, 24.5], "destination": [98, 24.5]},
    }
    mass = {
        "outline": ring,
        "boxes": [[0, 0, 9, 20]],
        "eave": 16.5,
        "levels": 2,
        "roofs": [{"kind": kind, "axis": "y", "peak": 16.5 + rise, "eave": 16.5}],
    }
    rows, entry = assemble(plan, mass, grade, sh.Polygon())
    return {"plan": plan}, {"mass": mass, "entry": entry}, rows


class RoofOpenings(unittest.TestCase):
    def test_defer_unsupported_fits(self):
        for kind, rise, cue, state in [
            ("hip", 2.5, {}, "no cue"),
            ("hip", 2.5, {"dormer": 2}, "held"),
            ("hip", 1.7, {"dormer": 3}, "held"),
            ("hip", 2.5, {"attic_pair": True}, "held"),
            ("gable", 2.0, {"attic_pair": True}, "held"),
            ("gable", 3.2, {"dormer": 3}, "held"),
        ]:
            args = house(kind, rise)
            rows, note = add_dormer(*args, cue)
            self.assertEqual(state, note["status"])
            self.assertIs(rows, args[2])

    @unittest.skipUnless((ROLLOUT / "R9/kit/transfer.json").exists(), "requires the local R9 kit")
    def test_joins_returns_and_repeat(self):
        for kind, cue, count in [
            ("hip", {"dormer": 3}, 3),
            ("gable", {"attic_pair": True}, 2),
        ]:
            with self.subTest(kind=kind):
                args = house(kind)
                before = deepcopy(args)
                rows, note = add_dormer(*args, cue)
                self.assertEqual(args, before)
                self.assertEqual(note["status"], "added")
                self.assertEqual(add_dormer(*args[:2], rows, cue), (rows, {"status": "existing"}))
                lights = [p for p in rows if p["mesh"] == "r9_sash" and p not in args[2]]
                self.assertEqual(len(lights), count)
                self.assertAlmostEqual(sum(p["loc"][1] for p in lights) / count, 24.5)
                checks = inspect_fit(rows, sh.Polygon(), grade)
                self.assertEqual(checks["issues"] + checks["warnings"], [], checks)
                # Removing the cap or central panel must still flag a gap.
                removed = "/dormer/hip" if kind == "hip" else "/attic/front/panel/0/0"
                broken = [p for p in rows if not p["id"].endswith(removed)]
                self.assertTrue(inspect_fit(broken, sh.Polygon(), grade)["eave_gap_samples"])
