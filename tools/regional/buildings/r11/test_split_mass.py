"""Exercise the independent floor and roof stages without a saved draft."""

import json
import unittest
from copy import deepcopy

from split_mass import floor_mass, np, roof_options
from test_shape_roofs import example

# isort: split
from assembly import assemble
from shape_roofs import refine, sh


def site(depth=16, eave=16, xyz=()):
    record, mass = example([[0, 0, 8, depth]], xyz)
    mass["eave"] = eave
    original, _ = refine(record, mass, {"roof": "gable", "ridge": "perpendicular"})
    return record, original


class SplitMassTests(unittest.TestCase):
    def test_supported_hall_preserves_eave_and_floor_stage_profiles(self):
        x, y = np.mgrid[1:8, 1:16].reshape(2, -1)
        record, mass = site(xyz=np.column_stack([x, y, np.full(len(x), 16.15)]))
        cue = {"levels": 1, "roof": "flat", "ridge": "auto"}
        old = deepcopy(mass)
        floor = floor_mass(record, mass, cue, 10)
        self.assertEqual(floor, dict(old, levels=1))
        self.assertEqual(mass, old)
        options = list(roof_options(record, floor, cue, 10))
        self.assertTrue(any(r["eave"] == 16 for r in options))
        for variant in options:
            self.assertEqual(variant["levels"], 1)
            self.assertEqual(variant["roofs"][0]["kind"], "flat")
            self.assertLessEqual(abs(variant["eave"] - 16), 0.20001)
        self.assertEqual(floor["roofs"], old["roofs"])
        record["xyz"] = [[1, 1, 16.15]]
        self.assertEqual(floor_mass(record, mass, cue, 10)["eave"], 14.5)

    def test_floor_clearance_ignores_optional_details(self):
        record, mass = site(eave=14)
        cue = {"levels": 2, "roof": "keep"}
        mass["levels"] = 1
        floor = floor_mass(record, mass, cue, 10)
        self.assertEqual(floor, floor_mass(record, mass, dict(cue, porch=True, front_bays=8), 10))
        self.assertEqual(floor["eave"], 15.2)
        self.assertAlmostEqual(floor["peak"] - floor["eave"], mass["peak"] - mass["eave"])
        self.assertTrue(floor["roofs"][0]["fallback"])
        self.assertEqual(list(roof_options(record, floor, cue, 10)), [floor])
        for bad in (0, True, 1.5, 5):
            with self.assertRaisesRegex(ValueError, "unsupported levels"):
                floor_mass(record, mass, dict(cue, levels=bad), 10)

    def test_side_gable_requires_support_on_both_parts(self):
        x, y = np.mgrid[0.25:8:0.5, 0.25:17:0.5].reshape(2, -1)
        z = np.where(y < 10, 16 + 0.6 * np.minimum(y, 10 - y), 16.15)
        record, mass = site(17, xyz=np.column_stack([x, y, z]))
        cue = {"roof": "gable", "ridge": "parallel", "flat_rear": True}
        options = list(roof_options(record, mass, cue, 10))
        self.assertTrue(options)
        best = options[0]
        self.assertEqual([s["kind"] for s in best["roofs"]], ["gable", "flat"])
        self.assertEqual(best["roofs"][0]["axis"], "x")
        self.assertAlmostEqual(best["boxes"][0][3], 10, delta=0.5)
        self.assertAlmostEqual(best["peak"], 19, delta=0.2)
        self.check_assembly(record, mass, options)
        for level in (16.15, 28):
            record["xyz"] = np.column_stack([x, y, np.full(len(x), level)])
            self.assertFalse(list(roof_options(record, mass, cue, 10)))

    def test_hip_and_uncertain_rear(self):
        record, mass = site()
        cue = {"roof": "hip", "ridge": "perpendicular", "rear_gable": True}
        options = list(roof_options(record, mass, cue, 10))
        self.assertEqual({len(r["boxes"]) for r in options}, {1, 2})
        for r in options:
            self.assertEqual(r["roofs"][0]["kind"], "hip")
            if len(r["boxes"]) == 2:
                self.assertEqual(r["roofs"][1]["kind"], "gable")
                self.assertTrue(all(s["peak"] == r["peak"] and s["fallback"] for s in r["roofs"]))
        self.check_assembly(record, mass, options)

    def test_shallow_plan_keeps_simple_hip(self):
        record, mass = site(depth=7)
        cue = {"roof": "hip", "ridge": "perpendicular", "rear_gable": True}
        options = list(roof_options(record, mass, cue, 10))
        self.assertEqual({len(r["boxes"]) for r in options}, {1})
        self.assertTrue(all(r["roofs"][0]["kind"] == "hip" for r in options))

    def check_assembly(self, record, mass, options):
        json.dumps(options, allow_nan=False)
        for r in options:
            self.assertEqual(r["outline"], mass["outline"])
            self.assertEqual(r["levels"], mass["levels"])
            for s in r["roofs"]:
                self.assertLessEqual(s["support"], s["samples"])
            _, entry = assemble(record["plan"], r, lambda pts: [10] * len(pts), sh.Polygon())
            self.assertEqual(entry["levels"], mass["levels"])
