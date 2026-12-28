"""Check supplemental façade controls on synthetic buildings only."""

import json
import sys
from copy import deepcopy
from itertools import pairwise
from pathlib import Path
from unittest import TestCase

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from automatic import generator, rhythm
from automatic.test_generator import neighbor, street


def house(width, bays, floors=2, **options):
    site = street(width)
    reading = {
        "bays": bays,
        "floors": floors,
        "entry": "left",
        "shutters": False,
        "walls": "white",
        "porch": "full" if floors == 2 else "none",
        "roof": "front_gable",
    }
    return site, generator.generate(site, reading | options)["record"]


def front(model):
    return [
        w
        for w in model["design"]["windows"]
        if "/wing/" in w["id"] and w["side"] == "front"
    ]


class Rhythm(TestCase):
    def checked(self, site, record, **hints):
        before = deepcopy((site, record, hints))
        old = generator.assemble(site, record)
        new = rhythm.adjust(record, hints, site)
        self.assertEqual(before, (site, record, hints))
        self.assertEqual(new["evidence"]["rhythm"], hints)
        result = new["decisions"]["rhythm"]
        self.assertEqual(result["declined"], {})
        self.assertEqual(result["applied"], hints)
        self.assertEqual(result["estimated"].keys(), hints.keys())
        model = generator.assemble(site, json.loads(json.dumps(new, allow_nan=False)))
        self.assertEqual(old["design"]["landings"], model["design"]["landings"])
        parts = {p["id"]: p for p in model["economy"]}
        for w in front(model):
            x, y, z = w["loc"]
            self.assertGreater(w["depth"], 0.06)
            insert = model["definitions"][parts[w["id"]]["mesh"]]
            self.assertEqual(
                sum(
                    s == "dark" and {p[1] for p in vs} == {0, w["depth"]}
                    for s, vs, _ in insert
                ),
                3,
            )
            for panel in parts.values():
                if panel["mesh"] != "wall_unit" or panel["yaw"] != 0:
                    continue
                a, b, c = panel["loc"]
                width, _, height = panel["scale"]
                self.assertFalse(
                    b == y and a < x < a + width and c < z + 0.3 < c + height
                )
        return model

    def declined(self, site, record, **hints):
        new = rhythm.adjust(record, hints, site)
        self.assertEqual(
            new["decisions"].pop("rhythm")["declined"].keys(), hints.keys()
        )
        new["evidence"].pop("rhythm")
        self.assertEqual(new, record)

    def test_picture_and_paint(self):
        site, record = house(11.8, 3, 1, shutters=True, walls="brick")
        model = self.checked(site, record, picture="center", door_paint="red")
        picture, *right = front(model)
        self.assertEqual(
            (picture["kind"], picture["panes"], picture["rows"]), ("glass", 3, 1)
        )
        self.assertTrue(picture["lintel"])
        self.assertGreater(picture["width"], 2.1)
        self.assertEqual(len(right), 2)
        (leaf,) = [p for p in model["economy"] if "/leaf/" in p["id"]]
        self.assertEqual(leaf["overrides"]["door"], "oxblood")
        self.assertEqual(record["finishes"], model["record"]["finishes"])

    def test_upper_count_keeps_ground_floor_and_shutters(self):
        site, record = house(4.9, 2, shutters=True)
        model = self.checked(site, record, upper_count=3)
        original = generator.assemble(site, record)
        self.assertEqual(front(original)[1], front(model)[0])
        upper = [w for w in front(model) if w["z"] > 2]
        self.assertEqual(len(upper), 3)
        spans = [
            (w["loc"][0] - w["width"] / 2 - 0.106, w["loc"][0] + w["width"] / 2 + 0.106)
            for w in upper
        ]
        boards = [
            s
            for s in model["record"]["attachments"].values()
            if s["kind"] == "board_shutter" and s["z"] > 2
        ]
        self.assertEqual(len(boards), 6)
        spans.extend((s["at"][0], s["at"][0] + s["width"]) for s in boards)
        spans.sort()
        self.assertGreater(spans[0][0], 0)
        self.assertLess(spans[-1][1], site["width"])
        for (_, a), (b, _) in pairwise(spans):
            self.assertLess(a, b)

    def test_pairs_are_separate_holes(self):
        model = self.checked(*house(8.6, 3), upper_pairs=True)
        upper = [w for w in front(model) if w["z"] > 2]
        self.assertEqual(len(upper), 6)
        model = self.checked(
            *house(10, 4, 1, entry="right", walls="brick"), left_pair=True
        )
        a, b, *rest = front(model)
        self.assertGreater(b["loc"][0] - a["loc"][0] - a["width"], 0.212)
        self.assertEqual(len(rest), 2)

    def test_stacked_bay_has_wall_contact_and_underside_clear_of_cover(self):
        model = self.checked(*house(9.3, 4), upper_bay=True)
        record = model["record"]
        main, bay = model["design"]["volumes"]
        self.assertFalse(bay["exposed"]["rear"]["regions"])
        l, y, r, rear = bay["box"]
        self.assertEqual(rear, main["box"][1])
        self.assertEqual(len([w for w in front(model) if w["loc"][1] == y]), 2)
        self.assertEqual(len([w for w in front(model) if w["z"] > 2]), 4)
        for a, b, z, t in main["exposed"]["front"]["regions"]:
            self.assertFalse(a < r and b > l and z < bay["top"] and t > bay["z"])
        (floor,) = record["courses"]["bay_floor"]["boxes"]
        porch = record["attachments"]["porch"]
        self.assertGreater(floor[2], porch["z"] + porch["rise"] + 0.085)
        self.assertEqual(floor[5], bay["z"])
        self.assertEqual(record["roofs"]["upper_bay"]["box"], bay["box"])

    def test_narrow_blocked_or_obscured(self):
        self.declined(*house(4.2, 2, shutters=True), upper_count=3)
        self.declined(*house(8, 3, 1, entry="center"), picture="center")
        self.declined(*house(8, 3, 1, entry="paired"), door_paint="red")
        site, record = house(10, 4, 1, entry="right")
        site["neighbors"] = [neighbor([[0, -1], [0.53, -1], [0.53, 0], [0, 0]])]
        self.declined(site, record, left_pair=True)
        site, record = house(9.3, 4)
        record["attachments"]["porch"]["rise"] += 0.32
        self.declined(site, record, upper_bay=True)

    def test_unrelated_and_unsupported_controls(self):
        site, record = house(9, 3, 1)
        copy = rhythm.adjust(record, {"dormers": "pair"}, site)
        self.assertEqual(copy, record)
        self.assertIsNot(copy["volumes"][0], record["volumes"][0])
        self.declined(site, record, door_paint="blue", upper_count=3, upper_pairs=1)
