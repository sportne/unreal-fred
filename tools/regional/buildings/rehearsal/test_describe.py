"""Check one-pass control handoff on synthetic sites, without any real observations."""

from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from automatic.test_generator import street
from rehearsal import describe as d


def row(ref="B01", address="1 Main Street"):
    return dict(ref=ref, id="synthetic-" + ref, address=address, aliases=[], house_proxy=bool(address),
                prior=[], auxiliary_ids=[], view={"looking": "N"})


def reading(**extra):
    return dict(date="2026-03-26", look="N", note="Synthetic", cues={"walls": "white"},
                features={"dormers": "pair"}, confidence="medium") | extra


class Driver(unittest.TestCase):
    def test_m8_version_is_frozen(self):
        self.assertEqual(set(d.verify()), set(d.FILES))
        with patch.object(d, "digest", return_value="changed"), self.assertRaisesRegex(ValueError, "Frozen"):
            d.verify()

    def test_low_identity_confidence_discards_all_controls_but_keeps_notes(self):
        for confidence in ("low", "unknown"):
            readings = {"B01": reading(confidence=confidence, date=None)}
            original = deepcopy(readings)
            clean = d.guidance([row()], readings)["B01"]
            self.assertEqual(clean["cues"], {})
            self.assertEqual(clean["features"], {})
            self.assertEqual(readings, original)

    def test_requires_one_typed_observation_per_locked_id(self):
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            json.loads('{"B01":{}, "B01":{}}', object_pairs_hook=d.unique)
        for notes in ({}, {"X": reading()}, {"B01": reading(id="other")},
                      {"B01": reading(features={"attic_pair": 1})},
                      {"B01": reading(features={"manual_dimensions": 8})},
                      {"B01": reading(cues={"floors": False})},
                      {"B01": reading(date=None)}):
            with self.assertRaises(ValueError):
                d.guidance([row()], notes)

    def test_anonymous_hold_keeps_identity_and_unedited_survey_error(self):
        root = row(address=None)
        with patch.object(d.survey, "survey", return_value={root["id"]: dict(root, address="", hold="no road")}) as f:
            site = d.surveys([root])[root["id"]]
            self.assertEqual(f.call_args.args[0][0]["address"], "")
        self.assertEqual(site["survey_error"], "no road")
        self.assertIsNone(site["address"])
        self.assertEqual(site["hold"], d.ANONYMOUS)

    def test_calls_frozen_describe_once_per_owner_and_reopens_each_record(self):
        homes = [row(), row("B02", None), row("B03"), row("B04")]
        homes[0].update(aliases=["3 Main Street"], prior=["R9"])
        sites = {r["id"]: street() | r for r in homes}
        sites[homes[1]["id"]]["hold"] = d.ANONYMOUS
        notes = {r["ref"]: reading() for r in homes}
        notes["B02"] = reading(confidence="unknown", date=None)
        original = deepcopy((homes, sites, notes))
        fn = d.revisit.describe

        def invoke(site, cues, features):
            if site["ref"] == "B03":
                raise ValueError("test geometry exception")
            return fn(site, cues, features)

        with patch.object(d.revisit, "describe", side_effect=invoke) as f:
            records, reports, _ = d.describe(homes, sites, notes)
            self.assertEqual(f.call_count, len(homes))
        self.assertEqual(original, (homes, sites, notes))
        self.assertEqual(reports.keys(), records.keys())
        self.assertEqual(d.counts(reports)["all"], {"attempted": 4, "draft": 2, "survey": 1, "description": 1})
        self.assertEqual(d.counts(reports)["ordinary_no_prior_fit"]["attempted"], 2)
        self.assertEqual(records[homes[1]["id"]], {"hold": d.ANONYMOUS})
        self.assertIn("test geometry", records[homes[2]["id"]]["hold"])
        for i in (0, 3):
            key = homes[i]["id"]
            model = d.generator.assemble(sites[key], json.loads(json.dumps(records[key])))
            self.assertEqual(d.revisit.signature(model)[0], reports[key]["model_sha256"])
            self.assertEqual(model["record"]["evidence"]["observed"], notes[homes[i]["ref"]]["cues"])

    def test_replay_must_preserve_geometry(self):
        r = row()
        site = street() | r
        model = d.revisit.describe(site, {}, {})
        with patch.object(d.revisit, "signature", side_effect=[("a", [], None), ("b", [], None)]):
            with self.assertRaisesRegex(ValueError, "Changed model"):
                d.portable(r, site, model)
