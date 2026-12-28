"""Synthetic, editable street fronts and adverse ownership cases."""

import json
import sys
from copy import deepcopy
from pathlib import Path
from unittest import TestCase

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from automatic import generator
from automatic.test_generator import street
from combinations import engine, peaks, wings
from residential import roof_planes as planes
from urban.test_roofs import area, contains


def fixture(cue):
    cross = cue == wings.ROOM
    site = street(9.0 if cross else 7.6, depth=11, walk=-5)
    site.update(height=9.25 if cross else 8.1, eave=5.65)
    if not cross:
        site["roof_points"] = [
            [0.4 * i, 0.3 * j, 2.55 + 0.06 * j if j < 10 else 5.6 + min(j - 10, 10) * 0.24]
            for i in range(1, 19) for j in range(1, 35)]
    if cue != wings.UPPER:
        ring = ([[5.5, -2], [9.12, -2], [9.09, 0.7], [9, 0], [5.5, 0]] if cross else
                [[4, -0.7], [8.8, -0.7], [8.8, 2.45], [7.6, 2.45], [7.6, 0], [4, 0]])
        site["auxiliary"].append(dict(id="strip", has_owner=True, linked=True, addressed=False,
                                      footprint=ring, eave=5.95 if cross else 3.5,
                                      inventory_parent=site["id"]))
    model = generator.generate(site, dict(
        roof="side_gable" if cross else "hip", porch="partial" if cross else "full",
        bays=4 if cross else 2, shutters=not cross, floors=2, entry="left", walls="white"))
    record = model["record"]
    record["evidence"]["supplemental"] = {"projection": "right"}
    return site, record


def mesh(model, name):
    part = next(p for p in model["economy"] if p["id"] == name)
    return model["definitions"][part["mesh"]]


