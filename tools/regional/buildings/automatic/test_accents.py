"""Synthetic additions on the existing Light wall and roof assemblies."""

import json
import sys
from copy import deepcopy
from itertools import product
from pathlib import Path
from unittest import TestCase

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from automatic import accents, dormers, generator
from automatic.test_generator import street
from urban.test_roofs import compile_roof, heights


def house(kind="side_gable", wing=False):
    site = street(width=12, depth=9, walk=-5)
    site.update(floor_count=1, eave=3, height=6.8)
    if wing:
        site["envelope"] = [[0, 0], [5, 0], [5, -1.5], [12, -1.5], [12, 9], [0, 9]]
    model = generator.generate(
        site, {"floors": 1, "roof": kind, "entry": "left", "porch": "none"}
    )
    return site, model["record"]


class Accents(TestCase):
    def replay(self, site, record, **hints):
        original = deepcopy(record)
        before = generator.assemble(site, record)
        result = accents.adjust(record, hints, site)
        self.assertEqual(record, original)
        self.assertEqual(result, accents.adjust(result, hints, site))
        saved = json.loads(json.dumps(result, allow_nan=False))
        model = generator.assemble(site, saved)
        for key in ("windows", "doors", "landings", "roofs"):
            self.assertEqual(before["design"][key], model["design"][key])
        items = {p["id"]: p for p in model["economy"]}
        self.assertEqual(len(items), len(model["economy"]))
        for old in before["economy"]:
            self.assertEqual(items[old["id"]], old)
        return model

    def test_stack_seated_in_pitch_beside_dormers(self):
        site, record = house()
        record = dormers.add(record, "pair")
        model = self.replay(site, record, chimney="left")
        shaft = model["record"]["volumes"][-1]
        self.assertEqual(shaft["id"], "chimney")
        l, a, r, b = shaft["box"]
        host = compile_roof(record["roofs"]["house"])
        for x, y in product((l, (l + r) / 2, r), (a, (a + b) / 2, b)):
            (z,) = heights(host, x, y)
            self.assertLess(shaft["z"], z)
            self.assertGreater(shaft["top"], z + 0.25)
        self.assertLess(
            r + 0.055, record["roofs"]["house"]["shape"]["dormers"][0]["center"] - 0.67
        )
        courses = model["record"]["courses"]
        self.assertEqual(courses["crown"]["boxes"][0][2], shaft["top"])
        self.assertEqual(
            courses["crown"]["boxes"][0][5], courses["flue"]["boxes"][0][2]
        )

    def test_offset_patch_requires_visual_observation(self):
        site, record = house()
        site["roof_points"] = [[7.4, 3.1, 7.3], [7.4, 3.8, 7.4], [7.7, 3.2, 7.3]]
        self.assertEqual(accents.adjust(record, {}, site), record)
        model = self.replay(site, record, chimney="offset")
        data = model["decisions"]["accents"]["chimney"]
        self.assertTrue(data["applied"])
        self.assertEqual(data["center_m"], [7.4, 3.2])

    def test_projecting_and_centered_peaks(self):
        for side, kind in (("right", "side_gable"), ("center", "hip")):
            with self.subTest(side=side):
                site, record = house(kind, side == "right")
                model = self.replay(site, record, front_peak=side, peak_color="tan")
                data = model["decisions"]["accents"]["front_peak"]
                self.assertTrue(data["applied"])
                cap = model["record"]["attachments"]["front_peak"]
                self.assertEqual(cap["fascia"], generator.WALLS["tan"])
                x, back = cap["at"]
                wall = next(v for v in record["volumes"] if v["id"] == data["support"])
                self.assertGreater(x, wall["box"][0])
                self.assertLess(x + cap["width"], wall["box"][2])
                self.assertLess(back - cap["depth"], wall["box"][1])
                roof = record["roofs"]["house"]
                self.assertLess(data["top_m"], roof["eave"] + roof["shape"]["rise"])
                # The gable's entire rear line disappears into the host.
                if side == "right":
                    self.assertNotEqual(wall["id"], "house")
                    self.assertLess(cap["z"], wall["top"])
                    host = compile_roof(roof)
                    for u in (x, (2 * x + cap["width"]) / 2, x + cap["width"]):
                        self.assertGreater(next(heights(host, u, back)), data["top_m"])
                else:
                    self.assertEqual(wall["id"], "house")
                    self.assertAlmostEqual(x + cap["width"] / 2, site["width"] / 2)
                    self.assertTrue(wall["top"] < cap["z"] < wall["top"] + 0.17)
                    pitch = (roof["shape"]["rise"] - 0.17) / (4.5 + 0.23)
                    self.assertGreater(
                        roof["eave"] + 0.17 + (back + 0.23) * pitch, data["top_m"]
                    )

    def test_declined_controls_leave_existing_parts_intact(self):
        site, record = house()
        record = dormers.add(record, "pair")
        record["roofs"]["house"]["shape"]["dormers"][0]["center"] = 1.3
        out = accents.adjust(record, {"chimney": "left"}, site)
        self.assertFalse(out["decisions"]["accents"]["chimney"]["applied"])
        self.assertEqual(out["volumes"], record["volumes"])
        for kind, cue in (
            ("side_gable", "right"),
            ("front_gable", "right"),
            ("flat", "center"),
        ):
            site, record = house(kind)
            model = self.replay(site, record, front_peak=cue)
            self.assertFalse(model["decisions"]["accents"]["front_peak"]["applied"])
            self.assertEqual(model["record"]["attachments"], record["attachments"])
        with self.assertRaises(ValueError):
            accents.adjust(record, {"chimney": "left"}, dict(site, id="another"))
