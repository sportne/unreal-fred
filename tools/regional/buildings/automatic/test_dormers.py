"""Exercise the optional grouping with the unchanged Light assembler."""

import json
import sys
from copy import deepcopy
from pathlib import Path
from unittest import TestCase

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from automatic import dormers, generator
from automatic.test_generator import street
from residential.roof_planes import SEAT
from urban.test_roofs import area, contains


class Dormers(TestCase):
    def setUp(self):
        self.site = street(width=10, depth=9)
        self.site.update(eave=3.1, height=7.2, floor_count=1)
        model = generator.generate(self.site, {"floors": 1, "roof": "side_gable"})
        self.record = model["record"]
        self.roof = self.record["roofs"]["house"]

    def check_model(self, cue, groups, panes):
        saved = deepcopy(self.record)
        before = generator.assemble(self.site, self.record)
        result = dormers.add(self.record, cue)
        self.assertEqual(self.record, saved)
        model = generator.assemble(self.site, json.loads(json.dumps(result)))
        for key in ("doors", "landings", "volumes"):
            self.assertEqual(model["design"][key], before["design"][key])

        spec = model["design"]["roofs"][0]
        self.assertEqual(len(spec["dormers"]), groups)
        self.assertEqual(spec["peak"], before["design"]["roofs"][0]["peak"])
        parts = {item["id"]: item["mesh"] for item in model["economy"]}

        def faces(key):
            return model["definitions"][parts[key]]

        tag = self.site["id"] + "/roof/house/"
        windows = [w for w in model["design"]["windows"] if "/dormer/" in w["id"]]
        self.assertEqual(len(windows), panes)
        for w in windows:
            x, _, z = w["loc"]
            key = w["id"].split("/row/")[0]
            panels = [[(u, h) for u, _, h in vs] for _, vs, _ in faces(key + "/wall")]
            for offset, solid in ((0, False), (w["width"] / 2 + 0.04, True)):
                p = x + offset, z + 0.5 * w["height"]
                self.assertEqual(any(contains(poly, p) for poly in panels), solid)
            returns = [
                vs
                for slot, vs, _ in faces(w["id"])
                if slot == "dark" and {p[1] for p in vs} == {0, w["depth"]}
            ]
            self.assertEqual(len(returns), 3)
            self.assertGreater(w["depth"], 0.06)

        # The shed lips are the only double coverage in plan. Both cheeks
        # must disappear into the front pitch before the main ridge.
        skin = faces(tag + "skin")
        old = before["definitions"][
            next(p["mesh"] for p in before["economy"] if p["id"] == tag + "skin")
        ]
        extra = sum(area(p) for _, p, _ in skin) - sum(area(p) for _, p, _ in old)
        lip = 0
        for i, row in enumerate(spec["dormers"]):
            width = row["width"] * row["count"] + row["gap"] * (row["count"] - 1) + 0.42
            lip += 0.18 * width
            cheeks = faces(f"{tag}dormer/{i}/cheeks")
            self.assertLess(
                max(v for _, p, _ in cheeks for _, v, _ in p), spec["ridge"]
            )
            self.assertGreater(
                min(v for _, p, _ in cheeks for _, v, _ in p), spec["box"][1]
            )
            self.assertGreater(row["center"] - width / 2, spec["box"][0])
            self.assertLess(row["center"] + width / 2, spec["box"][2])
        self.assertAlmostEqual(extra, lip)
        self.assertTrue(all(area(p) > 0 and abs(area(uv)) > 0 for _, p, uv in skin))
        self.assertAlmostEqual(
            max(h for _, p, _ in skin for _, _, h in p), spec["peak"]
        )

    def test_front_openings_and_caps(self):
        for cue, groups, panes in (("single", 1, 1), ("pair", 2, 2), ("wide", 1, 3)):
            with self.subTest(cue=cue):
                self.check_model(cue, groups, panes)

    def test_short_offset_ridge_and_flush_edge(self):
        self.roof["shape"].update(ridge=3.1, rise=2.55, flush=["rear", "right"])
        self.check_model("pair", 2, 2)
        self.roof["shape"].update(flush=["front"])
        self.check_model("wide", 1, 3)

    def test_unsupported_shapes_and_manual_edits(self):
        self.assertEqual(dormers.add(self.record, None), self.record)
        for change in (
            {"axis": "y"},
            {"kind": "hip"},
            {"kind": "flat"},
            {"rise": SEAT},
            {"rise": 1.85},
            {"ridge": 1.12},
            {"dormers": [{"center": 3.0}]},
            {"bay": [1, 4, -1, 5, 0.1]},
            {"rear_start": 4.7, "rear_ridge": 6.2},
        ):
            with self.subTest(change=change):
                case = deepcopy(self.record)
                case["roofs"]["house"]["shape"].update(change)
                result = dormers.add(case, "pair")
                self.assertEqual(case["roofs"], result["roofs"])
                self.assertTrue(result["decisions"]["fallbacks"])
        self.roof["box"][2] = 4
        for cue in ("wide", "pair"):
            self.assertEqual(
                self.record["roofs"], dormers.add(self.record, cue)["roofs"]
            )
        with self.assertRaises(ValueError):
            dormers.add(self.record, "unobserved")