class Wings(TestCase):
    def fit(self, site, record, cue, accept=True):
        before = generator.assemble(site, record)
        original = deepcopy((site, record))
        hints = {"front_wing": cue}
        result = wings.adjust(site, record, hints)
        self.assertEqual(original, (site, record))
        self.assertEqual(result, wings.adjust(site, result, hints))
        saved = json.loads(json.dumps(result, allow_nan=False))
        model = engine.assemble(site, saved)
        self.assertEqual(model, engine.assemble(site, result))
        decision = result["decisions"]["combinations"]["front_wing"]
        self.assertEqual(decision["applied"], accept, decision)
        self.assertEqual(model["design"]["doors"], before["design"]["doors"])
        self.assertEqual(model["design"]["landings"], before["design"]["landings"])
        self.assertEqual(result["surround"], record["surround"])
        if not accept:
            self.assertTrue(decision["reason"])
            self.assertFalse(decision.get("consumed_ids"))
            self.assertEqual(before["economy"], model["economy"])
            self.assertEqual(before["design"], model["design"])
        return model

    def check_skin(self, model):
        spec = model["design"]["roofs"][0]
        ring = planes.outline(spec["outline"], spec["overhang"], set(spec["flush"]))
        skin = mesh(model, "synthetic/roof/house/skin")
        self.assertAlmostEqual(sum(area(pts) for _, pts, _ in skin), area(ring))
        for _, pts, uv in skin:
            self.assertGreater(area(pts), 0)
            self.assertGreater(abs(area(uv)), 0)
        # Rays on either side of the old frontage see one continuous skin.
        room = model["record"]["volumes"][-1]
        x, a, r, y = room["box"]
        for step in (0.13, 0.31, 0.57, 0.91):
            for station in (a + 0.07, y - 0.015, y + 0.015, y + 2.4, y + 5.3):
                point = (x + step * (r - x), station)
                self.assertEqual(sum(contains([p[:2] for p in pts], point)
                                     for _, pts, _ in skin), 1)

    def check_openings(self, model, expected):
        lights = [w for w in model["design"]["windows"] if "/front_bay/" in w["id"]]
        self.assertEqual(len(lights), expected)
        for light in lights:
            x, y, z = light["loc"]
            for panel in model["economy"]:
                if panel["mesh"] == "wall_unit" and panel["yaw"] == 0:
                    l, v, h = panel["loc"]
                    w, _, t = panel["scale"]
                    self.assertFalse(v == y and l < x < l + w and h < z + 0.4 < h + t)
            frame = mesh(model, light["id"])
            self.assertGreater(light["depth"], 0.06)
            self.assertEqual(sum(slot == "dark" and {p[1] for p in pts} == {0, light["depth"]}
                                 for slot, pts, _ in frame), 3)
            self.assertTrue(all(p[1] > light["depth"] for slot, pts, _ in frame
                                if slot == "glass" for p in pts))

    def test_return_rebuilds_l_without_filling_corner_and_keeps_dormer(self):
        site, record = fixture(wings.RETURN)
        # Give the dormer enough pitch to meet the hip before its fold.
        record["roofs"]["house"]["shape"]["rise"] = 2.8
        cfg = self.fit(site, record, wings.RETURN)["record"]
        sheet = cfg["wing_canopy"]
        self.assertTrue(contains(sheet["outline"], (8, 1)))
        self.assertFalse(contains(sheet["outline"], (3, -0.4)))
        self.assertFalse(contains(sheet["outline"], (8, 2.7)))
        decks = cfg["courses"]["deck"]["boxes"]
        for x, y, _, r, b, _ in cfg["courses"]["posts"]["boxes"]:
            self.assertTrue(any(l < x < r < u and a < y < b < v
                                for l, a, _, u, v, _ in decks))
        combined = peaks.adjust(site, cfg, dict(dormers="single"))
        self.assertTrue(combined["decisions"]["combinations"]["dormers"]["applied"])
        model = engine.assemble(site, combined)
        top = [p for slot, p, _ in mesh(model, "synthetic/attachment/porch/cover")
               if slot == "iron"]
        self.assertAlmostEqual(sum(map(area, top)), area(sheet["outline"]))
        self.assertLess(max(z for tri in top for _, _, z in tri), record["volumes"][0]["top"])

    def test_upper_moves_window_and_shutters_above_the_cut_back_porch(self):
        site, record = fixture(wings.UPPER)
        model = self.fit(site, record, wings.UPPER)
        self.check_skin(model)
        self.check_openings(model, 1)
        cfg = model["record"]
        x, a, r, y = cfg["volumes"][-1]["box"]
        self.assertLess(a, y)
        self.assertFalse(contains(cfg["wing_canopy"]["outline"], ((x + r) / 2, (a + y) / 2)))
        self.assertTrue(contains(cfg["wing_canopy"]["outline"], (x / 2, (a + y) / 2)))
        self.assertEqual(sum(s["at"][1] == a for s in cfg["attachments"].values()), 2)
        self.assertEqual(cfg["decisions"]["combinations"]["front_wing"]["consumed_ids"], [])

    def test_cross_gable_uses_joined_skin_and_three_real_cuts(self):
        site, record = fixture(wings.ROOM)
        site["neighbors"] = [site["auxiliary"].pop()]
        model = self.fit(site, record, wings.ROOM)
        self.assertEqual(model["site"]["neighbors"], [])
        self.check_skin(model)
        self.check_openings(model, 3)
        cfg = model["record"]
        self.assertEqual(cfg["decisions"]["bays"], 4)
        self.assertLess(cfg["wing_roof"]["cross_rise"], cfg["roofs"]["house"]["shape"]["rise"])
        self.assertTrue(cfg["attachments"]["bay_hood"]["brackets"])

    def test_refuse_uncertain_owner_unsupported_use_and_misleading_bounds(self):
        for change in (dict(addressed=True), dict(inventory_parent="other"),
                       dict(has_owner=False), dict(linked=False), dict(eave=5.65),
                       dict(footprint=[[4, -0.7], [8.8, -0.7], [8.8, 2.45], [4, 2.45]])):
            with self.subTest(change=change):
                site, record = fixture(wings.RETURN)
                site["auxiliary"][0].update(change)
                self.fit(site, record, wings.RETURN, False)
        site, record = fixture(wings.ROOM)
        record["evidence"]["supplemental"] = {}
        self.fit(site, record, wings.ROOM, False)
        self.fit(site, record, "unknown", False)

    def test_hood_and_lip_cannot_enter_another_outline(self):
        # The wall ends at -2.0, the roof at -2.23, the hood at -2.58,
        # and the fascia at -2.604 with 25 mm of extra width on each side.
        for left, right, back, clear in (
            (7, 8, -2.3, False), (7, 8, -2.59, False),
            (6.31, 6.32, -2.56, False), (8.18, 8.19, -2.56, False),
            (7, 8, -2.61, True),
        ):
            with self.subTest(left=left, back=back):
                site, record = fixture(wings.ROOM)
                site["neighbors"].append(dict(id="second", footprint=[
                    [left, -3], [right, -3], [right, back], [left, back]]))
                model = self.fit(site, record, wings.ROOM, clear)
                if not clear:
                    self.assertIn("hood", model["decisions"]["combinations"]["front_wing"]["reason"])

    def test_other_neighbor_and_clipped_roof_revert_entire_fit(self):
        site, record = fixture(wings.ROOM)
        # A second building touches only the proposed overhang.
        site["neighbors"].append(dict(id="second", footprint=[
            [9.14, -2], [13, -2], [13, -0.5], [9.14, -0.5]]))
        self.fit(site, record, wings.ROOM, False)
        site, record = fixture(wings.UPPER)
        record["roofs"]["house"]["shape"].update(bay=[2, 4])
        # Test the adjustment independently because the stock hip reader
        # also refuses this unsupported roof key.
        self.assertFalse(wings.adjust(site, record, dict(front_wing=wings.UPPER))
                         ["decisions"]["combinations"]["front_wing"]["applied"])

    def test_export_rechecks_link_mesh_and_exact_owner(self):
        labels = {"synthetic": "SM_Regional02_0135", "strip": "SM_Regional02_0136"}
        index = {k: dict(batch=v, near=[[0, 1]]) for k, v in labels.items()}
        inventory = {k: dict(batch=v, status="fallback", reason="ordinary") for k, v in labels.items()}
        links = {"strip": ("synthetic", False)}
        sources = index, inventory, links
        for cue in (wings.ROOM, wings.RETURN):
            site, record = fixture(cue)
            site["owner"] = index["synthetic"]
            cfg = self.fit(site, record, cue)["record"]
            self.assertEqual(wings.ownership(site, cfg, {"synthetic"}, sources), labels)
            with self.assertRaises(ValueError):
                wings.ownership(site, cfg, set(labels), sources)
            with self.assertRaises(ValueError):
                wings.ownership(site, cfg, {"synthetic"}, (index, inventory, {}))
            tampered = deepcopy(cfg)
            tampered.pop("wing_roof" if cue == wings.ROOM else "wing_canopy")
            with self.assertRaises(ValueError):
                wings.ownership(site, tampered, {"synthetic"}, sources)
            cfg["decisions"]["combinations"]["front_wing"]["consumed_ids"] = ["other"]
            with self.assertRaises(ValueError):
                wings.ownership(site, cfg, {"synthetic"}, sources)
