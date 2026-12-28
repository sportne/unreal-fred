"""Synthetic readings. No project data, viewer or saved drafts required."""

import unittest
from copy import deepcopy
from unittest.mock import patch

import observation
import validation
from porch_front import pinned_wall
from test_validation import sample


def fixture(key="test"):
    ticket = {
        "id": key,
        "viewer_url": "https://viewer.example/map?y=38.12&x=-77.34",
        "search_latlon": "38.12000000, -77.34000000",
        "edges": [{"edge": i, "faces": side} for i, side in enumerate(("SE", "NE", "NW", "SW"))],
    }
    raw = {
        "id": key,
        "search_latlon": "38.12,-77.34",
        "source": ticket["viewer_url"],
        "retrieved": "2026-12-20",
        "reuse": "Reference only",
        "identified": True,
        "confidence": "high",
        "pin_check": "Matches adjacent wings",
        "dates": {"S": "2026-03-21", "E": "2026-03-26"},
        "features_confidence": "moderate",
        "street_edge": 0,
        "porch": True,
        "porch_side": "SE",
        "porch_span": "full",
        "roof": "Side Gable",
        "stories": 2,
        "elapsed_seconds": 10,
        "views": 2,
    }
    identity = {
        "id": key,
        "name": "100 Main Street",
        "street": "Main St",
        "type": "house",
        "verified": True,
    }
    return ticket, raw, identity


