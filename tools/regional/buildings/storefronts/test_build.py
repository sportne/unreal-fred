"""Behavior of the same shop pipeline when the observations or site change."""

from copy import deepcopy
from unittest import TestCase

if __package__:
    from . import build, sites
else:
    import build
    import sites


class Pipeline(TestCase):
    def setUp(self):
        plans = sites.load_sites()
        records = build.read(build.HERE / "buildings.json")
        self.mapped, self.flat = [(plans[k], records[k]) for k in ("VGIN:2317560", "VGIN:2317293")]

    def test_single_input_controls_both_tiers(self):
        for plan, record in [self.mapped, self.flat]:
            before = deepcopy((plan, record))
            out = build.assemble(plan, record)
            self.assertEqual(before, (plan, record))
            self.assertFalse(out["warnings"])
            self.assertNotIn("previous", out)
            self.assertEqual(
                {p["id"]: p for p in out["economy"] if p["solid"]},
                {p["id"]: p for p in out["detailed"] if p["solid"]},
            )
            self.assertEqual(len(out["approaches"]), 1 + bool(out["design"]["service"]))
            for route in out["approaches"].values():
                self.assertLess(route["walk"][1], route["toe"][1])
                self.assertLessEqual(route["max_rise_m"], 0.18)
                self.assertGreater(route["max_rise_m"], 0)

    def test_mapped_and_flat_behave_differently(self):
        a, b = [build.assemble(*p) for p in (self.mapped, self.flat)]
        self.assertEqual(a["entry_source"], "map")
        self.assertEqual(a["design"]["entry"]["depth"], 0.77)
        self.assertEqual(a["design"]["entry"]["leaves"], 2)
        self.assertEqual(b["entry_source"], "between displays")
        self.assertGreater(b["design"]["entry"]["depth"], a["design"]["entry"]["depth"])
        self.assertLess(b["design"]["service"]["center"], b["design"]["entry"]["left"])
        self.assertEqual(b["approaches"]["service"]["risers"], 2)
        self.assertEqual(len(b["design"]["windows"]), 8)
        self.assertEqual(len(b["site"]["roofs"]), 3)

    def test_obscured_shop_keeps_a_main_door(self):
        plan, record = self.flat
        cues = build.observations(plan["id"], record["observations"])
        record["observations"] = cues
        cues["rows"][0] = []
        for separate in (True, False):
            cues["separate_side_door"] = separate
            out = build.assemble(plan, record)
            self.assertEqual(out["entry_source"], "available frontage")
            self.assertEqual(set(out["approaches"]), {"entry"})
            self.assertTrue(out["warnings"])
        record["shop"]["service"]["center"] = 1.1
        resolved = build.assemble(plan, record)
        self.assertEqual(set(resolved["approaches"]), {"entry", "service"})
        self.assertFalse(resolved["warnings"])

    def test_changing_the_address_does_not_redesign_a_site(self):
        plan, record = self.mapped
        a = build.assemble(plan, record)
        plan["address"] = "Study"
        plan["id"] = "example"
        b = build.assemble(plan, record)
        for tier in ["economy", "detailed"]:
            self.assertEqual(
                [
                    {**p, "site": plan["id"], "id": "example/" + p["id"].split("/", 1)[1]}
                    for p in a[tier]
                ],
                b[tier],
            )

    def test_move_the_shop_without_moving_the_other_door(self):
        plan, record = self.flat
        readings = build.observations(plan["id"], record["observations"])
        readings.update(separate_side_door=True)
        record["observations"] = readings
        original = build.assemble(plan, record)
        readings["rows"][0].insert(2, ["door", 0.57])
        moved = build.assemble(plan, record)
        self.assertEqual(moved["entry_source"], "observed")
        self.assertLess(
            moved["approaches"]["entry"]["door_plane"][0],
            original["approaches"]["entry"]["door_plane"][0],
        )
        self.assertEqual(moved["approaches"]["service"], original["approaches"]["service"])
        self.assertEqual(moved["design"]["windows"], original["design"]["windows"])

    def test_reject_wrong_picture_and_conflicting_surface(self):
        plan, record = self.mapped
        with self.assertRaisesRegex(ValueError, "aerial reading"):
            build.assemble(plan, self.flat[1])
        record["shop"]["entry"]["depth"] = 1.54
        with self.assertRaisesRegex(ValueError, "mapped"):
            build.assemble(plan, record)

    def test_step_must_contact_the_landing(self):
        plan, record = self.flat
        for override in ({"back": -0.85}, {"right": 1.3}):
            design = build.assemble(plan, record)["design"]
            design["steps"][0].update(override)
            with self.assertRaisesRegex(ValueError, "Step must reach"):
                build.routes.approaches(plan, design)

    def test_blocked_sidewalk_and_held_comparator(self):
        plan, record = self.flat
        with self.assertRaisesRegex(ValueError, "comparator"):
            build.assemble(plan, record, [{"site": "wrong"}])
        plan["neighbors"].append({"footprint": [[0.3, -3], [1.1, -3], [1.1, -2], [0.3, -2]]})
        with self.assertRaisesRegex(ValueError, "blocks approach"):
            build.assemble(plan, record)
