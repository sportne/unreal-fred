"""Guard the optional approach estimates independently of the frozen trial."""

import json
import sys
from copy import deepcopy
from pathlib import Path
from unittest import TestCase

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from automatic import approach, generator
from automatic.test_generator import neighbor, street


def link(site, ring, owner):
    site["auxiliary"] = [
        neighbor(
            ring,
            linked=True,
            inventory_parent=site["id"],
            has_owner=owner,
            addressed=False,
        )
    ]
    return site


def projected():
    site = street(width=5, depth=14)
    site["front_span"] = [-5.9, 5]
    site["envelope"] = [[0, 0], [5, 0], [5, 14], [-5.9, 14], [-5.9, 1.8], [0, 1.8]]
    return link(site, [[-5.9, 0], [0, 0], [0, 1.8], [-5.9, 1.8]], True)


class Approach(TestCase):
    def model(self, site, cues, **hints):
        before = deepcopy((site, cues))
        first = generator.generate(site, cues)
        revised = approach.refine(site, cues, hints)
        self.assertEqual(before, (site, cues))
        self.assertNotIn("hold", revised)
        self.assertEqual(revised["site"]["frame"], site["frame"])
        self.assertEqual(first["evidence"]["observed"], revised["evidence"]["observed"])
        self.assertTrue(revised["decisions"]["entry_estimated"])
        self.assertEqual(revised["decisions"]["approach_estimates"], hints)
        self.assertNotIn("entry", revised["decisions"]["observed"])
        replay = json.loads(json.dumps(revised["record"], allow_nan=False))
        self.assertEqual(generator.assemble(site, replay), revised)
        return revised

    def test_unowned_compact_platform_requires_supported_steps(self):
        site = link(
            street(width=8),
            [[4.4, 0], [4.4, -0.6], [5, -1.3], [6.3, -1.3], [6.9, -0.6], [6.9, 0]],
            False,
        )
        reading = {"porch": "none", "shutters": True}
        first = generator.generate(site, reading)
        self.assertEqual(first, approach.refine(site, reading, {}))
        corrected = self.model(site, reading, steps="right")
        self.assertNotIn("porch_id", corrected["decisions"])
        self.assertEqual(corrected["decisions"]["consumed_ids"], ["other"])
        (landing,) = corrected["design"]["landings"]
        self.assertAlmostEqual(landing["loc"][0], 5.65)
        self.assertGreaterEqual(landing["steps"], 2)
        self.assertEqual(corrected["site"]["auxiliary"], site["auxiliary"])
        for change in [
            {"has_owner": True},
            {"addressed": True},
            {"linked": False},
            {"inventory_parent": "elsewhere"},
        ]:
            blocked = deepcopy(site)
            blocked["auxiliary"][0].update(change)
            self.assertEqual(
                approach.refine(blocked, reading, {"steps": "right"}),
                generator.generate(blocked, reading),
            )

    def test_observed_door_and_obstructed_front_are_protected(self):
        site = street()
        cues = {"entry": "right", "roof": "hip"}
        self.assertEqual(
            approach.refine(site, cues, {"steps": "left"}),
            generator.generate(site, cues),
        )
        for owner in (True, False):
            linked = link(street(), [[0, 0], [0, -3.2], [7.2, -3.2], [7.2, 0]], owner)
            self.assertEqual(
                approach.refine(linked, {}, {"steps": "right"}),
                generator.generate(linked, {}),
            )

    def test_step_direction_on_a_full_porch(self):
        site = link(street(width=8.6), [[0.4, 0], [0.4, -2], [8.2, -2], [8.2, 0]], True)
        reading = {"porch": "full", "bays": 3}
        for side, target in [("left", 1.74), ("right", 6.86), ("center", 4.3)]:
            model = self.model(site, reading, steps=side)
            self.assertAlmostEqual(
                model["design"]["doors"][0]["loc"][0], target, delta=0.1
            )
            self.assertEqual(model["decisions"]["porch_id"], "other")
            self.assertEqual(model["decisions"]["consumed_ids"], ["other"])

    def test_visible_projection_alone_has_no_vehicle_opening(self):
        site = projected()
        site["auxiliary"] = []
        result = self.model(site, {"porch": "partial"}, projection="right")
        self.assertEqual(len(result["design"]["doors"]), 1)
        self.assertLess(result["design"]["doors"][0]["loc"][0], 0)
        self.assertEqual(result["decisions"]["consumed_ids"], [])

    def test_garage_has_a_clear_apron_and_no_pedestrian_stairs(self):
        site = projected()
        model = self.model(site, {"porch": "partial", "floors": 1}, garage="right")
        door, garage = model["design"]["doors"]
        self.assertLess(door["loc"][0], 0)
        self.assertGreater(garage["loc"][0], 0)
        self.assertEqual(garage["role"], "garage")
        self.assertGreater(garage["width"], 2.72)
        self.assertEqual(len(garage["leaf_ids"]), 2)
        self.assertEqual(model["decisions"]["porch_id"], "other")
        self.assertEqual(model["decisions"]["consumed_ids"], ["other"])
        cover = model["record"]["attachments"]["porch"]
        self.assertLess(cover["at"][0] + cover["width"], 0)
        self.assertAlmostEqual(cover["at"][1], 1.8)
        self.assertEqual(model["design"]["landings"][1]["steps"], 1)
        self.assertFalse(
            any(
                p["id"].startswith(garage["id"] + "/steps/step/")
                for p in model["economy"]
            )
        )
        (walk,) = model["site"]["surround"]["paving"]
        self.assertLess(walk[2], 0)

    def test_no_claim_across_owner_conflict_or_steep_garage_crossfall(self):
        cues = {"porch": "partial"}
        for item in ("different_parent", "occupied", "slope", "conflict"):
            site = projected()
            hints = {"garage": "right"}
            if item == "different_parent":
                site["auxiliary"][0]["inventory_parent"] = "another"
            elif item == "occupied":
                site["auxiliary"][0]["addressed"] = True
            elif item == "slope":
                for row in site["grade_mm"]:
                    row[1:] = [-500, -460, -390, -170, -120]
            else:
                hints["steps"] = "right"
            self.assertEqual(
                approach.refine(site, cues, hints), generator.generate(site, cues)
            )