class Parsing(unittest.TestCase):
    def test_missing_or_extra(self):
        t, _, _ = fixture()
        ref = observation.prepare({"test": t})["test"]
        self.assertEqual(ref["review"]["status"], "missing")
        self.assertIsNone(ref["porch"])
        self.assertFalse(ref["aerial"]["identified"])
        with self.assertRaisesRegex(ValueError, "Unexpected site"):
            observation.prepare({"test": t}, {"other": {}})

    def test_reject_wrong_id_pin_or_provenance(self):
        t, raw, identity = fixture()
        for change in (
            {"id": "other"},
            {"search_latlon": "-77.34,38.12"},
            {"source": "https://wrong.example/map"},
            {"source": "https://viewer.example/map?x=-77.35"},
            {"identified": "true"},
            {"pin_check": None},
            {"dates": {"S": "unknown", "E": "2026-02-29"}},
            {"confidence": "low"},
            {"views": 0},
            {"reuse": ""},
        ):
            with self.subTest(change=change):
                ref = observation.parse(t, dict(raw, **change), identity)
                self.assertEqual(ref["review"]["status"], "rejected")
                self.assertIsNone(ref["street_edge"])
                self.assertIsNone(ref["porch"])

    def test_visual_terms_cannot_verify_use_or_infer_door(self):
        t, raw, identity = fixture()
        for independent in (
            None,
            dict(identity, id="other"),
            dict(identity, verified="yes"),
        ):
            ref = observation.parse(t, {**raw, **identity}, independent)
            self.assertFalse(ref["verified"])
            self.assertEqual(ref["roof"], "side_gable")
            self.assertIsNone(ref["entrance_edge"])
            self.assertIsNone(ref["approach"])
        other = dict(identity, type="shop", porch=False)
        ref = observation.parse(t, {**raw, **identity}, other)
        self.assertEqual(ref["type"], "shop")
        self.assertTrue(ref["porch"])

    def test_ticket_schema_and_legacy_labels(self):
        t, raw, identity = fixture()
        t["directions"] = "Check the viewer. Return one JSON record with oblique_dates."
        prompt = observation.request(t)["directions"]
        self.assertIn("Check the viewer", prompt)
        self.assertIn("windows_by_floor", prompt)
        self.assertNotIn("oblique_dates", prompt)
        raw["oblique_dates"] = raw.pop("dates")
        raw["identification_confidence"] = raw.pop("confidence")
        ref = observation.parse(t, raw, identity)
        self.assertEqual(ref["aerial"]["dates"], raw["oblique_dates"])
        self.assertTrue(ref["aerial"]["identified"])

    def test_conflicts_block_fit_but_retain_reading(self):
        t, raw, identity = fixture()
        for conflict in ({"street": "Elsewhere St"}, {"porch_side": "NE"}):
            ref = observation.parse(t, dict(raw, **conflict), identity)
            self.assertEqual(ref["street_edge"], 0)
            self.assertTrue(ref["review"]["issues"])
            with self.assertRaisesRegex(ValueError, "unverified street"):
                validation.eligible(sample()[0].site["plan"], ref)
        ref = observation.parse(t, dict(raw, porch=False), identity)
        self.assertIsNone(ref["porch"])
        self.assertIsNone(ref["porch_span"])

    def test_unnamed_corner_view_faces_a_different_road(self):
        t, raw, address = fixture()
        t["edges"][0]["faces"], t["edges"][1]["faces"] = "SW", "SE"
        raw.update(street=None, street_edge=1, porch_side="SE")
        ref = observation.parse(t, raw, address)
        self.assertIsNone(ref["review"]["reported_street"])
        self.assertEqual(ref["street"], "Main St")
        plan = {
            "id": "test",
            "front": 0,
            "footprint": [[0, 0], [6, -6], [12, 0], [6, 6]],
            "access": {"mode": "road", "road": "Main St"},
        }
        with self.assertRaisesRegex(ValueError, "frontage conflicts"):
            validation.eligible(plan, ref)
        plan["access"] = {"mode": "yard"}
        roads = {
            "A": {"name": "Main St", "width": 4, "xy": [[-30, 18], [30, -42]]},
            "B": {"name": "Cross St", "width": 4, "xy": [[-30, -54], [30, 6]]},
        }
        with self.assertRaisesRegex(ValueError, "misses named road"):
            pinned_wall(plan, ref, ref, roads)
        cross = dict(address, name="2 Cross Street", street="Cross St")
        ref = observation.parse(t, raw, cross)
        self.assertEqual(pinned_wall(plan, ref, ref, roads)[0]["road_id"], "B")

    def test_only_accepted_fields_reach_fitter(self):
        t, raw, identity = fixture()
        raw.update(
            entrance_edge=8,
            approach="left",
            porch_span="partial right",
            railing=1,
            light_porch=False,
            stories=True,
            field_confidence={"porch": "low", "approach": "low", "street_edge": "high"},
            edges=[
                {
                    "edge": 0,
                    "confidence": "moderate",
                    "doors": 0,
                    "windows_by_floor": [2, -1, None],
                },
                {"edge": 1, "confidence": "low", "doors": 2},
                {"edge": 2, "confidence": "high", "doors": 1},
                {"edge": 2, "confidence": "high", "doors": 0},
            ],
        )
        ref = observation.parse(t, raw, identity)
        for name in (
            "entrance_edge",
            "approach",
            "porch",
            "porch_span",
            "railing",
            "stories",
        ):
            self.assertIsNone(ref[name], name)
        self.assertEqual(ref["edges"][0]["windows_by_floor"], [2, None, None])
        self.assertEqual([e["doors"] for e in ref["edges"]], [0, None, None, None])
        self.assertEqual(validation.observed(ref, "street_edge"), 0)
        raw.update(porch=False, porch_span="none", field_confidence={})
        self.assertIs(validation.observed(observation.parse(t, raw, identity), "porch"), False)


