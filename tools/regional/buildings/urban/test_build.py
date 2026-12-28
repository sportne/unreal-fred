"""Transfer checks for the urban description. No renderer or local evidence cache needed."""

import sys
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from storefronts.form import Assembly
from urban import build, massing, streetside


class UrbanDescriptions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.profiles = build.profiles()
        cls.sites = build.urban_sites.load_sites()
        cls.by_ref = {s["ref"]: k for k, s in cls.sites.items()}
        cls.models = {
            k: build.assemble(s, cls.profiles[k]) for k, s in cls.sites.items()
        }

    def test_light_and_detailed_keep_the_same_entrances_and_landings(self):
        for key, model in self.models.items():
            with self.subTest(site=key):
                light, rich = (
                    {row["id"]: row for row in model[tier]}
                    for tier in ("economy", "detailed")
                )
                openings = model["design"]["doors"]
                landings = {q["door"]: q for q in model["design"]["landings"]}
                self.assertEqual(
                    landings.keys(), {q["id"] for q in openings if not q.get("level")}
                )
                self.assertGreaterEqual(len(landings), 2)
                for door in openings:
                    for uid in [door["id"], *door["leaf_ids"]]:
                        self.assertEqual(light[uid]["loc"], rich[uid]["loc"])
                        self.assertEqual(light[uid]["yaw"], rich[uid]["yaw"])
                    if door["id"] in landings:
                        pad = landings[door["id"]]
                        self.assertGreater(pad["first"], max(pad["edge"]))
                        self.assertEqual(door["yaw"], pad["yaw"])
                        self.assertEqual(len(door["leaf_ids"]), door["leaves"])

    def test_cross_slope_cannot_bury_one_end_of_the_first_riser(self):
        assembly = Assembly({"id": "sloped", "width": 10}, {}, "economy")
        door = {"loc": [3, 0, 0.92], "id": "sloped/porch", "width": 2, "yaw": 0}
        with (
            patch.object(streetside.Run, "level", lambda self, x, y: 0.17 * x),
            self.assertRaisesRegex(ValueError, "Bottom step buried"),
        ):
            streetside.stoop(assembly, door)

    def test_shutter_turns_with_wall_and_reuses_boards(self):
        board = {
            "kind": "board_shutter",
            "at": [0, 0],
            "width": 1,
            "height": 2,
            "z": 0.2,
            "count": 5,
        }
        for tier in ("economy", "detailed"):
            f = Assembly({"id": "hall", "width": 10}, {}, tier)
            f.design["doors"] = []
            streetside.add(
                f,
                {
                    "attachments": {
                        "front": board,
                        "return": dict(board, at=[10, 1], yaw=90, finish="pine"),
                    }
                },
            )
            a, b = f.items.values()
            self.assertEqual(a["mesh"], b["mesh"])
            self.assertEqual(b["yaw"], 90)
            self.assertGreater(b["loc"][0], 10)
            self.assertAlmostEqual(b["loc"][1], 1)
            self.assertNotEqual(a["overrides"], b["overrides"])
            if tier == "economy":
                self.assertEqual(len(f.parts[a["mesh"]]), 6 + board["count"])

    def test_brackets_reach_the_front_trim_and_wall(self):
        for tier in ("economy", "detailed"):
            f = Assembly({"id": "shed", "width": 8}, {}, tier)
            run = streetside.Run(f, "awning", (0, 0), 0)
            streetside.canopy(run, 4, 1.6, 3, {"brackets": True})
            lip = f.items["shed/awning/lip"]
            arm = f.items["shed/awning/bracket/0"]
            self.assertLess(arm["loc"][1], lip["loc"][1] + lip["scale"][1])
            self.assertGreaterEqual(arm["loc"][1] + arm["scale"][1], 0)
            brace = f.parts[f.items["shed/awning/brace/0"]["mesh"]]
            points = [p for _, loop, _ in brace for p in loop]
            self.assertGreaterEqual(max(p[1] for p in points), 0)
            self.assertGreaterEqual(max(p[2] for p in points), arm["loc"][2])

    def test_changing_the_shop_entrance_does_not_move_the_other_two(self):
        key = self.by_ref["U22"]
        profile = deepcopy(self.profiles[key])
        profile["volumes"][0]["walls"]["front"][0]["at"][0] += 0.35
        profile["volumes"][0]["walls"]["front"][0]["z"] += 0.23
        new = build.assemble(self.sites[key], profile)

        def lookup(model):
            return {p["door"]: p for p in model["design"]["landings"]}

        prior = lookup(self.models[key])
        after = lookup(new)
        self.assertEqual(prior.keys(), after.keys())
        moved = [k for k in prior if prior[k] != after[k]]
        self.assertEqual(len(moved), 1)
        self.assertIn("/shop/", moved[0])
        self.assertAlmostEqual(
            after[moved[0]]["toe"][0] - prior[moved[0]]["toe"][0], 0.35
        )
        self.assertGreater(after[moved[0]]["steps"], prior[moved[0]]["steps"])

    def test_elevated_doors_serve_the_two_frontages_without_steps_to_grade(self):
        model = self.models[self.by_ref["U06"]]
        doors = model["design"]["doors"]
        self.assertTrue(
            {"left", "front"} <= {q["side"] for q in doors if not q.get("level")}
        )
        landings = {rec["door"] for rec in model["design"]["landings"]}
        raised = [d for d in doors if d.get("level")]
        self.assertTrue(raised)
        for q in raised:
            self.assertNotIn(q["id"], landings)
            self.assertEqual(q["side"], "left")
            self.assertTrue(
                any(
                    b["at"][1] - b["width"] < q["loc"][1] < b["at"][1]
                    and min(abs(z - q["loc"][2]) for z in b["decks"]) < 0.04
                    for b in model["design"]["decks"]
                )
            )

    def test_entrances_on_different_walls_have_their_own_elevations(self):
        data = self.models[self.by_ref["U13"]]["design"]
        self.assertEqual({q["yaw"] for q in data["doors"]}, {0, 90, 180})
        self.assertEqual(len({q["loc"][2] for q in data["landings"]}), 4)
        self.assertEqual(sum(q["kind"] == "fanlight" for q in data["doors"]), 1)

    def test_changes_do_not_mutate_the_site_or_require_an_address_lookup(self):
        key = self.by_ref["U05"]
        profile = deepcopy(self.profiles[key])
        site = deepcopy(self.sites[key])
        site["id"] = profile["evidence"]["id"] = "test-host"
        profile["patterns"]["upper"]["width"] = 1.03
        profile["volumes"][2]["faces"] = {"front": "limewash", "right": "brick"}
        before = deepcopy((site, profile))
        model = build.assemble(site, profile)
        self.assertEqual(before, (site, profile))
        windows = model["design"]["windows"]
        self.assertTrue(any(p["width"] == 1.03 for p in windows))
        upper = model["design"]["volumes"][2]["exposed"]
        self.assertNotEqual(upper["front"]["finish"], upper["right"]["finish"])
        self.assertTrue(all(q["site"] == "test-host" for q in model["detailed"]))


