"""Residential regressions use only the five development pairs or synthetic edits."""

import json
import unittest
from copy import deepcopy
from unittest.mock import patch

import houses
from house_examples import examples

# isort: split
import batch_fit
from facade_parts import _local
from fit import wall_uv
from inspect_fit import ROOFS

R11 = houses.exp.OUT.parent
KIT = R11.parent / "R9/kit/transfer.json"


class Contracts(unittest.TestCase):
    def test_hold_is_copied_without_inventing_an_entrance(self):
        base = {"issues": ["bad footprint"], "placements": [{"site": "test"}]}
        rows, notes = houses.apply({}, base, {"porch": True})
        self.assertIn("input", notes["declined"])
        rows[0]["site"] = "changed"
        self.assertEqual(base["placements"][0]["site"], "test")

    def test_pair_records_are_independent(self):
        first, second = examples(), examples()
        self.assertEqual(len({x["id"] for x in first}), 5)
        first[0]["cues"].clear()
        self.assertTrue(second[0]["cues"])


@unittest.skipUnless(
    KIT.exists() and all((R11 / e["inputs"] / "inputs.json").exists() for e in examples()),
    "needs local R9 and R11 study inputs",
)
class Development(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.study = {}
        cls.kit = json.loads(KIT.read_bytes())
        for example in examples():
            k = example["id"]
            site = json.loads((R11 / example["inputs"] / "inputs.json").read_bytes())[k]
            base = batch_fit.fit(site)
            initial = deepcopy((site, base, example))
            rows, notes = houses.apply(site, base, example["cues"])
            if initial != (site, base, example):
                raise AssertionError("changed a development input")
            cls.study[example["name"]] = site, base, rows, notes

    def test_doors_roofs_owner_slots_uv_and_grade(self):
        for name, (_, base, rows, notes) in self.study.items():
            with self.subTest(name=name):
                self.assertFalse(notes["declined"])
                self.assertFalse(notes["checks"]["issues"])
                self.assertFalse(notes["checks"]["warnings"])
                self.assertEqual(notes["checks"]["doors"], 1)
                self.assertEqual(notes["entry"]["threshold"], base["entry"]["threshold"])
                self.assertEqual(notes["entry"]["deck"], base["entry"]["deck"])
                self.assertGreater(notes["checks"]["toe_above_grade_m"][0], 0)
                self.assertLessEqual(notes["checks"]["toe_above_grade_m"][1], 0.22)
                for old in base["placements"]:
                    if old["mesh"] in ROOFS | {"fitted_door"}:
                        self.assertIn(old, rows)
                for p in rows:
                    self.assertTrue(p["id"].startswith(p["site"] + "/"))
                    slots = {t[0] for t in self.kit["meshes"][p["mesh"]]["tri"]}
                    self.assertLessEqual(p["overrides"].keys(), slots)
                    if p["mesh"] in ("wall_unit", "gable"):
                        tile = houses.TILE[p["overrides"]["cream"].removeprefix("d_")]
                        self.assertEqual(
                            p["wall_uv"], wall_uv(p["loc"], p["yaw"], p["scale"], tile)
                        )
                json.dumps((rows, notes), allow_nan=False)

    def test_low_hood_clears_casing_and_first_upper_sill(self):
        _, _, rows, _ = self.study["207 Amelia Street"]
        hood = next(p for p in rows if p["mesh"] == "r9_hood")
        _, _, door = houses._front(rows)
        self.assertTrue(houses._clear_detail(hood, [p for p in rows if p != hood]))
        self.assertAlmostEqual(_local(door, hood)[0], 0, places=4)

    def test_boxed_eaves_clear_both_hood_and_porch_crest(self):
        for name in ("1106 Princess Anne Street", "1702 Charles Street"):
            _, _, rows, _ = self.study[name]
            covers = [p for p in rows if p["mesh"] in ("r9_hood", "r9_porch_roof")]
            frieze = [p for p in rows if p["mesh"] == "r9_cornice"]
            self.assertTrue(covers and frieze)
            for section in frieze:
                self.assertTrue(houses._clear_detail(section, covers))

    def test_porch_checks_route_to_destination_within_sampled_area(self):
        site, base, _, _ = self.study["704 Princess Anne Street"]
        far = deepcopy(site)
        door = houses._front(base["placements"])[2]
        far["plan"]["access"]["destination"] = houses._at(door, 0, -50)[:2]
        _, notes = houses.apply(far, base, {"porch": True})
        self.assertIn("porch", notes["declined"])
        self.assertFalse(notes["entry"]["porch"])

    def test_projecting_gable_and_continuous_brick_return(self):
        _, _, rows, _ = self.study["1100 Caroline Street"]
        _, _, door = houses._front(rows)
        self.assertEqual(sum("/opening/group" in p["id"] for p in rows), 6)
        self.assertEqual(sum(p["mesh"] == "barge" for p in rows), 2)
        face = next(p for p in rows if p["mesh"] == "gable" and p["yaw"] == door["yaw"])
        self.assertEqual(face["overrides"], {"cream": "d_cream"})
        brick = [p for p in rows if p["overrides"] == {"cream": "d_brick"}]
        self.assertGreaterEqual(len({p["yaw"] for p in brick}), 3)
        for panel in brick:
            lo, hi = houses._bounds(door, panel)
            self.assertTrue(hi[0] < -0.55 or lo[0] > 0.55)

    def test_shuttered_five_bays_keep_off_center_entry(self):
        _, _, rows, _ = self.study["1106 Princess Anne Street"]
        root, _, _ = houses._front(rows)
        self.assertEqual(sum(p["id"].startswith(root + "/opening/") for p in rows), 5)
        shutters = [p for p in rows if p["mesh"] == "r9_shutter"]
        self.assertEqual(len(shutters), 8)
        for shutter in shutters:
            self.assertTrue(houses._clear_detail(shutter, [p for p in rows if p != shutter]))

    def test_post_caps_clear_full_stair_and_reach_roof_beam(self):
        for name in ("1702 Charles Street", "704 Princess Anne Street"):
            _, _, rows, notes = self.study[name]
            _, _, door = houses._front(rows)
            roof = next(p for p in rows if p["mesh"] == "r9_porch_roof")
            beam = houses._bounds(door, roof)[0][2]
            for p in rows:
                if p["mesh"] == "r9_post" or "/house/pier/" in p["id"]:
                    lo, hi = houses._bounds(door, p)
                    half = notes["entry"]["stair_width"] / 2
                    self.assertTrue(hi[0] < -half or lo[0] > half)
                    if p["mesh"] == "r9_post":
                        self.assertAlmostEqual(hi[2], beam, places=5)
            self.assertNotIn("r9_hood", [p["mesh"] for p in rows])
        self.assertEqual(
            sum("/house/pier/" in p["id"] for p in self.study["1702 Charles Street"][2]), 8
        )
        paired = self.study["704 Princess Anne Street"][2]
        self.assertEqual(sum("/opening/pair" in p["id"] for p in paired), 2)
        self.assertEqual(sum("/attic/front/opening/" in p["id"] for p in paired), 2)

    def test_span_grade_and_independent_fallback(self):
        site, base, _, _ = self.study["704 Princess Anne Street"]
        clear, notes = houses.apply(site, base, {"porch": True, "span": "partial"})
        self.assertIn("porch", notes["applied"])
        self.assertLess(notes["entry"]["right"] - notes["entry"]["left"], 5)
        self.assertTrue(any(p["mesh"] == "r9_porch_roof" for p in clear))
        with patch("shape_porch.grade", side_effect=ValueError("terrain gap")):
            rows, notes = houses.apply(
                site, base, {"porch": True, "group": 2, "group_side": "right"}
            )
        self.assertIn("grade unavailable", notes["declined"]["porch"])
        self.assertIn("group", notes["applied"])
        self.assertFalse(any(p["mesh"] == "r9_porch_roof" for p in rows))
        self.assertEqual(notes["entry"]["toe_y"], base["entry"]["toe_y"])

    def test_rails_leave_entire_approach_open(self):
        site, base, _, _ = self.study["704 Princess Anne Street"]
        rows, notes = houses.apply(site, base, {"porch": True, "railing": True})
        self.assertIn("porch trim", notes["applied"])
        half = notes["entry"]["stair_width"] / 2
        _, _, door = houses._front(rows)
        for p in rows:
            if "/house/rail/" in p["id"]:
                lo, hi = houses._bounds(door, p)
                self.assertTrue(hi[0] < -half or lo[0] > half)

    def test_no_cue_does_not_invent_paint_or_porch(self):
        site, base, _, _ = self.study["704 Princess Anne Street"]
        rows, notes = houses.apply(site, base)
        self.assertEqual(notes["inferred"], notes["applied"])
        self.assertFalse(notes["entry"]["porch"])
        self.assertTrue(all(p in rows for p in base["placements"]))
        self.assertEqual((rows, notes), houses.apply(site, base))

    def test_incompatible_bays_wrap_and_paint_keep_prior_elements(self):
        site, base, _, _ = self.study["704 Princess Anne Street"]
        cues = {"bays": 8, "porch": True, "span": "wrap", "wall": "unsupported"}
        rows, notes = houses.apply(site, base, cues)
        self.assertEqual(set(notes["declined"]), {"bays", "porch", "finish"})
        self.assertTrue(all(p in rows for p in base["placements"]))


if __name__ == "__main__":
    unittest.main()
