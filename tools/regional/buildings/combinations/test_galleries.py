"""Synthetic street controls for stacked, enclosed and partially glazed porches."""

import json
import sys
from copy import deepcopy
from pathlib import Path
from unittest import TestCase

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from automatic import generator
from automatic.test_generator import street
from combinations import engine, porches
from residential.roof_planes import SEAT
from storefronts.form import transform


def sample(width=7.2, low=False, raised=False, **reading):
    site = street(width=width, depth=14)
    if raised:
        for row in site["grade_mm"]:
            row[1:] = [h - 300 for h in row[1:]]
    if low:
        site["roof_points"] = [
            [x, y / 2, 3.1 if y < 4 else 6.2]
            for x in range(1, 7) for y in range(1, 28)
        ]
    cues = dict(roof="front_gable", floors=2, bays=3, porch="full", entry="left",
                shutters=True, walls="white")
    return site, generator.generate(site, cues | reading)


class PorchCombinations(TestCase):
    def fit(self, data, **hints):
        site, old = data
        source = old["record"]
        before = deepcopy((site, source, hints))
        record = porches.adjust(site, source, hints)
        self.assertEqual(before, (site, source, hints))
        self.assertIsNot(record["volumes"][0], source["volumes"][0])
        for decision in record["decisions"]["combinations"].values():
            self.assertTrue(decision["applied"], decision)
        self.assertEqual(porches.adjust(site, record, hints), record)
        model = engine.assemble(site, record)
        restored = json.loads(json.dumps(record, allow_nan=False))
        self.assertEqual(engine.assemble(site, restored), model)
        design = model["design"]
        self.assertEqual(design["landings"], old["design"]["landings"])
        self.assertEqual([d for d in design["doors"] if not d.get("level")], old["design"]["doors"])
        self.assertEqual(source["surround"], record["surround"])
        parts = {p["id"]: p for p in model["economy"]}
        self.assertEqual(len(parts), len(model["economy"]))
        for d in design["doors"] + design["windows"]:
            if "/wing/" not in d["id"]:
                continue
            # Inspect the recessed frame itself and the actual receiving
            # panels, including both oblique returns of the new rooms.
            mesh = model["definitions"][parts[d["id"]]["mesh"]]
            sides = [pts for slot, pts, _ in mesh
                     if slot == "dark" and {v[1] for v in pts} == {0, d["depth"]}]
            self.assertEqual(len(sides), 3)
            self.assertGreater(d["depth"], 0.06)
            for part in parts.values():
                if part["mesh"] != "wall_unit" or part["yaw"] != d["yaw"]:
                    continue
                delta = [v - u for u, v in zip(part["loc"], d["loc"])]
                x, y, z = transform(delta, (0, 0, 0), -d["yaw"])
                w, _, h = part["scale"]
                if abs(y) < 1e-6:
                    self.assertFalse(abs(x - w / 2) < (w + d["width"]) / 2 - 1e-5
                                     and -d["height"] + 1e-5 < z < h - 1e-5, d["id"])
        return model

    def test_lower_room_uses_only_the_scanned_strip(self):
        site, old = sample(low=True, porch="none", roof="hip", entry="right")
        model = self.fit((site, old), front_room="enclosed", porch_roof="dark")
        record = model["record"]
        base, upper = record["volumes"]
        self.assertEqual(base["box"], old["record"]["volumes"][0]["box"])
        self.assertEqual(base["top"], upper["z"])
        self.assertEqual(record["roofs"]["house"]["box"], upper["box"])
        self.assertLessEqual(upper["box"][1], old["decisions"]["low_front_m"])
        self.assertGreater(upper["box"][1], 1.65)
        self.assertEqual(len(upper["walls"]["front"]), 3)
        cover = record["attachments"]["porch"]
        self.assertEqual(cover["skin"], "ink")
        self.assertEqual(cover["at"][1], upper["box"][1])
        self.assertAlmostEqual(base["top"], porches._level(cover, base["box"][1]))
        for part in record["attachments"].values():
            if part["kind"] == "board_shutter":
                self.assertEqual(part["at"][1], upper["box"][1])
        self.check_cheeks(model)

    def check_cheeks(self, model):
        record = model["record"]
        l, y, r, back = record["porch_combination"]["cheeks"]
        cover = record["attachments"]["porch"]
        parts = [p for p in model["economy"] if "/porch/return/" in p["id"]]
        self.assertEqual({p["yaw"] for p in parts}, {90, 270})
        for p in parts:
            self.assertAlmostEqual(p["loc"][0], l if p["yaw"] == 270 else r, delta=1e-6)
            self.assertAlmostEqual(p["scale"][0], back - y)
            self.assertAlmostEqual(p["loc"][2], porches._level(cover, y), delta=1e-6)
            self.assertAlmostEqual(p["loc"][2] + p["scale"][2], porches._level(cover, back),
                                   delta=1e-6)

    def test_sunroom_leaves_the_correct_end_open(self):
        for side in ("left", "right"):
            for width in (6, 7.2, 10.4):
                with self.subTest(width=width, side=side):
                    data = sample(width, entry=side, bays=4 if width > 9 else 3)
                    model = self.fit(data, front_room="glazed", open_end=side)
                    record = model["record"]
                    room = record["volumes"][-1]
                    self.assertEqual(room["id"], "sunroom")
                    self.assertEqual(room["z"], model["design"]["landings"][0]["loc"][2])
                    pad, = model["design"]["landings"]
                    x = pad["loc"][0]
                    clear = room["box"][0] - x if side == "left" else x - room["box"][2]
                    self.assertGreater(clear, pad["extent"] / 2 + 0.1)
                    self.assertGreaterEqual(len(room["walls"]["front"]), 2)
                    self.assertTrue(all(len(row["at"]) >= 2 for row in room["walls"]["front"]))
                    self.assertTrue(all(a["kind"] != "rail" and
                                        (a["kind"] != "board_shutter" or a["z"] > 2.7)
                                        for a in record["attachments"].values()))
                    beam, = record["courses"]["beam"]["boxes"]
                    self.assertGreaterEqual(beam[5], porches._level(record["attachments"]["porch"], beam[4]))
                    self.check_cheeks(model)

    def test_raised_sunroom_retains_guards_clear_of_approach_and_divided_sashes(self):
        for side in ("left", "right"):
            data = sample(raised=True, entry=side)
            model = self.fit(data, front_room="glazed", open_end=side)
            record = model["record"]
            room = record["volumes"][-1]
            l, face, r, back = room["box"]
            self.assertGreaterEqual(back - face, 1.05)
            windows = [w for w in model["design"]["windows"] if "/sunroom/" in w["id"]]
            self.assertEqual({w["side"] for w in windows}, {"front", "left", "right"})
            self.assertTrue(all(w["pattern"] == "six_over_one" and w["height"] <= 1.55
                                and w["z"] - room["z"] >= 0.68 for w in windows))
            parts = record["attachments"]
            for key, rail in data[1]["record"]["attachments"].items():
                if rail["kind"] == "rail":
                    self.assertEqual(rail, parts[key])
                    self.assertGreater(face - rail["at"][1], 0.3)
            pad, = model["design"]["landings"]
            for i in range(2):
                rail = parts[f"sunroom_return_{i}"]
                x, y = rail["at"]
                self.assertEqual(rail["yaw"], 90)
                self.assertAlmostEqual(y + rail["width"], face)
                self.assertLess(l, x - 0.028)
                self.assertGreater(r, x + 0.028)
                self.assertGreater(abs(x - pad["loc"][0]), pad["extent"] / 2 + 0.1)
            self.check_cheeks(model)

    def test_open_upper_door_is_on_deck_only(self):
        for side in ("left", "right"):
            data = sample(6.3, entry="left")
            model = self.fit(data, upper_gallery="open", upper_entry=side)
            record = model["record"]
            _, door = model["design"]["doors"]
            self.assertEqual(door["level"], 1)
            self.assertEqual(len(door["leaf_ids"]), 1)
            l, _, r, _, bottom, deck = record["porch_combination"]["deck"]
            x, _, z = door["loc"]
            self.assertAlmostEqual(z - deck, 0.012)
            self.assertEqual(x < (l + r) / 2, side == "left")
            self.assertEqual(bottom, record["courses"]["beam"]["boxes"][0][5])
            lower = record["courses"]["posts"]["boxes"]
            upper = [p for p in model["economy"] if "/porch/upper/post/" in p["id"]]
            self.assertEqual(len(lower), len(upper))
            for old, new in zip(lower, upper):
                self.assertAlmostEqual(old[0], new["loc"][0])
                self.assertAlmostEqual(old[1], new["loc"][1])
                self.assertEqual(new["loc"][2], deck)
            self.assertEqual(sum("/porch/end/" in p["id"] and p["id"].endswith("/rail")
                                 for p in model["economy"]), 2)

    def test_steep_roof_meets_transverse_eave(self):
        data = sample(5.6, roof="side_gable", bays=2)
        model = self.fit(data, upper_gallery="enclosed", porch_pitch="steep", porch_roof="metal")
        record = model["record"]
        roof = record["roofs"]["house"]
        cover = record["attachments"]["porch"]
        gallery = record["volumes"][-1]
        self.assertEqual(gallery["id"], "gallery")
        self.assertEqual(gallery["z"], record["porch_combination"]["deck"][-1])
        self.assertIn("front", roof["shape"]["flush"])
        self.assertEqual(cover["skin"], "zinc")
        self.assertGreater(cover["rise"] / cover["depth"], 0.4)
        self.assertAlmostEqual(porches._level(cover, gallery["box"][3]) + 0.085, roof["eave"] + SEAT)
        self.check_cheeks(model)

    def test_street_probe_retains_the_elevated_leaf_and_checks_its_threshold(self):
        site, old = sample()
        model = self.fit((site, old), upper_gallery="open", upper_entry="left")
        record = model["record"]
        probe = engine.for_street(site, record)
        self.assertEqual(probe["economy"], model["economy"])
        self.assertEqual(probe["design"]["doors"], old["design"]["doors"])
        # A stale edit that drops the balcony must fail before the upper
        # door is removed from the ground route list.
        record["porch_combination"]["deck"][-1] -= 0.08
        with self.assertRaisesRegex(ValueError, "Elevated door"):
            engine.for_street(site, record)

    def test_both_storeys_share_the_beam(self):
        for upper, options in (("open", {"upper_entry": "right"}), ("enclosed", {})):
            model = self.fit(sample(), front_room="glazed", open_end="left", upper_gallery=upper,
                             **options)
            record = model["record"]
            room = record["volumes"][-1]
            self.assertEqual(room["top"], record["porch_combination"]["deck"][-2])
            self.assertEqual("cheeks" in record["porch_combination"], upper == "enclosed")

    def test_single_storey_can_enclose_only_its_existing_deck(self):
        data = sample(floors=1)
        site, old = data
        # A second wing against the right wall leaves no room for side lights.
        site["neighbors"] = [{"id": "adjacent", "footprint": [
            [7.5, -2], [10, -2], [10, 3], [7.5, 3],
        ]}]
        model = self.fit((site, old), front_room="glazed", open_end="left")
        room = model["record"]["volumes"][-1]
        self.assertIn("left", room["walls"])
        self.assertNotIn("right", room["walls"])
        self.check_cheeks(model)

    def test_declined_geometry_and_noop(self):
        for (site, old), hints in (
            (sample(porch="none"), dict(front_room="enclosed")),
            (sample(floors=1), dict(upper_gallery="enclosed")),
            (sample(), dict(front_room="glazed", open_end="right")),
            (sample(4.8), dict(upper_gallery="open", upper_entry="left")),
            (sample(), dict(upper_gallery="open")),
            (sample(entry="paired"), dict(front_room="glazed", open_end="left")),
            (sample(), dict(upper_gallery="enclosed", gallery_side="left")),
        ):
            source = old["record"]
            self.assertEqual(porches.adjust(site, source, {}), source)
            record = porches.adjust(site, source, hints)
            decision, = record["decisions"]["combinations"].values()
            self.assertFalse(decision["applied"])
            self.assertTrue(decision["reason"])
            self.assertEqual(engine.assemble(site, record)["economy"], old["economy"])
            del record["decisions"]["combinations"]
            self.assertEqual(record, source)