class AdjacentWalls(unittest.TestCase):
    @staticmethod
    def returns(side, location, height):
        """A tall arch next to a one-story extension crosses its roof height."""
        f = Assembly({"id": "corner", "width": 10}, {}, "economy")
        wall = {
            "id": "hall",
            "box": [0, 0, 10, 10],
            "z": 0,
            "top": 8,
            "walls": {side: [{"use": "arch", "at": [location], "z": 1.4}]},
        }
        boxes = {
            "front": [5, -4, 9, 0],
            "right": [10, 5, 14, 9],
            "left": [-4, 5, 0, 9],
            "rear": [5, 10, 9, 14],
        }
        neighbor = {"id": "annex", "box": boxes[side], "z": 0, "top": height}
        massing.add(
            f,
            [wall, neighbor],
            {"arch": {"kind": "round", "width": 1.4, "height": 4.25}},
        )
        return f.design

    def test_full_height_leftover_strip_can_have_a_single_arch(self):
        for side in massing.FACES:
            with self.subTest(side=side):
                a = self.returns(side, 2, 3.2)
                b = self.returns(side, 2, 6.1)
                self.assertEqual(a["windows"], b["windows"])
                self.assertEqual(len(a["windows"]), 1)
                regions = a["volumes"][0]["exposed"][side]["regions"]
                self.assertAlmostEqual(
                    sum((r - l) * (hi - lo) for l, r, lo, hi in regions), 80 - 4 * 3.2
                )

    def test_buried_openings_are_rejected_but_upper_ones_are_allowed(self):
        for side in massing.FACES:
            with self.subTest(side=side):
                with self.assertRaisesRegex(ValueError, "Overlapping wall"):
                    self.returns(side, 5.2, 3.2)
                self.assertEqual(len(self.returns(side, 6, 1.2)["windows"]), 1)

    def test_overlapping_masses_and_duplicate_rows_are_rejected(self):
        a = {"id": "a", "box": [0, 0, 3, 3], "z": 0, "top": 5}
        massing.check([a, dict(a, id="b", z=5, top=7)])
        with self.assertRaisesRegex(ValueError, "Overlapping rooms"):
            massing.check([a, dict(a, id="b", z=4, top=7)])
        rows = [{"use": "s", "run": [2, 6, 3], "z": 1, "repeat": [2, 3.1]}]
        specs = {"s": {"width": 1, "height": 1.6}}
        self.assertEqual(len(massing.expand(rows, specs)), 6)
        with self.assertRaisesRegex(ValueError, "distinct IDs"):
            massing.expand(rows + rows, specs)


if __name__ == "__main__":
    unittest.main()
