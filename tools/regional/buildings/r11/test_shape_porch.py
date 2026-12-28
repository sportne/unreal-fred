"""Screen porch draft geometry without Blender or Unreal."""

import json
import unittest
from copy import deepcopy
from unittest.mock import patch

from fit import ROLLOUT
from shape_porch import _posts, _steps, add_porch, local_site, sh


class ClearanceTests(unittest.TestCase):
    def test_capital_must_clear_whole_casing(self):
        self.assertEqual(_posts(0, 4, [(0.4, 3.6)]), [0.23, 3.77])
        with self.assertRaisesRegex(ValueError, "post clearance"):
            _posts(0, 4, [(0.34, 3.6)])

    def test_check_deck_corners_and_actual_tread_edges(self):
        empty = sh.Polygon()

        def propose(surface, obstacle=empty, road=-6):
            entry = {"door_u": 4, "door_y": 0, "deck": 10.32, "footing": 9.8}
            return _steps(
                entry, 0, 8, (4, road), lambda pts: [surface(*p) for p in pts], obstacle, 0.75, 1.85
            )

        flat = propose(lambda x, y: 10)
        self.assertAlmostEqual(flat["rise"], 0.16)
        self.assertEqual(flat["risers"], 2)
        self.assertEqual(propose(lambda x, y: 10, road=-4.5)["landing_y"], -1.6)
        # Side ground beyond the narrow stair should never veto this fit.
        self.assertEqual(propose(lambda x, y: 11 if x < 3 and y < -2 else 10), flat)
        for surface in (
            lambda x, y: 10.31 if x == 8 else 10,
            lambda x, y: 10.25 if x == 4.75 else 10,
            lambda x, y: 9,
        ):
            with self.assertRaisesRegex(ValueError, "graded porch"):
                propose(surface)
        for obstacle in (sh.box(0, -1, 0.5, 0), sh.box(4, -4, 4.1, -3)):
            with self.assertRaisesRegex(ValueError, "graded porch"):
                propose(lambda x, y: 10, obstacle)


STUDY = ROLLOUT / "R11/shape/level"


@unittest.skipUnless((STUDY / "placements.json").exists(), "requires the local R11 level trial")
class DraftTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data, cls.results, cls.rows, cls.audit = [
            json.loads((STUDY / f"{file}.json").read_bytes())
            for file in ("inputs", "results", "placements", "audit")
        ]

    def draft(self, key):
        return self.data[key], self.results[key], [p for p in self.rows if p["site"] == key]

    def test_keep_door_and_shell_on_all_five(self):
        for key in ("VGIN:2317125", "VGIN:2317112", "VGIN:2321736", "VGIN:2321696", "VGIN:2321678"):
            record, result, rows = self.draft(key)
            before = deepcopy((record, result, rows))
            depth = self.audit[key].get("depth", 1.85)
            cue = {"porch": True, "porch_depth": depth}
            proposal, entry, notes = add_porch(record, result, rows, cue)
            self.assertEqual(notes["status"], "added", notes)
            self.assertAlmostEqual(notes["depth"], depth)
            self.assertEqual((record, result, rows), before)
            self.assertEqual(len({p["id"] for p in proposal}), len(proposal))
            self.assertFalse(any(p["mesh"] == "r9_hood" for p in proposal))
            self.assertTrue(
                all(
                    p in proposal
                    for p in rows
                    if not (p["id"].endswith(("/landing", "/entry/hood")) or "/steps/" in p["id"])
                )
            )
            self.assertEqual(entry["threshold"], result["entry"]["threshold"])
            roof = next(p for p in proposal if p["mesh"] == "r9_porch_roof")
            posts = [p for p in proposal if p["mesh"] == "r9_post"]
            self.assertEqual(len(posts), notes["posts"])
            for post in posts:
                self.assertAlmostEqual(post["loc"][2], entry["deck"], places=5)
                self.assertAlmostEqual(
                    post["loc"][2] + 2.4 * post["scale"][2], roof["loc"][2] - 0.21, places=5
                )
            second, _, _ = add_porch(record, dict(result, entry=entry), proposal, cue)
            self.assertIs(second, proposal)
            json.dumps((proposal, entry, notes), allow_nan=False)

    def test_no_cue_missing_route_and_failed_inspection_preserve_rows(self):
        record, result, rows = self.draft("VGIN:2321736")
        yard = dict(record, plan=dict(record["plan"], access={"mode": "yard"}))
        with patch("shape_porch.grade", side_effect=ValueError("terrain gap")):
            for site, enabled, status in (
                (record, False, "no cue"),
                (yard, True, "held"),
                (record, True, "held"),
            ):
                proposal, entry, notes = add_porch(site, result, rows, {"porch": enabled})
                self.assertIs(proposal, rows)
                self.assertIs(entry, result["entry"])
                self.assertEqual(notes["status"], status)
                if enabled and site is record:
                    self.assertIn("grade unavailable", notes["reason"])

    def test_raised_deck_and_street_clearance(self):
        from assembly import assemble, frontage

        record, result, _ = self.draft("VGIN:2321736")
        plan = record["plan"]
        rows, entry = assemble(plan, result["mass"], *local_site(record), raised=True)
        proposal, porch, notes = add_porch(
            record, dict(result, entry=entry), rows, {"porch": True, "raised": True}
        )
        self.assertEqual(notes["status"], "added", notes)
        self.assertEqual(porch["risers"], 3)
        self.assertGreaterEqual(porch["toe_y"] - frontage(plan)[1][1], 2.5)
        self.assertEqual(len([p for p in proposal if "/porch/pier/" in p["id"]]), notes["posts"])
        self.assertEqual(len([p for p in proposal if "/steps/" in p["id"]]), 2)

    def test_cantilever_over_shop_only(self):
        cue = {"canopy": True}
        record, result, rows = self.draft("VGIN:2317273")
        proposal, entry, notes = add_porch(record, result, rows, cue)
        self.assertEqual(notes["status"], "added", notes)
        self.assertTrue(entry["canopy"])
        self.assertGreater(entry["canopy_depth"], entry["door_y"] - entry["landing_y"])
        self.assertEqual(sum("/canopy/" in p["id"] for p in proposal), 2)
        self.assertTrue(all(p in proposal for p in rows if p["mesh"] != "r9_hood"))
        record, result, rows = self.draft("VGIN:2317125")
        held, _, notes = add_porch(record, result, rows, cue)
        self.assertIs(held, rows)
        self.assertEqual(notes["reason"], "no street display")


if __name__ == "__main__":
    unittest.main()