class Entrance(unittest.TestCase):
    def setUp(self):
        self.t, self.raw, self.identity = fixture()
        self.raw.update(entrance_edge=0, approach="center")
        self.old = sample()[0]
        self.old.site["plan"]["access"] = {"mode": "road", "road": "Main St"}
        self.old.rows[0].update(loc=[4, 0, 0], yaw=0, scale=[1, 1, 1])
        self.new = deepcopy(self.old)
        self.new.rows[0].update(loc=[5, 0, 0])

    def select(self, **changes):
        cue = observation.parse(self.t, dict(self.raw, **changes), self.identity)
        return observation.select_entrance(self.old, self.new, cue, {})

    def test_changed_door_requires_all_three(self):
        self.assertIs(self.select()[0], self.new)
        for change in (
            {"entrance_edge": None},
            {"entrance_edge": 1},
            {"approach": None},
            {"approach": "right"},
            {"street_edge": None},
            {"field_confidence": {"entrance_edge": "low"}},
            {"edges": [{"edge": 0, "doors": 0, "confidence": "high"}]},
        ):
            with self.subTest(change=change):
                selected, review = self.select(**change)
                self.assertIs(selected, self.old)
                self.assertFalse(review["safe_to_apply"])
        cue = observation.parse(self.t, dict(self.raw, street_edge=None), self.identity)
        self.assertIsNone(cue["approach"])
        self.assertEqual(cue["entrance_edge"], 0)

    def test_unchanged_placement_keeps_unrelated_work_unless_conflicting(self):
        self.new.rows[0].update(loc=[4, 0, 0])
        self.new.entry["finish"] = "brick"
        self.assertIs(self.select(entrance_edge=None, approach=None)[0], self.new)
        self.assertIs(self.select(street="Other St")[0], self.old)
        self.assertIs(self.select(entrance_edge=1)[0], self.old)
        self.new.rows[0]["loc"][2] += 0.1
        self.assertIs(self.select(entrance_edge=None, approach=None)[0], self.old)


class Agreement(unittest.TestCase):
    def test_unseen_negative_and_unknowns(self):
        cues, answers = {}, {}
        revised = {"audit": {}, "inputs": {}, "results": {}, "placements": []}
        for key in ("skipped", "road bypass", "held", "added"):
            t, raw, identity = fixture(key)
            d, _ = sample()
            plan = d.site["plan"]
            plan["id"] = key
            d.rows[0]["site"] = key
            if key == "road bypass":
                plan["access"] = {"mode": "road", "road": "Main St"}
            cues[key] = observation.parse(t, raw if key != "skipped" else None, identity)
            answer = dict(raw, porch=None if key == "held" else False, porch_span=None)
            answers[key] = observation.parse(t, answer, identity)
            control = deepcopy(d)
            if key == "added":
                control.rows[0]["loc"] = [1, 0, 0]
            proposal = deepcopy(control)
            if key == "added":
                proposal.rows.append({"site": key, "id": "cover", "mesh": "r9_porch_roof"})
            status = {"status": "added" if key == "added" else "held"}
            with (
                patch.object(validation, "check_approach"),
                patch.object(validation, "fit", return_value=(control, proposal, status)) as fit,
            ):
                _, final, log = validation.compare(d, cues[key], answers[key])
                if key == "skipped":
                    fit.assert_not_called()
                else:
                    self.assertIs(fit.call_args.args[1]["porch"], True)
            revised["inputs"][key] = final.site
            revised["results"][key] = {
                "mass": final.mass,
                "entry": final.entry,
                "checks": final.checks,
            }
            revised["placements"].extend(final.rows)
            revised["audit"][key] = log
        revised["summary"] = validation.summary(revised["audit"])
        report = observation.compare(cues, answers, revised)
        counts = report["porch_by_stage"]
        self.assertEqual(counts["added"], {"false addition": 1})
        self.assertEqual(counts["skipped"], {"correct omission": 1})
        self.assertEqual(counts["road bypass"], {"correct omission": 1})
        self.assertEqual(counts["held"], {"unknown": 1})
        self.assertEqual(report["check_entrance"], ["added"])
        self.assertEqual(report["paired_pins"], 3)
        self.assertEqual(report["elapsed_seconds"], {"reported": 3, "sum": 30})
        self.assertIsNone(report["tokens"]["sum"])
        self.assertEqual(
            report["one_vs_A"]["porch"],
            {"paired": 2, "matches": 0, "A_known": 3, "one_known": 3},
        )
        self.assertEqual(report["final_vs_cues"]["porch"]["matches"], 1)
        self.assertEqual(report["final_vs_A"]["porch"]["matches"], 2)


if __name__ == "__main__":
    unittest.main()