class FrontGable(TestCase):
    def setUp(self):
        self.site = street(width=10, depth=11)
        self.site.update(eave=3.1, height=7.2, floor_count=1)
        self.record = generator.generate(
            self.site, {"floors": 1, "roof": "front_gable"}
        )["record"]
        self.shape = self.record["roofs"]["house"]["shape"]
        self.shape["ridge"] = 7.0
        self.shape["loft"][0]["centers"] = [7.0]
        self.scan(6.1, 0.72, 0.72)

    def scan(self, crest, left, right):
        self.site["roof_points"] = [
            [u, v, 7.1 - abs(u - crest) * (left if u < crest else right)]
            for u in (i * 0.5 + 0.25 for i in range(20))
            for v in range(1, 11)
        ]

    def test_independent_slope_support_and_real_attic_cuts(self):
        saved = deepcopy(self.record)
        single = dormers.balance(self.record, site=self.site)
        shape = single["roofs"]["house"]["shape"]
        self.assertEqual(shape["ridge"], 6.5)
        self.assertEqual(shape["loft"][0]["centers"], [6.5])
        self.assertEqual(shape["rise"], self.shape["rise"])
        pair = dormers.balance(self.record, attic_pair=True, site=self.site)
        self.assertEqual(self.record, saved)
        model = generator.assemble(self.site, pair)
        lights = [
            w for w in model["design"]["windows"] if "/roof/house/edge/" in w["id"]
        ]
        self.assertEqual(len(lights), 2)
        self.assertAlmostEqual(sum(w["loc"][0] for w in lights) / 2, 6.5)
        self.assertTrue(all(w["depth"] > 0.06 for w in lights))
        self.assertEqual(pair, dormers.balance(self.record, True, site=self.site))

    def test_preserve_unusual_shapes_and_weak_scans(self):
        self.assertEqual(self.record, dormers.balance(self.record))
        for crest, left, right in ((7, 0.53, 1.21), (7, 0.71, 0.71), (6.1, 0.44, 1.05)):
            self.scan(crest, left, right)
            self.assertEqual(self.record, dormers.balance(self.record, site=self.site))
        self.scan(6.1, 0.72, 0.72)
        self.site["roof_points"] = [p for p in self.site["roof_points"] if p[0] < 6]
        self.assertEqual(self.record, dormers.balance(self.record, site=self.site))

    def test_no_space_compound_roof_or_authored_loft(self):
        self.shape["rise"] = 1.7
        result = dormers.balance(self.record, True, site=self.site)
        self.assertEqual(self.record["roofs"], result["roofs"])
        self.assertTrue(result["decisions"]["fallbacks"])
        self.shape["rise"] = 4.1
        self.record["roofs"]["wing"] = deepcopy(self.record["roofs"]["house"])
        self.assertEqual(self.record, dormers.balance(self.record, site=self.site))
        del self.record["roofs"]["wing"]
        self.shape["loft"][0]["centers"] = [5.85]
        self.assertEqual(self.record, dormers.balance(self.record, site=self.site))
