"""Offline checks for street-facing kit adaptations."""

import json
import unittest
from collections import defaultdict
from copy import deepcopy
from unittest.mock import patch

from facade_parts import _clearance, _local, adapt, sh
from facade_study import EVIDENCE, compare, evaluate
from fit import ROLLOUT

STUDY = ROLLOUT / "R11/next"


class ClearanceTests(unittest.TestCase):
    def test_blocked_edge_and_post_cap(self):
        plan = {"footprint": [[0, 0], [8, 0], [8, 6], [0, 6]]}
        wall = {"id": "A/base/0", "mesh": "molding", "loc": [0, 0, 0], "yaw": 0, "scale": [8, 6, 1]}
        post = dict(wall, id="A/porch/post/0", mesh="r9_post", loc=[2, -1, 1])
        clear = _clearance(plan, [wall, post], sh.Polygon())
        self.assertFalse(clear(wall, 2.115, 4))
        self.assertTrue(clear(wall, 2.13, 4))
        self.assertFalse(clear(wall, 7, 8.1))
        plan["suppress"] = [0]
        self.assertFalse(_clearance(plan, [wall], sh.Polygon())(wall, 3, 5))

    def test_hold_never_becomes_a_draft(self):
        rows, info = adapt({}, {"issues": ["neighbor overlap"]}, [], {"type": "row"})
        self.assertEqual(rows, [])
        self.assertTrue(info["fallback"])


