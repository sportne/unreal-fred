"""Synthetic regressions for inward wall adjustments and porch edges."""

import sys
from pathlib import Path
from unittest import TestCase

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from automatic import generate_plan as plan
from automatic.test_generator import street
import shapely as sh


class PorchEdge(TestCase):
    def site(self, width=0.55, end=2.2):
        site = street(width=8 + width, depth=12)
        site["envelope"] = [
            [0, 0], [8 + width, 0], [8 + width, end], [8, end], [8, 12], [0, 12]
        ]
        site["roof_points"] = [
            [x, y, 2.9 if y < 1.8 else 6.3]
            for x in (2, 4, 6, 7.6) for y in (0.6, 1.5, 1.9, 2.4, 3.2, 5, 9)
        ]
        return site

    def test_only_remove_the_unsampled_tip_beside_a_low_full_porch(self):
        site = self.site()
        decisions = {}
        boxes = plan.rooms(site, {"porch": "full"}, plan.obstacles(site), decisions)
        self.assertEqual(boxes, [[0, 1.8, 8, 12]])
        self.assertEqual(decisions["omitted_porch_tip_m"], [8, 0, 8.55, 2.2])
        self.assertEqual(decisions["outline_iou"], 0.9876)
        self.assertEqual(site, self.site())

    def test_preserve_wider_deeper_sampled_and_uncertain_wings(self):
        sampled, high, sparse = self.site(), self.site(), self.site()
        sampled["roof_points"].append([8.3, 1, 6.2])
        high["roof_points"].append([7.7, 1, 6.2])
        sparse["roof_points"] = [p for p in sparse["roof_points"] if p[0] < 7]
        for site, porch, decisions in (
            (self.site(width=0.8), "full", {}),
            (self.site(end=3.1), "full", {}),
            (sampled, "full", {}), (high, "full", {}), (sparse, "full", {}),
            (self.site(), "unknown", {}), (self.site(), "full", {"porch_id": "linked"}),
        ):
            with self.subTest(porch=porch, site=site):
                boxes = plan.rooms(site, {"porch": porch}, plan.obstacles(site), decisions)
                self.assertEqual(len(boxes), 2)
                self.assertNotIn("omitted_porch_tip_m", decisions)


class InwardClearance(TestCase):
    def setUp(self):
        self.site = street(width=8, depth=12)

    def fit(self, blocked):
        boxes, iou = plan._rooms(self.site, blocked)
        self.assertEqual((boxes, iou), plan._rooms(self.site, blocked.reverse()))
        shape = sh.union_all([sh.box(*box) for box in boxes])
        self.assertTrue(sh.Polygon(self.site["envelope"]).covers(shape))
        self.assertEqual(shape.intersection(blocked).area, 0)
        self.assertGreater(iou, 0.94)
        return boxes

    def test_long_skewed_edge_stops_at_the_farthest_point(self):
        blocked = sh.Polygon([(1, 12), (7, 11.72), (7, 13), (1, 13)])
        self.assertEqual(self.fit(blocked), [[0, 0, 8, 11.718]])

    def test_long_edge_and_thin_return_move_independently(self):
        blocked = sh.box(7.74, 7, 9, 13).union(sh.box(5, 11.99, 9, 13))
        self.assertEqual(self.fit(blocked), [[0, 0, 7.738, 11.988]])

    def test_oblique_tip_moves_shared_side_station(self):
        self.site["envelope"] = [[0, 0], [8, 0], [8, 7], [5, 7], [5, 12], [0, 12]]
        blocked = sh.Polygon([(0.01, 0), (0.04, 0.56), (0.04, -1)])
        boxes = self.fit(blocked)
        self.assertEqual(boxes, [[0.042, 0, 8, 7], [0.042, 7, 5, 12]])

    def test_short_return_is_independent_of_a_different_wall(self):
        corner = sh.box(-1, 11.6, 0.02, 13).union(sh.box(-1, 11.99, 0.65, 13))
        blocked = corner.union(sh.box(7.88, 2, 9, 6))
        box, = self.fit(blocked)
        self.assertEqual(box[2], 7.878)
        self.assertTrue(0.02 < box[0] <= 0.05 and 11.95 <= box[3] < 11.99)

    def test_reject_deep_short_disconnected_and_broad_return(self):
        wall = sh.box(7.74, 7, 9, 13)
        for blocked in (
            sh.box(7.69, 7, 9, 13),
            sh.box(7.74, 7, 9, 7.6),
            wall.union(sh.box(7.93, 2, 7.97, 3)),
            wall.union(sh.box(5, 11.93, 9, 13)),
        ):
            with self.subTest(blocked=blocked), self.assertRaisesRegex(
                ValueError, "Squared walls would enter a neighbor"
            ):
                plan._rooms(self.site, blocked)
