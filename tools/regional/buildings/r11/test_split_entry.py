"""Entry-only counterexamples and a read-only replay on local assisted inputs."""

import unittest
from copy import deepcopy
from unittest.mock import patch

import shape_study as study
import split_entry as entry
from split_entry import np, sh, shape

PRIOR = study.OUT.parent / "fresh/assisted"


class EntryTests(unittest.TestCase):
    def setUp(self):
        plan = {
            "id": "house",
            "ground": 10,
            "footprint": [[0, 0], [4, -4], [8, 0], [4, 4]],
            "suppress": [0, 1],
            "front": 2,
            "access": {"mode": "yard"},
        }
        porch = [[0, 0], [4, -4], [2.6, -5.4], [-1.4, -1.4]]
        self.plans = [plan, {"id": "projection", "footprint": porch}]
        roads = {
            "street": {"name": "Example St", "width": 4, "xy": [[-16, 4], [4, -16]]}
        }
        self.ref = {
            "id": "house",
            "verified": True,
            "type": "house",
            "name": "1 Example Street",
            "aerial": {
                "identified": True,
                "confidence": "high",
                "pin_check": "confirmed",
                "source": "fixture",
                "dates": {"N": "2026-03-01", "S": "2026-03-01"},
            },
        }
        self.cue = {
            "street": "Example St",
            "porch": True,
            "porch_side": "SW",
            "porch_span": "full",
        }
        self.other = sh.box(7, 3, 8, 4)
        self.nearby = self.other.union(sh.Polygon(porch))
        self.rec = {"plan": plan, "neighbors": sh.geometry.mapping(self.nearby)}
        self.hits = np.array(
            [[i - d, -i - d, 13] for i in (0.5, 1.5, 2.5, 3.5) for d in (0.4, 0.7, 1)]
        )
        self.enterContext(patch.object(entry, "load", return_value={"house": self.ref}))
        self.enterContext(
            patch.object(entry, "context", return_value=(roads, self.plans))
        )
        self.enterContext(patch.object(entry, "returns", return_value=self.hits))

    def test_height_gate_is_separate(self):
        old = deepcopy((self.rec, self.cue))
        new, note, cue = entry.orient(self.rec, self.cue)
        self.assertTrue(note["porch_allowed"])
        self.assertEqual(cue["porch_depth"], 1.88)
        self.assertEqual(new["plan"]["suppress"], [1])
        self.assertTrue(shape(new["neighbors"]).equals(self.other))
        self.hits[::3, 2] = 17
        same, held, _ = entry.orient(self.rec, self.cue)
        self.assertEqual(new, same)
        self.assertFalse(held["porch_allowed"])
        self.assertIn("height", held["porch_reason"])
        self.assertEqual(old, (self.rec, self.cue))

    def test_approximate_porch_height(self):
        self.hits[:, 2] = 12.55
        self.assertTrue(entry.orient(self.rec, self.cue)[1]["porch_allowed"])
        self.hits[:, 2] = 11.8
        with self.assertRaisesRegex(ValueError, "broad low projection"):
            entry.orient(self.rec, self.cue)

    def test_unobstructed_entry_needs_no_porch(self):
        self.rec["neighbors"] = sh.geometry.mapping(self.other)
        rec, note, _ = entry.orient(
            self.rec, dict(self.cue, porch=False, porch_span=None)
        )
        self.assertEqual(rec["plan"]["front"], 0)
        self.assertNotIn("attached", note)
        self.assertEqual(rec["neighbors"], self.rec["neighbors"])

    def test_unverified_side_or_pin(self):
        for changed in (
            {"porch_side": "NW"},
            {"porch_span": None},
            {"street": "Another St"},
        ):
            with self.assertRaises(ValueError):
                entry.orient(self.rec, dict(self.cue, **changed))
        self.ref["aerial"]["identified"] = False
        with self.assertRaisesRegex(ValueError, "corroboration"):
            entry.orient(self.rec, self.cue)

    def test_obstacle_behind_porch(self):
        obstacle = sh.box(-1.5, -5.5, -0.5, -4.5)
        self.rec["neighbors"] = sh.geometry.mapping(self.nearby.union(obstacle))
        with self.assertRaisesRegex(ValueError, "still obstructed"):
            entry.orient(self.rec, self.cue)

    def test_ambiguous_projection(self):
        self.plans.append(dict(self.plans[1], id="duplicate"))
        with self.assertRaisesRegex(ValueError, "ambiguous"):
            entry.orient(self.rec, self.cue)

    def test_sparse_or_local_low_returns(self):
        for count in (5, 9):
            self.hits[count:, 2] = 17
            with self.assertRaisesRegex(ValueError, "broad low projection"):
                entry.orient(self.rec, self.cue)
            self.hits[:, 2] = 13


@unittest.skipUnless((PRIOR / "inputs.json").exists(), "requires local assisted drafts")
class LocalReplay(unittest.TestCase):
    def test_conditional_entrances(self):
        inputs = study.load(PRIOR / "inputs.json")
        cues = study.load(study.HERE / "fresh_cues.json")
        fronts = study.load(study.HERE / "split_fronts.json")
        changed = set()
        for k, rec in inputs.items():
            cue = dict(cues[k], **fronts.get(k, {}))
            result, note, _ = entry.orient(rec, cue)
            if not note:
                self.assertIs(result, rec)
                continue
            changed.add(k)
            self.assertTrue(note["conditional_clearance"])
            self.assertEqual(note["porch_allowed"], k == "VGIN:2320944")
            if not note["porch_allowed"]:
                self.assertTrue(note["porch_reason"])
            self.assertEqual(note["host"], k)
            self.assertNotEqual(note["attached"], k)
            plan = result["plan"]
            self.assertEqual(plan["access"]["road"], cue["street"])
            self.assertEqual(plan["footprint"], rec["plan"]["footprint"])
            g, obstacles = study.local_site(result)
            mass = study.infer_shared(plan, rec["xyz"], obstacles)
            rows, _ = study.assemble(plan, mass, g, obstacles, xyz=rec["xyz"])
            checks = study.inspect_fit(rows, shape(result["neighbors"]), study.grade)
            self.assertEqual(checks["doors"], 1)
            self.assertEqual(checks["issues"] + checks["warnings"], [])
        self.assertEqual(changed, {k for k, cue in cues.items() if cue.get("street")})
        self.assertEqual(len(changed), 5)
