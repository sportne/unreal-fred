"""Coverage and no-regression checks for the single R11A corrective pass."""

import math
import unittest
from unittest.mock import patch

import experiment
import porch_front
from experiment import np, sh, shape
from porch_retry import check_approach
from split_study import Draft, loadable
from validation_wide import PRIOR, TARGET, expand, load, run, source


class WiderNeighbors(unittest.TestCase):
    def test_resampling_includes_both_sources_and_expands_the_prefilter(self):
        def plan(key, x):
            return {"id": key, "footprint": [[x, 0], [x + 4, 0], [x + 4, 4], [x, 4]]}

        plans = {"test": plan("test", 0), "far": plan("far", 21), "outside": plan("outside", 25)}
        extra = {
            "kind": "building",
            "source_feature": "authored",
            "footprint_local": plan("authored", -22)["footprint"],
        }
        with (
            patch.object(experiment, "read", return_value={"units": [extra]}),
            patch.object(experiment, "returns", return_value=np.empty((0, 3))),
        ):
            base = experiment.sample_sites(plans, ["test"], {})["test"]
            site = experiment.sample_sites(plans, ["test"], {}, radius=20)["test"]
        self.assertNotIn("neighbor_radius_m", base)
        self.assertTrue(shape(base["neighbors"]).is_empty)
        self.assertEqual(site["neighbor_radius_m"], 20)
        near = shape(site["neighbors"])
        self.assertTrue(near.covers(sh.box(21, 0, 25, 4)))
        self.assertTrue(near.covers(sh.box(-22, 0, -18, 4)))
        self.assertFalse(near.intersects(sh.Point(26, 2)))
        for radius in (11, 20.01, float("nan"), None):
            with self.assertRaisesRegex(ValueError, "radius"):
                experiment.sample_sites(plans, ["test"], {}, radius=radius)

    def test_named_road_keeps_original_centerline_and_buffer_limits(self):
        plan = {"id": "test", "footprint": [[0, 0], [6, -6], [12, 0], [6, 6]]}
        ref = {
            "id": "test",
            "verified": True,
            "type": "house",
            "name": "4 Test Street",
            "street": "Test St",
            "street_edge": 0,
            "porch_side": "SW",
            "aerial": {
                "id": "test",
                "identified": True,
                "confidence": "high",
                "pin_check": "fixture",
                "source": "fixture",
                "dates": {"N": "a", "S": "b"},
            },
        }

        def wall(distance, width, **options):
            offset = distance * math.sqrt(2)
            road = {
                "name": "Test St",
                "width": width,
                "xy": [[-30, 30 - offset], [30, -30 - offset]],
            }
            return porch_front.pinned_wall(plan, ref, ref, {"road": road}, **options)[0]

        with self.assertRaisesRegex(ValueError, "named road"):
            wall(15.5, 4)
        with self.assertRaisesRegex(ValueError, "named road"):
            wall(15.5, 4, radius=14)
        self.assertAlmostEqual(wall(15.5, 4, radius=14.1)["distance"], 13.5)
        with self.assertRaisesRegex(ValueError, "named road"):
            wall(25.4, 12, radius=20)

    def test_actual_toe_and_approach_checked_even_for_a_valid_midpoint(self):
        plan = {
            "front": 0,
            "footprint": [[0, 0], [6, 0], [6, 6], [0, 6]],
            "access": {"destination": [3, -13]},
        }
        record = {"plan": plan, "neighbors": sh.geometry.mapping(sh.GeometryCollection())}
        entry = {"door_u": 3, "door_y": 0, "toe_y": -1}
        d = Draft(record, {}, entry, [], {})
        with self.assertRaisesRegex(ValueError, "neighborhood"):
            check_approach(d)
        record["neighbor_radius_m"] = 20
        check_approach(d)
        entry["toe_y"] = -21
        with self.assertRaisesRegex(ValueError, "neighborhood"):
            check_approach(d)
        entry["toe_y"] = -1
        # The line itself is clear. Its outer 5 cm intercept this beyond 12 m.
        record["neighbors"] = sh.geometry.mapping(sh.box(3.5, -12.9, 4, -12.4))
        with self.assertRaisesRegex(ValueError, "crosses adjacent"):
            check_approach(d)


@unittest.skipUnless((TARGET / "revised/audit.json").exists(), "local R11A+ inputs required")
class CorrectiveReplay(unittest.TestCase):
    def test_saved_pair_has_only_one_geometry_change(self):
        for name in ("observations.json", "selection.json", "tickets.json"):
            self.assertEqual((TARGET / name).read_bytes(), (PRIOR / name).read_bytes())
        for key, data in expand().items():
            self.assertEqual(loadable(data), load(TARGET / "base" / f"{key}.json"))
        for stage, data in zip(("before", "revised"), run(TARGET), strict=True):
            for key, value in data.items():
                if key != "seconds":
                    self.assertEqual(loadable(value), load(TARGET / stage / f"{key}.json"))
        base = source(PRIOR / "base")[2]
        prior = source(PRIOR / "revised")[2]
        proposed = source(TARGET / "revised")[2]
        changed = []
        for key, log in load(TARGET / "revised/audit.json").items():

            def rows(data, site=key):
                return [p for p in data if p["site"] == site]

            if rows(prior) != rows(proposed):
                changed.append(key)
            if log.get("retained_base"):
                self.assertEqual(rows(base), rows(proposed))
        self.assertEqual(changed, ["VGIN:2313043"])
