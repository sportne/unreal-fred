"""R11C in-memory tests. No creation of scenes, transfers, caches or review data."""

import json
import unittest
from copy import deepcopy
from unittest.mock import patch

import batch_fit as batch
from test_observation import fixture

R11 = batch.exp.OUT.parent
KIT = R11.parent / "R9/kit/transfer.json"


def site(z=16.4):
    return {
        "plan": {
            "id": "test",
            "front": 0,
            "ground": 10,
            "footprint": [[0, 0], [9, 0], [9, 12], [0, 12]],
            "access": {
                "mode": "road",
                "door": [4.5, 0],
                "road": "Main St",
                "destination": [4.5, -8],
            },
            "suppress": [],
        },
        "neighbors": batch.sh.geometry.mapping(batch.sh.Polygon()),
        "xyz": [[x + 0.5, y + 0.5, z] for x in range(9) for y in range(12)],
    }


def reading(verified=True, **fields):
    ticket, raw, identity = fixture()
    raw.update(roof="flat", finish="brick", porch=False, porch_span="none")
    raw.update(fields)
    return batch.observation.parse(ticket, raw, identity if verified else None)


def door(result):
    return next(p for p in result["placements"] if p["mesh"] == "fitted_door")


def geometry(result):
    return [
        {k: v for k, v in p.items() if k not in ("overrides", "wall_uv")}
        for p in result["placements"]
    ]


class Inputs(unittest.TestCase):
    def test_missing_data_is_local_hold(self):
        s = site()
        for bad in (
            None,
            {},
            {"plan": {}},
            dict(s, neighbors=None),
            dict(s, xyz=[]),
            dict(s, xyz=[[0, 0, float("nan")]]),
            dict(s, neighbor_radius_m=100),
            dict(s, plan=dict(s["plan"], front=True)),
            dict(s, plan=dict(s["plan"], footprint=None)),
            dict(s, plan=dict(s["plan"], ground=None)),
            dict(s, plan=dict(s["plan"], access={"door": []})),
        ):
            with self.subTest(bad=type(bad)):
                result = batch.fit(bad)
                self.assertEqual(result["stage"], "held")
                self.assertTrue(result["issues"] and result["audit"]["holds"]["baseline"])
                self.assertFalse(result["placements"])
                json.dumps(result, allow_nan=False)

    def test_unsupported_grade_or_weak_roof(self):
        with patch.object(batch.exp, "grade", side_effect=ValueError("terrain gap")):
            result = batch.fit(site())
            self.assertIn("terrain gap", result["issues"])
            self.assertEqual(result["audit"]["grade"]["status"], "held")
        result = batch.fit(site(11))
        self.assertIn("weak roof support", result["issues"])
        self.assertEqual(result["audit"]["roof"]["status"], "held")

    def test_flat_cap_needs_a_distributed_band_at_a_plausible_height(self):
        source = site()
        profile = {"roof": "flat", "ridge": "auto"}
        mass = batch.followup.infer_shared(source["plan"], source["xyz"])
        mass["roofs"][0].update(kind="gable", peak=18)
        accepted = batch._cap(source, mass, profile, 10.3)
        self.assertEqual(accepted["roofs"][0]["kind"], "flat")
        self.assertAlmostEqual(accepted["peak"], 16.4)
        for bad in (
            dict(source, xyz=source["xyz"][:20]),
            dict(source, xyz=[[x, y, z + (i % 3)] for i, (x, y, z) in enumerate(source["xyz"])]),
            site(31),
        ):
            self.assertIsNone(batch._cap(bad, mass, profile, 10.3))

    def test_flat_cap_cannot_erase_a_minority_wing(self):
        source = site()
        mass = batch.followup.infer_shared(source["plan"], source["xyz"])
        mass["boxes"] = [[0, 0, 9, 10], [0, 10, 9, 12]]
        mass["roofs"].append(dict(mass["roofs"][0], kind="gable", eave=12.4, peak=13.4))
        for point in source["xyz"]:
            if point[1] > 10:
                point[2] -= 3
        # A common 16.4 m cap has zero median error despite missing the wing by 3 m.
        error = abs(batch.np.asarray(source["xyz"])[:, 2] - 16.4)
        self.assertEqual(batch.np.median(error), 0)
        self.assertEqual((error > 2.9).sum(), 18)
        before = deepcopy(mass)
        with self.assertRaisesRegex(ValueError, "secondary roofs"):
            batch._cap(source, mass, {"roof": "flat", "ridge": "auto"}, 10.3)
        self.assertEqual(mass, before)

    def test_gable_axes_are_relative_to_observed_street(self):
        for edge, expected in enumerate(("parallel", "perpendicular", "parallel", "perpendicular")):
            cue = reading(roof="side_gable", street_edge=edge, porch_side=None)
            self.assertEqual(batch._profile(site(), cue)["ridge"], expected)
        with self.assertRaisesRegex(ValueError, "unknown gable"):
            batch._profile(site(), reading(roof="front_gable", street_edge=None))