@unittest.skipUnless((STUDY / "placements.json").exists(), "requires local second R11 study")
class AdaptTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.evidence = json.loads(EVIDENCE.read_bytes())
        cls.data, cls.results, cls.placements = [
            json.loads((STUDY / (name + ".json")).read_bytes())
            for name in ("inputs", "results", "placements")
        ]

    def draft(self, key):
        return self.data[key], self.results[key], [p for p in self.placements if p["site"] == key]

    def check_access(self, old, new):
        def fixed(rows):
            return {
                p["id"]: (p["mesh"], tuple(p["loc"]), p["yaw"], tuple(p["scale"]), p["solid"])
                for p in rows
                if p["mesh"] == "fitted_door"
                or any(s in p["id"] for s in ("/landing", "/steps/", "/base/", "/porch/", "/roof/"))
            }

        self.assertEqual(fixed(old), fixed(new))

    def test_group_only_on_specified_levels_and_real_openings(self):
        record, result, rows = self.draft("VGIN:2317425")
        original = deepcopy(rows)
        for levels in ([0, 1], [1]):
            choice = {"type": "house", "group": 3, "group_levels": levels}
            new, info = adapt(record, result, rows, choice)
            self.assertFalse(info["fallback"])
            self.assertEqual(info["checks"]["windows"], 17 + 2 * len(levels))
            self.assertEqual(info["checks"]["issues"] + info["checks"]["warnings"], [])
            self.check_access(rows, new)
            self.assertEqual(rows, original)
            middle = next(p for p in new if "group1_l1" in p["id"])
            for i in levels:
                group = [
                    p for p in new if "/opening/group" in p["id"] and p["id"].endswith(f"_l{i}")
                ]
                self.assertEqual(len(group), 3)
                for x, p in zip((-1.05, 0, 1.05), group):
                    self.assertAlmostEqual(_local(middle, p)[0], x, places=5)
            self.assertEqual((new, info), adapt(record, result, rows, choice))

    def test_suppression_and_grade_fall_back(self):
        record, result, rows = self.draft("VGIN:2317425")
        choice = {"type": "house", "group": 3}
        muted = dict(record, plan=dict(record["plan"], suppress=[1]))
        for source in (record, muted):
            with patch("facade_parts.grade", side_effect=ValueError("terrain gap")):
                new, info = adapt(source, result, rows, choice)
            self.assertEqual(rows, new)
            self.assertEqual(
                info["fallback"], ["grade unavailable" if source is record else "no clear group"]
            )

    def test_shop_and_row_keep_door_and_brick_course_scale(self):
        record, result, rows = self.draft("VGIN:2317293")
        for kind, displays in (("row", 0), ("shop", 2)):
            new, info = adapt(record, result, rows, {"type": kind, "finish": "brick"})
            self.assertEqual((info["cornices"], info["displays"]), (1, displays))
            self.check_access(rows, new)
            for p in new:
                if p["mesh"] == "wall_unit":
                    self.assertEqual(p["overrides"], {"cream": "d_brick"})
                    self.assertAlmostEqual(p["wall_uv"][0], p["scale"][0] / 2.16)
            self.assertEqual(info["checks"]["issues"] + info["checks"]["warnings"], [])

    def test_shop_entry_moves_to_parallel_recess_preserving_front_and_roofs(self):
        key = "VGIN:2317560"
        record, result, rows = self.draft(key)
        revised, trial, new, audit = compare(record, result, rows, self.evidence[key])
        self.assertTrue(audit["changed"])
        self.assertEqual(record["plan"]["front"], 3)
        self.assertEqual(revised["plan"]["front"], 3)
        self.assertEqual(trial["entry"]["entry_edge"], 1)
        self.assertIn(1, record["plan"]["suppress"])
        self.assertNotIn(1, revised["plan"]["suppress"])
        self.assertEqual(
            revised["plan"]["access"]["destination"], record["plan"]["access"]["destination"]
        )
        self.assertEqual(trial["mass"], result["mass"])
        roofs = [p for p in rows if "/roof/" in p["id"]]
        self.assertTrue(roofs)
        self.check_access(roofs, [p for p in new if "/roof/" in p["id"]])
        info = audit["applied"]
        self.assertEqual((info["displays"], info["upper_count"]), (2, 2))
        self.assertEqual(trial["checks"]["issues"] + trial["checks"]["warnings"], [])
        (previous,) = [p for p in rows if p["mesh"] == "fitted_door"]
        (door,) = [p for p in new if p["mesh"] == "fitted_door"]
        self.assertEqual(door["yaw"], previous["yaw"])
        self.assertAlmostEqual(_local(previous, door)[1], 0.767, places=5)
        for mesh in ("r9_display", "r9_sash"):
            pair = [p for p in new if p["mesh"] == mesh and p["yaw"] == door["yaw"]]
            left, right = sorted(_local(door, p)[0] for p in pair)
            self.assertLess(left, 0)
            self.assertGreater(right, 0)
            self.assertTrue(all(_local(door, p)[1] < -0.75 for p in pair))

    def test_failed_retarget_restores_original_draft(self):
        key = "VGIN:2317560"
        original = self.draft(key)
        before = deepcopy(original)
        # Edge 2 runs across the recess. A valid retarget can also fail at final inspection.
        evidence = self.evidence[key]
        invalid = compare(*original, dict(evidence, entry_edge=2))
        with patch("facade_study.grade", side_effect=ValueError("terrain gap")):
            late_failure = compare(*original, evidence)
        for returned in (invalid, late_failure):
            self.assertFalse(returned[3]["changed"])
            self.assertTrue(returned[3]["fallback"])
            self.assertEqual(returned[:3], before)
        self.assertEqual(original, before)

    def test_finish_only_does_not_apply_estimated_row_or_shop(self):
        key = "VGIN:2317293"
        record, result, rows = self.draft(key)
        evidence = {
            k: v for k, v in self.evidence[key].items() if k not in ("type", "type_confidence")
        }
        _, trial, new, audit = compare(record, result, rows, evidence)
        self.assertEqual(audit["geometry"]["type"], "row")
        self.assertEqual(trial["entry"]["finish"], "brick")
        self.assertTrue(audit["changed"])
        self.assertFalse(any(p["mesh"] in ("r9_display", "r9_cornice") for p in new))
        for old, p in zip(rows, new, strict=True):
            if p["mesh"] in ("wall_unit", "gable"):
                self.assertEqual(p["overrides"], {"cream": "d_brick"})
                p = dict(p, overrides=old["overrides"], wall_uv=old["wall_uv"])
            self.assertEqual(old, p)

    def test_cohort_preserves_holds_and_unchanged_drafts(self):
        output = evaluate(self.data, self.results, self.placements, self.evidence)
        changed = {"VGIN:2317425", "VGIN:2317357", "VGIN:2317293", "VGIN:2317560"}
        summary = output["summary"]
        self.assertEqual(set(summary["changed"]), changed)
        self.assertFalse(summary["fallback"])
        held = {key for key, result in self.results.items() if result["issues"]}
        self.assertEqual(summary["holds"], 19)
        self.assertEqual(len(held), 19)
        unchanged = self.data.keys() - changed - held
        self.assertEqual(len(unchanged), 31)
        final = defaultdict(list)
        for p in output["placements"]:
            final[p["site"]].append(p)
        self.assertEqual(final.keys(), changed | unchanged)
        for key in held | unchanged:
            self.assertFalse(output["audit"][key]["changed"])
            self.assertEqual(final[key], self.draft(key)[2])
            self.assertEqual(output["results"][key]["issues"], self.results[key]["issues"])


if __name__ == "__main__":
    unittest.main()
