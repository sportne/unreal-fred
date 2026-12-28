"""Combination regressions independent of address and optional whole-block replay checks."""

from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from automatic import generator
from combinations import engine, run
from combinations.test_galleries import sample


class Combinations(unittest.TestCase):
    def test_combined_gallery_survives_serialization_and_repeat(self):
        site, house = sample()
        source = house["record"]
        before = deepcopy(source)
        cues = dict(upper_gallery="open", upper_entry="left", chimney="offset")
        config = engine.adjust(site, source, cues)
        self.assertEqual(before, source)
        self.assertEqual(engine.adjust(site, config, cues), config)
        complete = engine.assemble(site, config)
        street = engine.for_street(site, json.loads(json.dumps(config)))
        self.assertEqual(set(config["decisions"]["combinations"]), {"upper_gallery", "chimney"})
        self.assertEqual(len(complete["design"]["doors"]), 2)
        self.assertEqual(street["design"]["doors"], house["design"]["doors"])
        self.assertEqual(street["economy"], complete["economy"])
        self.assertEqual(street["definitions"], complete["definitions"])

    def test_empty_and_declined_requests_leave_the_mesh_untouched(self):
        site, house = sample()
        source = house["record"]
        normal = generator.assemble(site, source)
        for hints in ({}, {"front_wing": "unknown"}, {"upper_gallery": "open", "upper_entry": "middle"}):
            desc = engine.adjust(site, source, hints)
            self.assertEqual(engine.assemble(site, desc)["economy"], normal["economy"])
            self.assertEqual(engine.for_street(site, desc)["design"]["doors"], normal["design"]["doors"])


@unittest.skipUnless((run.GEO / "manifest.json").is_file(), "Optional Lafayette export absent")
class Rehearsal(unittest.TestCase):
    def test_paired_export(self):
        first, second = run.old.GEO, run.GEO
        read = run.batch.load
        baseline, trial = [read(p / "manifest.json") for p in (first, second)]
        self.assertEqual(baseline.keys(), trial.keys())
        self.assertEqual(len(baseline), 27)
        self.assertEqual(read(first / "entries.json"), read(second / "entries.json"))
        changed = set(read(run.WORK / "run.json")["changed"])
        self.assertEqual(changed, {k for k in baseline if trial[k]["sha"] != baseline[k]["sha"]})
        self.assertEqual({slot for row in baseline.values() for slot in row["slots"]},
                         {slot for row in trial.values() for slot in row["slots"]})
        for key in baseline:
            self.assertEqual(baseline[key]["pivot"], trial[key]["pivot"])
            self.assertLessEqual(set(baseline[key]["owners"]), set(trial[key]["owners"]))
        for name in run.VIEWS:
            self.assertEqual((run.old.WORK / (name + ".json")).read_bytes(),
                             (run.WORK / (name + ".json")).read_bytes())
