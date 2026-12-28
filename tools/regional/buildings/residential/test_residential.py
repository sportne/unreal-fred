"""Cross-check residential reuse, street cues, wall openings and approach placement."""

import json
import math
import sys
import unittest
from copy import deepcopy
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from residential import build, fronts, house_sites


class ResidentialStudy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = json.loads((build.HERE / "buildings.json").read_bytes())
        cls.sites = {s["ref"]: s for s in house_sites.load_sites().values()}
        cls.fits = {
            ref: build.assemble(s, cls.rows[s["id"]]) for ref, s in cls.sites.items()
        }

    def record(self, ref):
        return deepcopy(self.rows[self.sites[ref]["id"]])

    def test_keep_the_same_openings_in_both_tiers(self):
        for ref, data in self.fits.items():
            design = data["design"]
            openings = [*design["windows"], *design["doors"]]
            for tier in ("economy", "detailed"):
                with self.subTest(ref=ref, tier=tier):
                    parts = {p["id"]: p for p in data[tier]}
                    self.assertEqual(len(parts), len(data[tier]))
                    for opening in openings:
                        p = parts[opening["id"]]
                        self.assertEqual(p["loc"], opening["loc"])
                        self.assertEqual(p["yaw"], opening["yaw"])
                        self.assertEqual(p["site"], data["site"]["id"])

    def test_wall_panels_leave_real_openings(self):
        for ref, data in self.fits.items():
            design = data["design"]
            parts = data["detailed"]
            for o in [*design["windows"], *design["doors"]]:
                if "/wall/" not in o["id"]:
                    continue
                # Test the full aperture on its own skewed wall in local coordinates.
                wall = o["id"].rsplit("/", 2)[0] + "/"
                panels = [
                    p
                    for p in parts
                    if p["id"].startswith(wall) and p["mesh"] == "wall_unit"
                ]
                self.assertTrue(panels, o["id"])
                x, y, z = o["loc"]
                t = math.radians(o["yaw"])
                for p in panels:
                    a, b, c = p["loc"]
                    u = (a - x) * math.cos(t) + (b - y) * math.sin(t)
                    w = o["width"] / 2
                    over = min(w, u + p["scale"][0]) - max(-w, u)
                    vertical = min(z + o["height"], c + p["scale"][2]) - max(z, c)
                    self.assertLess(min(over, vertical), 0.002, (ref, o["id"], p["id"]))

    def test_recessed_leaves_and_glass(self):
        for data in self.fits.values():
            for tier in ("economy", "detailed"):
                for p in data[tier]:
                    if not p["mesh"].startswith("joinery_"):
                        continue
                    mesh = data["definitions"][p["mesh"]]
                    depths = [
                        v[1]
                        for mat, points, *_ in mesh
                        if mat in ("door", "glass")
                        for v in points
                    ]
                    self.assertTrue(depths)
                    self.assertGreater(min(depths), 0.09, p["id"])
                    self.assertTrue(
                        any(
                            mat == "trim"
                            and min(v[1] for v in pts) == 0
                            and max(v[1] for v in pts) > 0.09
                            for mat, pts, *_ in mesh
                        )
                    )

    def test_light_panels_have_recessed_fields(self):
        data = self.fits["H01"]
        entry = data["design"]["doors"][0]
        leaf = next(p for p in data["economy"] if p["id"] == entry["id"])
        parts = data["definitions"][leaf["mesh"]]
        fields = [
            pts
            for slot, pts, _ in parts
            if slot == "door" and all(0.15 < y < 0.17 for _, y, _ in pts)
        ]
        self.assertEqual(len(fields), 6)
        self.assertTrue(
            all(
                any(y < 0.14 for _, y, _ in pts) and any(y > 0.15 for _, y, _ in pts)
                for slot, pts, _ in parts
                if slot == "iron"
            )
        )

    def test_inset_trim_turns_the_corner(self):
        data = self.fits["H19"]
        for tier, courses in [
            ("economy", ["frieze"]),
            ("detailed", ["frieze", "bead", "crown"]),
        ]:
            parts = {p["id"].split("/", 1)[1]: p for p in data[tier]}
            for course in courses:
                front = parts["wall/0/" + course]
                end = parts["wall/return/" + course]
                self.assertAlmostEqual(front["loc"][0], end["loc"][0], places=4)

    def test_move_rowhouse_entry_with_stair_and_path(self):
        row = self.record("H01")
        row["observations"]["rows"][0] = [["door", 0.265], ["window", 0.733]]
        row["house"]["finishes"]["leaf"] = "pine"
        data = build.assemble(self.sites["H01"], row)
        plan = data["design"]
        door = plan["doors"][0]
        self.assertLess(door["loc"][0], data["site"]["frontage"] / 2)
        self.assertEqual(door["loc"][0], plan["approach"]["stair_x"])
        self.assertEqual(door["loc"][0], plan["approach"]["walk_x"])
        self.assertEqual(plan["finishes"]["leaf"], "pine")
        self.assertEqual(plan["roof"], self.fits["H01"]["design"]["roof"])

    def test_wraparound_and_projecting_triples(self):
        plan = self.fits["H11"]["design"]
        self.assertEqual(plan["approach"]["owner"], self.sites["H11"]["porch"]["id"])
        self.assertIn("balcony", [d["kind"] for d in plan["doors"]])
        for i in (0, 1):
            windows = [
                w
                for w in plan["windows"]
                if w.get("kind") == "triplet" and w["level"] == i
            ]
            self.assertEqual(len(windows), 3)
            self.assertTrue(all(w["loc"][1] < -1 for w in windows))
            self.assertGreater(windows[1]["height"], windows[0]["height"])

    def test_inset_and_attic_use_separate_planes(self):
        plan = self.fits["H19"]["design"]
        self.assertEqual(
            [w["loc"][1] for w in plan["windows"] if w["side"] == "front"], [2, 2, 0]
        )
        self.assertEqual(plan["doors"][0]["loc"][1], 0)
        plan = self.fits["H20"]["design"]
        for level in (0, 1):
            windows = [
                w
                for w in plan["windows"]
                if w["side"] == "front" and w["level"] == level
            ]
            self.assertEqual(len(windows), 4)
            self.assertTrue(all((w["loc"][1] > 0) == bool(level) for w in windows))
        self.assertEqual(plan["approach"]["owner"], self.sites["H20"]["porch"]["id"])
        side = next(d for d in plan["doors"] if d["kind"] == "side_door")
        self.assertAlmostEqual(
            side["loc"][1], plan["approach"]["side"]["toe"][1], delta=0.10
        )
        # A straight walk ends at the break in the modeled Prince Edward sidewalk.
        path = plan["approach"]
        a, b = self.sites["H20"]["walk_gaps"][0]
        self.assertTrue(a < path["stair_x"] < b)
        self.assertLess(path["walk_x"] + (path["right"] - path["left"]) / 2, a)

    def test_exclude_angled_neighbor_at_edge_of_sash(self):
        neighbor = {
            "id": "adjacent",
            "footprint": [[0.44, -2.05], [3, -3], [3, -4], [0.44, -4]],
        }
        with self.assertRaisesRegex(ValueError, "clearance"):
            fronts._clear({"neighbors": [neighbor]}, (0, 0, 1), 0, 1.1)
        fronts._clear({"neighbors": [neighbor]}, (-2, 0, 1), 0, 1.1)

    def test_require_compatible_sources(self):
        with self.assertRaisesRegex(ValueError, "Reference mismatch"):
            build.profile(self.sites["H20"], self.record("H19"))
        with self.assertRaisesRegex(ValueError, "Wrong comparator"):
            build.assemble(self.sites["H20"], self.record("H20"), [{"site": "wrong"}])
        row = self.record("H01")
        row["house"]["sides"][0]["edge"] = 99
        with self.assertRaisesRegex(ValueError, "indices"):
            build.assemble(self.sites["H01"], row)
        row = self.record("H01")
        row["observations"]["rows"][0][0][0] = "door"
        with self.assertRaisesRegex(ValueError, "primary entrance"):
            build.profile(self.sites["H01"], row)