@unittest.skipUnless(KIT.exists(), "needs the local R9 transfer")
class Synthetic(unittest.TestCase):
    def setUp(self):
        grade = patch.object(batch.exp, "grade", lambda xy: [10.0] * len(xy))
        grade.start()
        self.addCleanup(grade.stop)
        self.site = site()
        self.base = batch.fit(self.site)
        self.assertEqual(self.base["stage"], "visual review")

    def revised(self, cue):
        return batch.fit(self.site, cue, baseline=self.base)

    def test_unverified_pin_or_wrong_site_preserves_stage_two(self):
        self.assertEqual(self.base["audit"]["maturity"], 2)
        ticket, _, _ = fixture()
        self.assertEqual(self.revised(batch.observation.parse(ticket)), self.base)
        for cue in (
            {},
            reading(identified=False),
            reading(confidence="low"),
            reading(pin_check=None),
            dict(reading(), id="wrong site"),
        ):
            result = self.revised(cue)
            self.assertEqual(result["placements"], self.base["placements"])
            self.assertEqual(result["audit"]["maturity"], 2)
            self.assertIn("observation", result["audit"]["holds"])

    def test_finish_updates_tiles_without_inventing_use_or_openings(self):
        old = deepcopy(self.base)
        cue = reading(verified=False, roof="other", stories=6, entrance_edge=0, approach="left")
        revised = self.revised(cue)
        self.assertEqual(self.base, old)
        self.assertEqual(geometry(revised), geometry(old))
        log = revised["audit"]
        self.assertEqual(log["maturity"], 3)
        self.assertEqual(log["use"], "unknown")
        self.assertEqual(log["applied"], ["finish"])
        self.assertGreaterEqual(log["holds"].keys(), {"stories", "roof", "entrance"})
        self.assertEqual(revised["entry"]["finish"], "brick")
        for before, after in zip(old["placements"], revised["placements"], strict=True):
            if after["mesh"] in ("wall_unit", "gable"):
                self.assertEqual(after["overrides"], {"cream": "d_brick"})
                self.assertNotEqual(before["wall_uv"], after["wall_uv"])
            else:
                self.assertEqual(before, after)
        for cue in (reading(field_confidence={"finish": "low"}), reading(wall_material="siding")):
            self.assertEqual(self.revised(cue)["placements"], old["placements"])

    def test_floor_and_roof_proposals_are_independent(self):
        revised = self.revised(reading(stories=1, roof="other"))
        self.assertEqual(revised["audit"]["applied"], ["stories", "finish"])
        self.assertEqual(revised["entry"]["levels"], 1)
        self.assertEqual(revised["mass"]["eave"], self.base["mass"]["eave"])
        self.assertEqual(door(revised), door(self.base))
        high = batch.fit(site(17.8), reading(stories=1))
        self.assertEqual(high["entry"]["levels"], 2)
        self.assertIn("median roof error", high["audit"]["holds"]["stories"])
        self.assertEqual(high["audit"]["applied"], ["finish"])

    def test_bad_paint_transfer_does_not_replace_checked_geometry(self):
        adapt = batch.adapt

        def corrupt(*args):
            rows, info = adapt(*args)
            panel = next(p for p in rows if p["mesh"] == "wall_unit")
            panel[field] = value
            return rows, info

        for field, value in (("loc", [0, 0, 0]), ("overrides", {}), ("wall_uv", [1, 1, 1, 1])):
            with (
                self.subTest(field=field, value=value),
                patch.object(batch, "adapt", side_effect=corrupt),
            ):
                revised = self.revised(reading())
                self.assertEqual(revised["placements"], self.base["placements"])
                self.assertEqual(revised["audit"]["applied"], [])
                self.assertIn("painted placement", revised["audit"]["holds"]["finish"])

    def test_inspection_rejection_does_not_cancel_finish(self):
        with patch.object(
            batch, "inspect_fit", return_value={"issues": ["buried step or landing"]}
        ):
            result = self.revised(reading(stories=1))
        self.assertIn("buried step", result["audit"]["holds"]["stories"])
        self.assertEqual(result["audit"]["applied"], ["finish"])
        self.assertEqual(geometry(result), geometry(self.base))

    def test_missing_common_samples_prevent_new_geometry(self):
        with patch.object(
            batch, "_measure", return_value={"samples": 8, "total": 9, "median_m": 0.1}
        ):
            result = self.revised(reading(stories=1))
        self.assertIn("incomplete common roof", result["audit"]["holds"]["stories"])
        self.assertEqual(result["audit"]["applied"], ["finish"])

    def test_direct_door_evidence_and_full_route_required(self):
        confirmed = reading(approach="left", entrance_edge=0)
        result = self.revised(confirmed)
        self.assertEqual(result["audit"]["applied"], ["entrance", "finish"])
        self.assertNotEqual(door(self.base)["loc"], door(result)["loc"])
        self.assertEqual(result["audit"]["entrance"]["route"], "clear in plan")
        self.assertEqual(result["plan"]["front"], 0)
        for cue in (
            reading(approach="left"),
            reading(entrance_edge=0),
            reading(approach="left", entrance_edge=0, street="Other St"),
            reading(approach="left", entrance_edge=0, confidence="moderate"),
            reading(
                approach="left",
                entrance_edge=0,
                edges=[{"edge": 0, "confidence": "high", "doors": 0}],
            ),
        ):
            self.assertEqual(door(self.revised(cue)), door(self.base))
        with patch.object(
            batch.porch_retry, "check_approach", side_effect=ValueError("blocked route")
        ):
            blocked = self.revised(confirmed)
        self.assertEqual(door(blocked), door(self.base))
        self.assertIn("blocked route", blocked["audit"]["holds"]["entrance"])

    def test_mapped_projection_remains_an_obstacle(self):
        s = site()
        s["neighbors"] = batch.sh.geometry.mapping(batch.sh.box(0, -2, 2.5, -0.01))
        before = deepcopy(s)
        original = batch.fit(s)
        result = batch.fit(
            s, reading(approach="left", entrance_edge=0, porch=True, porch_span="full")
        )
        self.assertEqual(s, before)
        self.assertEqual(door(result), door(original))
        self.assertTrue(result["audit"]["entrance"]["unchanged"])
        self.assertIn("entrance", result["audit"]["holds"])
        self.assertIn("porch", result["audit"]["holds"])

    def test_stale_drafts_do_not_bypass_checks(self):
        self.assertEqual(batch.fit(self.site, baseline={"stage": "visual review"}), self.base)
        broken = deepcopy(self.base)
        door(broken)["loc"][0] += 1
        self.assertEqual(batch.fit(self.site, baseline=broken), self.base)
        other = dict(self.site, neighbors=batch.sh.geometry.mapping(batch.sh.box(-1, -2, 10, 2)))
        rejected = batch.fit(other, baseline=self.base)
        self.assertEqual(rejected["stage"], "held")
        self.assertFalse(rejected["placements"])


