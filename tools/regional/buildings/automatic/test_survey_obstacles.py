"""A rounded inventory sliver can block space without becoming a building."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from automatic import survey as s


class InventoryObstacle(unittest.TestCase):
    part = dict(
        source_feature="edge", kind="part", parent="B:house", addresses=[],
        area_m2=0.0, footprint_local=[[0, 0], [1, 2], [0, 0], [0, 0]],
    )

    def test_exclusion_covers_rounding_cells_but_not_the_bounding_box(self):
        shape, exclusion = s._inventory_obstacle(self.part, {"house": {}}, {})
        self.assertTrue(exclusion and shape.is_valid)
        for x, y in [(0, 0), (1, 2)]:
            self.assertTrue(shape.covers(s.sh.box(x-.005, y-.005, x+.005, y+.005)))
        self.assertFalse(shape.covers(s.sh.Point(1, 0)))
        with self.assertRaisesRegex(ValueError, "Invalid outline"):
            s._outline({"footprint": self.part["footprint_local"]})

    def test_ambiguous_or_owned_geometry_stays_invalid(self):
        for change, plans, owners in [
            (dict(kind="building"), {}, {}),
            (dict(addresses=["1 Main"]), {}, {}),
            (dict(parent=None), {}, {}),
            (dict(area_m2=0.1), {}, {}),
            (dict(footprint_local=[[0, 0]] * 4), {}, {}),
            (dict(footprint_local=[[0, 0], [1, 1], [1, 0], [0, 1], [0, 0]]), {}, {}),
            ({}, {"edge": {}}, {}),
            ({}, {}, {"edge": {"near": [1]}}),
        ]:
            with self.subTest(change=change, plans=plans, owners=owners):
                shape, exclusion = s._inventory_obstacle(
                    self.part | change, {"house": {}} | plans, owners
                )
                self.assertFalse(exclusion)
                self.assertFalse(shape.is_valid)

    @unittest.skipUnless(
        (s.ROLLOUT / "R3/grade/index.json").exists()
        and (s.ROOT / "Saved/phase4c/work/ept_d9_0_play.npy").exists(),
        "Requires local regional source caches",
    )
    def test_winchester_keeps_the_same_obstacle_in_all_three_frames(self):
        ids = {"VGIN:2317280", "VGIN:2312551", "VGIN:2312547"}
        rows = s.load(s.HERE.parent / "production/Core/batch.json")["sites"]
        sites = s.survey(r for r in rows if r["id"] in ids)
        self.assertEqual(set(sites), ids)
        for key, site in sites.items():
            with self.subTest(owner=key):
                self.assertNotIn("hold", site)
                linked = key == "VGIN:2312547"
                parts = site["auxiliary" if linked else "neighbors"]
                edge, = [p for p in parts if p["id"] == "VGIN:2312549"]
                self.assertIn("exclusion", edge)
                self.assertEqual(edge["linked"], linked)
                self.assertFalse(edge["has_owner"])
                poly = s.sh.Polygon([s.world(site, [*p, 0])[:2] for p in edge["footprint"]])
                self.assertTrue(poly.is_valid)
                for x, y in [(-356.22, -105.89), (-357.16, -103.99)]:
                    self.assertTrue(poly.covers(s.sh.box(x-.005, y-.005, x+.005, y+.005)))
