"""R11A audit checks, including unchanged replay of the saved local comparison."""

import unittest
from collections import Counter
from copy import deepcopy
from unittest.mock import patch

import validation as trial
from split_study import Draft, loadable
from validation_select import LOCKED, QUOTAS, TARGET, exclusions, load


def sample():
    plan = {
        "id": "test",
        "front": 0,
        "footprint": [[0, 0], [8, 0], [8, 12], [0, 12]],
        "access": {"mode": "yard"},
    }
    draft = Draft(
        {"plan": plan},
        {"roofs": [{"kind": "gable", "axis": "y"}]},
        {"levels": 2, "finish": "cream", "door_u": 5.0},
        [{"id": "building/wall/entry", "mesh": "fitted_door"}],
        {"doors": 1, "issues": [], "warnings": [], "triangles": 20},
    )
    ref = {
        "id": "test",
        "name": "100 Main Street",
        "street": "Main St",
        "verified": True,
        "type": "house",
        "street_edge": 1,
        "porch": False,
        "aerial": {
            "id": "test",
            "dates": {"N": "2026-03-17", "E": "2026-03-26"},
            "identified": True,
            "source": "test",
            "pin_check": "test",
            "confidence": "high",
            "features_confidence": "moderate",
        },
    }
    return draft, ref


class Audit(unittest.TestCase):
    def test_entrance_not_imputed_from_street(self):
        d, ref = sample()
        self.assertIsNone(trial.score(d, ref, {})["matches"]["entrance_edge"])
        ref.update(entrance_edge=0, stories=3, roof="side_gable", finish="brick")
        matches = trial.score(d, ref, {})["matches"]
        self.assertTrue(matches["entrance_edge"])
        self.assertFalse(matches["street_edge"])
        self.assertFalse(matches["stories"])
        self.assertTrue(matches["roof"])
        self.assertFalse(matches["finish"])
        ref.update(roof="front_gable")
        self.assertFalse(trial.score(d, ref, {})["matches"]["roof"])

    def test_approach_uses_fitted_bay(self):
        d, ref = sample()
        ref.update(street_edge=0, approach="right")
        self.assertFalse(trial.score(d, ref, {})["matches"]["approach"])
        self.assertTrue(trial.score(d, ref, {"span": [1, 6]})["matches"]["approach"])

    def test_same_door_scored_with_one_reference_span(self):
        d, ref = sample()
        ref.update(street_edge=0, approach="right")
        for front, expected in ((0, True), (1, False)):
            report = {"status": "held", "orientation": {"front": front, "span": [1, 6]}}
            with patch.object(trial, "fit", return_value=(d, d, report)):
                log = trial.compare(d, ref)[2]
            for stage in ("base", "before", "revised"):
                self.assertIs(log[stage]["matches"]["approach"], expected)
                self.assertEqual(log[stage]["door_fraction"], log["base"]["door_fraction"])

    def test_failure_preserves_draft_and_unknowns(self):
        d, ref = sample()
        ref.update(porch=True, porch_confidence="low", stories=2)
        with patch.object(trial, "fit", side_effect=ValueError("obstructed")):
            control, final, log = trial.compare(d, ref)
        self.assertIs(control, d)
        self.assertIs(final, d)
        self.assertEqual(log["porch_result"], "unknown")
        self.assertTrue(log["retained_base"])
        scores = trial.summary({"test": log})["revised"]
        self.assertEqual(scores["stories"]["matches"], 1)
        self.assertEqual(scores["porch"]["known"], 0)
        self.assertEqual(scores["finish"]["unknown"], 1)

    def test_verified_absence_is_a_real_negative(self):
        d, ref = sample()
        with patch.object(trial, "fit", return_value=(d, d, {"status": "held"})):
            log = trial.compare(d, ref)[2]
            self.assertEqual(log["porch_result"], "correct omission")
        proposed = deepcopy(d)
        proposed.rows.append({"id": "building/porch", "mesh": "r9_porch_roof"})
        cue = dict(ref, porch=True, porch_span="full")
        with patch.object(trial, "fit", return_value=(d, proposed, {"status": "added"})) as fit:
            log = trial.compare(d, cue, answer=ref)[2]
            self.assertIs(fit.call_args.args[1]["porch"], True)
            self.assertEqual(log["scoring"], "separate reference")
            self.assertEqual(log["porch_result"], "false addition")
            self.assertFalse(log["revised"]["matches"]["porch"])

    def test_road_does_not_bypass_identity_or_use(self):
        d, ref = sample()
        d.site["plan"]["access"] = {"mode": "road", "road": "Main St"}
        ref["street_edge"] = 0
        for key, value in (
            ("type", "unknown"),
            ("type", "shop"),
            ("verified", False),
            ("aerial", {}),
            ("street_edge", 1),
        ):
            with (
                self.subTest(key=key, value=value),
                patch.object(trial, "fit") as fit,
                patch.object(trial, "check_approach"),
            ):
                control, final, log = trial.compare(d, {**ref, key: value})
                fit.assert_not_called()
                self.assertFalse(log["entered_fit"])
                self.assertIs(control, d)
                self.assertIs(final, d)
        with (
            patch.object(trial, "fit", return_value=(d, d, {"status": "held"})),
            patch.object(trial, "check_approach"),
        ):
            log = trial.compare(d, ref)[2]
            self.assertTrue(log["entered_fit"])
            self.assertFalse(log["projection_applicable"])

    def test_unsupported_cue_remains_a_miss(self):
        d, ref = sample()
        ref.update(porch=True, porch_span="wrap")
        with patch.object(trial, "fit", return_value=(d, d, {"status": "held"})):
            log = trial.compare(d, ref)[2]
        self.assertEqual(log["porch_result"], "miss")
        self.assertIn("unsupported porch span", log["unsupported"])


class LocalTrials(unittest.TestCase):
    @unittest.skipUnless((TARGET / "selection.json").exists(), "requires local selection")
    def test_unique_excluded_and_locked(self):
        sel = load(TARGET / "selection.json")
        screened = sel["screened"]
        selected = [x for x in screened if not x["issues"]]
        self.assertEqual([x["id"] for x in selected], LOCKED)
        self.assertEqual(len(set(sel["addresses"].values())), 8)
        self.assertEqual(Counter(x["group"] for x in selected), QUOTAS)
        prior = exclusions(load(TARGET.parent / "queue/private.json"))
        self.assertTrue(prior.isdisjoint(x["id"] for x in screened))
        self.assertTrue(prior.isdisjoint(x["projection"] for x in screened))
        for x in selected:
            self.assertEqual(x["projection"] is None, x["group"] == "no_projection")

    @unittest.skipUnless((TARGET / "revised/audit.json").exists(), "requires local replay")
    def test_replay_without_writing(self):
        before, revised = trial.run()
        for folder, data in (("before", before), ("revised", revised)):
            for key, value in data.items():
                if key != "seconds":
                    self.assertEqual(loadable(value), load(TARGET / folder / f"{key}.json"), key)
        self.assertEqual(list(revised["audit"]), LOCKED)
        for key, log in revised["audit"].items():
            if log["status"] != "added":
                self.assertEqual(before["results"][key], revised["results"][key])


if __name__ == "__main__":
    unittest.main()
