"""Offline corner-clearance checks on a synthetic house with a rear wing."""

import sys
from copy import deepcopy
from pathlib import Path
from unittest import TestCase

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from automatic import generate_plan as plan
from automatic import generator
from automatic.test_generator import neighbor, street
import shapely as sh


def corner(depth=0.012):
    return sh.Polygon([
        (-1, 8), (depth, 8), (depth, 12 - depth),
        (4, 12 - depth), (4, 13), (-1, 13),
    ])


class CornerClearance(TestCase):
    def setUp(self):
        self.site = street(width=8, depth=12)
        self.site["envelope"] = [[0, 0], [8, 0], [8, 7], [5, 7], [5, 12], [0, 12]]

    def test_ordinary_single_edge_keeps_first_pass(self):
        blocked = sh.box(-1, 8, 0.012, 11)
        boxes, _ = plan._rooms(self.site, blocked)
        self.assertEqual(boxes, [[0.014, 0, 8, 7], [0.014, 7, 5, 12]])

    def test_shared_station_moves_both_rooms_inward(self):
        blocked = corner()
        boxes, iou = plan._rooms(self.site, blocked)
        self.assertEqual((boxes, iou), plan._rooms(self.site, blocked.reverse()))
        front, rear = boxes
        self.assertEqual(front[0], rear[0])
        self.assertEqual(front[1:], [0, 8, 7])
        self.assertEqual(rear[1:3], [7, 5])
        shape = sh.union_all([sh.box(*box) for box in boxes])
        self.assertTrue(sh.Polygon(self.site["envelope"]).covers(shape))
        self.assertGreaterEqual(shape.distance(blocked), 0.002)
        self.assertGreater(iou, 0.99)

    def test_reject_deep_or_independent_conflict(self):
        # This tiny freestanding obstruction would disappear when moving
        # the entire station. It has no matching contact at the corner.
        extra = sh.box(0.004, 2, 0.005, 3)
        for blocked in (corner(0.051), corner().union(extra)):
            with self.subTest(blocked=blocked), self.assertRaisesRegex(
                ValueError, "Squared walls would enter a neighbor"
            ):
                plan._rooms(self.site, blocked)

    def test_first_pass_counts_against_shift_limit(self):
        blocked = corner(0.04).union(sh.box(-1, 2, 0.03, 4))
        # The front room's clipped edge already cost 32 mm on this
        # station. A second 40+ mm shift would exceed the total limit.
        rooms = [[0.0, 0.0, 8.0, 7.0], [0.0, 7.0, 5.0, 12.0]]
        self.assertEqual(plan._clear(rooms, blocked)[1][0], 0.032)
        with self.assertRaisesRegex(ValueError, "Squared walls would enter a neighbor"):
            plan._rooms(self.site, blocked)

    def test_clearance_cannot_override_entrance_restrictions(self):
        self.site["neighbors"] = [neighbor(list(corner().exterior.coords))]
        original = deepcopy(self.site)
        model = generator.generate(self.site)
        self.assertNotIn("hold", model)
        self.assertEqual(model, generator.assemble(self.site, model["record"]))
        self.assertEqual(original, self.site)
        held = generator.generate(dict(self.site, eligible_sides=[]))
        self.assertIn("No clear entrance", held["hold"])
