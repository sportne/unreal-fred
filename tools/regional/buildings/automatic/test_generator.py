"""Synthetic controls. Do not read any holdout sites, prompts or observations."""

import json
import sys
from copy import deepcopy
from pathlib import Path
from unittest import TestCase

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from automatic import generator


def street(width=7.2, depth=13, walk=-3.5):
    xs = [-5, 0, width / 2, width, width + 5]
    ys = [walk - 6, walk - 4, walk - 2.2, walk - 1.5, walk, 0, depth, depth + 4]
    return {
        "id": "synthetic",
        "ref": "unit",
        "frame": {"origin": [12, 36, 25], "right": [0, 1]},
        "envelope": [[0, 0], [width, 0], [width, depth], [0, depth]],
        "width": width,
        "foundation": -1,
        "floor_count": 2,
        "eave": 5.75,
        "height": 7.84,
        "stations": xs,
        "grade_mm": [[y, -347, -341, -326, -311, -305] for y in ys],
        "curb_y": walk - 1.91,
        "walk": [walk - 1.73, walk],
        "walk_gaps": [],
        "neighbors": [],
        "auxiliary": [],
    }


def neighbor(ring, **options):
    return {"id": "other", "footprint": ring, "eave": 3, **options}


class ResidentialGenerator(TestCase):
    def model(self, site, **reading):
        before = deepcopy(site)
        model = generator.generate(site, reading)
        self.assertEqual(site, before)
        self.assertNotIn("hold", model, model.get("hold", ""))
        self.assertEqual(model["site"]["frame"], site["frame"])
        design = model["design"]
        self.assertTrue(design["doors"])
        self.assertEqual(
            {d["id"] for d in design["doors"]}, {e["door"] for e in design["landings"]}
        )
        ids = {p["id"]: p for p in model["economy"]}
        self.assertEqual(len(ids), len(model["economy"]))
        self.assertTrue(all(k.startswith(site["id"] + "/") for k in ids))
        for d in design["doors"] + design["windows"]:
            self.assertGreater(d["depth"], 0.06)
            self.assertIn(d["id"], ids)
        for stair in design["landings"]:
            self.assertGreater(stair["first"] - max(stair["edge"]), 0)
            self.assertLessEqual(stair["first"] - min(stair["edge"]), 0.22)
        return model

    def test_unknown_replay_and_editable_record(self):
        site = street()
        model = self.model(
            site, roof="unknown", porch=None, entry="unknown", shutters=None
        )
        self.assertEqual(model, self.model(site))
        record = json.loads(json.dumps(model["record"], allow_nan=False))
        self.assertEqual(generator.assemble(site, record), model)
        self.assertTrue(model["decisions"]["entry_estimated"])
        self.assertEqual(model["decisions"]["paths"], ["walk"])
        self.assertEqual(model["design"]["doors"][0]["side"], "front")

    def test_openings_cut_through_the_wall_and_return(self):
        model = self.model(street(), walls="brick", roof="hip", porch="full")
        self.assertEqual(model["design"]["roofs"][0]["kind"], "hip")
        parts = {p["id"]: p for p in model["economy"]}
        for d in model["design"]["windows"] + model["design"]["doors"]:
            if d["side"] != "front":
                continue
            x, _, z = d["loc"]
            for p in parts.values():
                if p["mesh"] != "wall_unit" or p["yaw"] != 0:
                    continue
                a, _, h = p["loc"]
                w, _, height = p["scale"]
                self.assertFalse(a < x < a + w and h < z + 0.4 < h + height)
            frame = model["definitions"][parts[d["id"]]["mesh"]]
            returns = [
                vs
                for slot, vs, _ in frame
                if slot == "dark" and {p[1] for p in vs} == {0, d["depth"]}
            ]
            self.assertEqual(len(returns), 3)

    def test_shallow_yard_and_two_clear_entrances(self):
        site = street(width=9.6, walk=-0.61)
        model = self.model(site, entry="paired", porch="full", bays=4, shutters=True)
        self.assertGreater(model["decisions"]["setback_m"], 1.5)
        design = model["design"]
        self.assertEqual(len(design["doors"]), 2)
        self.assertEqual(len(model["site"]["surround"]["paving"]), 2)
        self.assertTrue(all(d["toe"][1] >= -0.61 for d in design["landings"]))
        posts = model["record"]["courses"]["posts"]["boxes"]
        for l, _, _, r, _, _ in posts:
            for d in design["doors"] + design["windows"]:
                if d["side"] == "front" and d["loc"][2] < 2:
                    self.assertGreater(
                        abs((l + r) / 2 - d["loc"][0]), d["width"] / 2 + 0.08
                    )

    def test_low_scan_strip_unknown_porch_and_lower_rear(self):
        site = street()
        site["roof_points"] = [
            [x, y / 2, 3.1 if y < 5 or y > 20 else 6.2]
            for x in range(1, 7)
            for y in range(1, 26)
        ]
        model = self.model(site, floors=2)
        self.assertEqual(model["decisions"]["porch"], "full")
        a, b = model["design"]["volumes"]
        self.assertAlmostEqual(a["box"][1], 2.5, delta=0.8)
        self.assertEqual(a["box"][3], b["box"][1])
        self.assertGreater(a["top"] - b["top"], 1.5)

    def test_continuous_steep_side_gable_has_no_low_extensions(self):
        site = street(width=9, depth=10)
        site["roof_points"] = [
            [x, y / 5, 2.75 + 0.95 * min(y / 5, 10 - y / 5)]
            for x in range(1, 9)
            for y in range(1, 50)
        ]
        model = self.model(site)
        self.assertEqual(model["decisions"]["roof"], "side_gable")
        self.assertEqual(model["decisions"]["porch"], "none")
        self.assertIsNone(model["decisions"]["rear_break_m"])
        self.assertEqual(model["design"]["volumes"][0]["box"], [0, 0, 9, 10])

    def test_deck_must_clear_grade_beyond_the_stairs(self):
        site = street(width=9)
        for row in site["grade_mm"]:
            row[1:] = [round(1000 * (0.10 * x - 0.42)) for x in site["stations"]]
        model = self.model(site, entry="left", bays=3, porch="full")
        decisions = model["decisions"]
        self.assertEqual(decisions["porch"], "partial")
        self.assertEqual(decisions["entrance_trials"], 2)
        self.assertTrue(any("bury" in s for s in decisions["fallbacks"]))
        for left, y, _, right, back, top in model["record"]["courses"]["deck"]["boxes"]:
            for x in (left, right):
                for v in (y, back):
                    self.assertGreater(top, generator.grade(site, x, v))

    def test_hidden_yard_entry_can_move_to_keep_an_observed_full_porch(self):
        site = dict(street(9.6, walk=-12), approach="yard", foundation=-1.45)
        # Ground falls toward the street and to the right. Only the
        # uphill end can carry both the porch and the full stair.
        for row in site["grade_mm"]:
            row[1:] = [round(-220 - 80 * x + 190 * row[0]) for x in site["stations"]]
        model = self.model(site, porch="full", bays=4)
        d = model["decisions"]
        self.assertEqual(d["porch"], "full")
        self.assertEqual(d["entrance_centers"], [[1.2, 0]])
        self.assertTrue(d["entry_estimated"])
        self.assertEqual(d["paths"], ["yard"])
        self.assertNotIn("entry", model["record"]["evidence"]["observed"])
        for approach, cues in (
            ("yard", dict(porch="full", entry="center")),
            ("yard", dict(porch="partial")),
            ("walk", dict(porch="full")),
        ):
            with self.subTest(approach=approach, cues=cues):
                other = self.model(dict(site, approach=approach), bays=4, **cues)
                self.assertEqual(other["decisions"]["entrance_centers"], [[3.6, 0]])
                self.assertEqual(other["decisions"]["porch"], "canopy")
                self.assertEqual(other["decisions"]["paths"], [approach])

        # With no safe full stair, retain the first bay and its hood.
        for row in site["grade_mm"]:
            row[1:] = [z - 155 for z in row[1:]]
        fallback = self.model(site, porch="full", bays=4)["decisions"]
        self.assertEqual(fallback["entrance_centers"], [[3.6, 0]])
        self.assertEqual(fallback["porch"], "canopy")

    def test_mapped_partial_bounds_own_the_covered_bay(self):
        site = street(width=17.6)
        l, r = 5.436, 9.754
        site["neighbors"] = [
            neighbor(
                [[l, 0], [l, -2.75], [r, -2.75], [r, 0]],
                addressed=False,
                linked=True,
                has_owner=True,
            )
        ]
        for choice in ("unknown", "center", "paired"):
            model = self.model(site, entry=choice, porch="partial")
            part = model["record"]["attachments"]["porch"]
            self.assertGreaterEqual(part["at"][0], l)
            self.assertLessEqual(part["at"][0] + part["width"], r)
            for entry in model["design"]["landings"]:
                self.assertGreater(entry["loc"][0] - entry["extent"] / 2, l)
                self.assertLess(entry["loc"][0] + entry["extent"] / 2, r)

    def test_independent_front_structure_and_linked_porch(self):
        site = street()
        part = neighbor(
            [[0, 0], [0, -2], [7, -2], [7, 0]],
            addressed=False,
            has_owner=True,
            linked=True,
        )
        site["neighbors"] = [part]
        yard = self.model(site)
        self.assertNotEqual(yard["decisions"]["entrance_side"], "front")
        covered = self.model(site, porch="full")
        self.assertEqual(covered["decisions"]["porch_id"], "other")
        self.assertEqual(covered["site"]["neighbors"], [])
        self.assertEqual(covered["site"]["auxiliary"], [part])
        for flag in ("addressed", "has_owner", "linked"):
            changed = deepcopy(site)
            changed["neighbors"][0][flag] = not part[flag]
            self.assertIn("hold", generator.generate(changed, {"porch": "full"}))

    def test_shared_front_roof_and_gap_beside_walk(self):
        site = street(width=9)
        site["envelope"] = [
            [0, 0],
            [2.8, 0],
            [2.8, 1.4],
            [6.2, 1.4],
            [6.2, 0],
            [9, 0],
            [9, 8],
            [0, 8],
        ]
        site["walk_gaps"] = [[-5, 1.32]]
        model = self.model(
            site, roof="side_gable", entry="paired", bays=4, porch="canopy"
        )
        self.assertEqual(len(model["design"]["roofs"]), 1)
        self.assertIn("soffit", model["record"]["courses"])
        self.assertEqual(model["decisions"]["paths"], ["walk", "walk"])
        self.assertGreater(model["site"]["surround"]["paving"][0][0], 1.32)

    def test_party_side_and_no_doorway_on_all_blocked_site(self):
        site = street()
        site["neighbors"] = [neighbor([[0, 0], [0, 13], [-4, 13], [-4, 0]])]
        model = self.model(site, roof="front_gable", entry="left")
        self.assertNotIn("left", [d["side"] for d in model["design"]["windows"]])
        self.assertIn("left", model["design"]["roofs"][0]["flush"])
        site["neighbors"].extend(
            [
                neighbor([[7.2, 0], [10, 0], [10, 13], [7.2, 13]]),
                neighbor([[0, -3], [7.2, -3], [7.2, 0], [0, 0]]),
                neighbor([[0, 13], [7.2, 13], [7.2, 17], [0, 17]]),
            ]
        )
        self.assertIn("hold", generator.generate(site))
