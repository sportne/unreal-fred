"""Check reference-constrained roofs on synthetic plans in the kit frame."""

import json
import unittest
from copy import deepcopy

from shape_roofs import finish, lower_rear, np, refine, sh

# isort: split
import assembly


def example(boxes, xyz=()):
    poly = sh.union_all([sh.box(*r) for r in boxes]).simplify(0)
    ring = list(sh.orient_polygons(poly).exterior.coords[:-1])
    start = ring.index((0.0, 0.0))
    ring = [list(p) for p in ring[start:] + ring[:start]]
    plan = {"footprint": ring, "front": 0, "ground": 10, "id": "test"}
    mass = {"outline": ring, "boxes": boxes, "eave": 16.5, "levels": 2}
    return {"plan": plan, "xyz": xyz}, mass


class RoofShapes(unittest.TestCase):
    def fit(self, record, mass, **cue):
        before = deepcopy(mass)
        new, notes = refine(record, mass, {"ridge": "auto"} | cue)
        self.assertEqual(before, mass)
        self.assertEqual(new["outline"], mass["outline"])
        self.assertEqual(new["peak"], max(r["peak"] for r in new["roofs"]))
        self.assertTrue(all(r["peak"] > r["eave"] == mass["eave"] for r in new["roofs"]))
        json.dumps([new, notes], allow_nan=False)
        rows, _ = assembly.assemble(record["plan"], new, lambda pts: [10] * len(pts), sh.Polygon())
        return new, rows, notes

    def test_rotated_hip_with_canopy(self):
        x, y = np.mgrid[0.25:8:0.5, 0.25:12:0.5].reshape(2, -1)
        z = 16.5 + 2.6 * np.minimum(np.minimum(x, 8 - x) / 4, np.minimum(y, 12 - y) / 3.8)
        xyz = np.column_stack((80 - y, 30 + x, z))
        record, mass = example([[0, 0, 8, 12]], np.vstack([xyz, xyz[::2] + [0, 0, 7]]))
        record["plan"]["footprint"] = [[80 - b, 30 + a] for a, b in mass["outline"]]
        new, rows, notes = self.fit(record, mass, roof="hip", ridge="perpendicular")
        self.assertAlmostEqual(new["peak"], 19.1, delta=0.05)
        self.assertEqual(new["roofs"][0]["support"], len(x))
        self.assertEqual(notes, [])
        self.assertTrue(any(r["mesh"] == "r9_hip" for r in rows))

    def test_coplanar_caps(self):
        new, rows, _ = self.fit(*example([[0, 0, 10, 8], [4, 3, 12, 10]]), roof="flat")
        caps = [r["scale"] for r in rows if r["id"].endswith("/cap")]
        self.assertAlmostEqual(sum(w * d for w, d, _ in caps), sh.Polygon(new["outline"]).area)
        self.assertTrue(all(abs(h - 0.15) < 1e-6 for _, _, h in caps))

    def test_street_gable_has_vent(self):
        new, rows, notes = self.fit(*example([[0, 0, 8.2, 13]]), roof="cross", ridge="parallel")
        self.assertEqual([r["axis"] for r in new["roofs"]], ["x", "y"])
        self.assertTrue(notes)
        self.assertTrue(any(r["id"].endswith("roof/1/vent/0") for r in rows))

    def test_wide_front_covers_two_overlapping_boxes(self):
        source = example([[0, 0, 14, 10], [0, 6, 8, 16], [12, 0, 17, 7]])
        new, _, _ = self.fit(*source, roof="cross")
        self.assertEqual(new["boxes"][:2], [[0, 0, 17, 7], [0, 3.5, 8, 16]])
        self.assertGreaterEqual(new["roofs"][0]["peak"], new["roofs"][1]["peak"])

    def test_rear_gable(self):
        source = example([[0, 0, 8, 18]])
        new, _, _ = self.fit(*source, roof="hip", rear_gable=True)
        self.assertEqual([r["kind"] for r in new["roofs"]], ["hip", "gable"])

    def test_red_hip_and_porch(self):
        rows = [{"mesh": mesh, "overrides": {}} for mesh in ("r9_hip", "r9_porch_roof", "r9_sash")]
        self.assertEqual(finish(rows, {}), rows)
        red = finish(rows, {"red_roof": True})
        self.assertEqual(
            [r["overrides"] for r in red],
            [{"slate": "oxblood"}, {"iron": "oxblood"}, {}],
        )
        self.assertFalse(any(r["overrides"] for r in rows))

    def test_lower_rear_requires_distributed_low_points(self):
        boxes = [[0, 0, 14, 12], [0, 6, 10, 17], [-2, 11, 3, 19], [12, 0, 16, 7]]
        record, source = example(boxes)
        record["plan"]["model"] = None
        mass, _, _ = self.fit(record, source, roof="cross")

        def grade(points):
            return [10] * len(points)

        obstacles = sh.Polygon()
        rows, entry = assembly.assemble(record["plan"], mass, grade, obstacles)
        args = record, mass, grade, obstacles, rows, entry
        self.assertIsNone(lower_rear(*args))
        record["xyz"] = [[4, 15, 13.75]] * 40
        self.assertIsNone(lower_rear(*args))
        x, y = np.mgrid[-1.5:15:1, 7.5:19:1].reshape(2, -1)
        record["xyz"] = np.column_stack((x, y, np.full(len(x), 13.75)))
        updated, info = lower_rear(*args)
        self.assertGreater(info["wing"]["support_area_fraction"], 0.3)
        self.assertEqual(len({r["id"] for r in updated}), len(updated))
        revised = sh.union_all([sh.box(*r) for r in info["roof_boxes"]])
        self.assertTrue(revised.equals(sh.Polygon(mass["outline"])))
        self.assertNotIn("wing", entry)

    def test_keep_and_reject_changed_coverage(self):
        record, mass = example([[0, 0, 8, 10]])
        new, notes = refine(record, mass, {"roof": "keep"})
        self.assertEqual((new, notes), (mass, []))
        self.assertIsNot(new["boxes"][0], mass["boxes"][0])
        mass["boxes"][0][-1] = 11
        with self.assertRaisesRegex(ValueError, "changed roof coverage"):
            refine(record, mass, {"roof": "flat", "ridge": "auto"})