@unittest.skipUnless(
    KIT.exists()
    and (R11 / "Aplus/base/inputs.json").exists()
    and (R11 / "B/observations.json").exists(),
    "requires the local R11A+ controls and the R11B observations",
)
class Replay(unittest.TestCase):
    def test_paired_replay_against_saved_controls(self):
        def read(path):
            return json.loads((R11 / path).read_bytes())

        sites = read("Aplus/base/inputs.json")
        rows = read("Aplus/base/placements.json")
        cues = read("B/observations.json")
        self.assertEqual(len(sites), 8)
        actions = []
        for key, record in sites.items():
            with self.subTest(key=key):
                original = deepcopy(record)
                base = batch.fit(record)
                self.assertEqual(base["placements"], [r for r in rows if r["site"] == key])
                result = batch.fit(record, cues[key], baseline=base)
                self.assertEqual(result, batch.fit(record, cues[key]))
                self.assertEqual(record, original)
                self.assertEqual(result["stage"], "visual review")
                self.assertFalse(result["checks"]["issues"] + result["checks"]["warnings"])
                self.assertEqual(door(base), door(result))
                self.assertEqual(result["audit"]["grade"]["status"], "checked")
                roof = result["audit"]["roof"]
                self.assertEqual(roof["samples"], roof["total"])
                self.assertLessEqual(roof["median_m"], roof["baseline_m"] + batch.MAX_INCREASE)
                actions.extend(result["audit"]["applied"])
                json.dumps(result, allow_nan=False)
        self.assertEqual(actions.count("roof"), 1)
        self.assertEqual(actions.count("finish"), 6)


if __name__ == "__main__":
    unittest.main()
