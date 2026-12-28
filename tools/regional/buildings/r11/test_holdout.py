"""Check geographic screening and preservation without private site data."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import holdout
import holdout_facades


class HoldoutTests(unittest.TestCase):
    def test_rank_uses_one_hint_and_distance_then_id(self):
        site = {"center": (3, 4), "address_hints": ["1 William Street"], "zone": "playable"}
        queue = {
            "b": site,
            "a": site,
            "earlier": site,
            "edge": dict(site, center=(500, 0)),
            "far": dict(site, center=(501, 0)),
            "scenery": dict(site, zone="scenery200"),
            "multiple": dict(site, address_hints=["1 William Street", "2 William Street"]),
            "another": dict(site, address_hints=["1 Charles Street"]),
        }
        plan = {"context": {"tile": "T_C1"}, "front": 0, "footprint": []}
        plans = {
            "a": plan,
            "b": dict(plan, front=None),
            "edge": dict(plan, context={"tile": "T_C321"}),
        }
        ranked = holdout.ranked(queue, plans, {"earlier"}, *holdout.GROUPS["central"])
        self.assertEqual([k for _, k, _ in ranked], ["a", "b", "edge"])
        self.assertEqual([bool(reason) for _, _, reason in ranked], [False, True, True])

    def test_stop_at_four_valid_drafts_per_group(self):
        def fit(data, **kwargs):
            k = next(iter(data))
            return {k: {"issues": ["held"] if k == 1 else []}}, [k]

        groups = {
            "first": [(i, i, "missing" if i == 0 else None) for i in range(7)],
            "second": [(i, i, None) for i in range(7, 12)],
        }
        with patch.object(holdout, "run", fit):
            inputs, results, rows, log = holdout.screen(groups, dict.fromkeys(range(12)))
            with self.assertRaisesRegex(ValueError, "Too few"):
                holdout.screen({"empty": []}, {})
        self.assertEqual(rows, [2, 3, 4, 5, 7, 8, 9, 10])
        self.assertEqual(list(inputs), list(results))
        self.assertEqual(list(inputs), rows)
        self.assertEqual([s["skip"] for s in log if "skip" in s], [["missing"], ["held"]])

    def test_existing_scene_blocks_regeneration(self):
        with TemporaryDirectory() as tmp, patch.object(holdout, "STUDY", Path(tmp)):
            (Path(tmp) / "Automatic.blend").touch()
            with self.assertRaisesRegex(ValueError, "Preserve"):
                holdout.main()
        with TemporaryDirectory() as tmp, patch.object(holdout_facades, "TARGET", Path(tmp)):
            (Path(tmp) / "Automatic.blend").touch()
            with self.assertRaisesRegex(ValueError, "Preserve"):
                holdout_facades.run_study()

    @unittest.skipUnless((holdout.STUDY / "placements.json").is_file(), "requires eight study drafts")
    def test_reference_replay(self):
        replay, _ = holdout_facades.compare_sources()
        records = replay["comparison"]["records"]
        self.assertEqual(set(records["changed"]), {"VGIN:2317273", "VGIN:2321678"})
        extra = set(replay["summary"]["changed"]) - set(records["changed"])
        self.assertEqual(extra, {"VGIN:2317125", "VGIN:2321736", "VGIN:2321696"})
        changes = replay["comparison"]["added_fields"].values()
        self.assertEqual([list(d) for d in changes if d], [["finish"]] * 6)
        self.assertFalse(replay["summary"]["fallback"])
