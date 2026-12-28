"""Exercise the opt-in porch layout with and without the local R11 drafts."""

import itertools
import json
import unittest
from unittest.mock import patch

from fit import ROLLOUT
from shape_porch import _cover, _flexible_posts, add_porch, local_site, np


class LayoutTests(unittest.TestCase):
    def test_reject_low_eave_across_whole_front(self):
        # A flat obstruction leaves insufficient depth even for the lowest
        # roof. Check actual triangles instead of just the roof's low point.
        roof = np.array([[[0, 0, 2.70], [4, 0, 2.70], [2, -1, 2.70]]])
        with self.assertRaisesRegex(ValueError, "meets main roof"):
            _cover([roof], 0, 4, -1.5, 0, 2.50, 0, 2.44, True)

    def test_offset_stair_and_raised_piers(self):
        spans = [(1.05, 2.55), (3.65, 4.90), (6.45, 7.50)]
        layout = _flexible_posts(0, 8, spans, 0.20, (0, 8))
        self.assertEqual(layout, _flexible_posts(0, 8, spans, 0.20, (0, 8)))
        left, right, posts = layout
        self.assertEqual((left, right), (0, 8))
        self.assertLess(posts[0], 1.05)
        self.assertGreater(posts[-1], 2.55)
        for x in posts:
            self.assertTrue(all(x < a - 0.20 or x > b + 0.20 for a, b in spans))
        for a, b in itertools.pairwise(posts):
            self.assertTrue(1.65 <= b - a <= 4.0)

    def test_growth_only_when_needed_and_inside_wall(self):
        spans = [(1.5, 3), (0.27, 1.10), (3.4, 4.73)]
        left, right, posts = _flexible_posts(0, 5, spans, 0.15, (-1, 6))
        self.assertTrue(-0.10 <= left < 0 and 5 < right <= 5.10)
        self.assertAlmostEqual(posts[0] - left, 0.15)
        self.assertAlmostEqual(right - posts[-1], 0.15)
        for wall in ((0, 6), (-1, 5)):
            with self.assertRaisesRegex(ValueError, "post clearance"):
                _flexible_posts(0, 5, spans, 0.15, wall)

    def test_reject_unbounded_overhangs_and_oversize_bays(self):
        for spans in (
            [(1, 2.5), (-1, 0.90)],
            [(1, 2.5), (7.10, 9)],
            [(1, 2.5), (2, 6.5)],
        ):
            with self.assertRaisesRegex(ValueError, "post clearance"):
                _flexible_posts(0, 8, spans, 0.15, (-1, 9))


TRIAL = ROLLOUT / "R11/porchtest/before"
RETRY = ROLLOUT / "R11/porchretry/before"


@unittest.skipUnless((RETRY / "placements.json").exists(), "requires R11 porch retry")
class LowEaveTests(unittest.TestCase):
    def test_lower_only_porch_and_keep_post_heads_on_beam(self):
        inputs, results, placements = [
            json.loads((RETRY / f"{name}.json").read_bytes())
            for name in ("inputs", "results", "placements")
        ]
        for key, span, hint, depth, scale in (
            ("VGIN:2312678", [0.14, 7.15], 1.48, 1.48, 0.55),
            ("VGIN:2317539", [0.27, 8.69], 1.73, 1.15, 0.80),
        ):
            with self.subTest(key=key):
                rows = [p for p in placements if p["site"] == key]
                args = inputs[key], results[key], rows
                cue = {"porch": True, "silhouette": span, "porch_depth": hint}
                original, _, note = add_porch(*args, cue)
                self.assertIs(original, rows)
                self.assertEqual(note["reason"], "porch meets main roof")
                proposal, entry, note = add_porch(*args, dict(cue, flexible_posts=True))
                self.assertEqual(note["status"], "added", note)
                self.assertAlmostEqual(note["depth"], depth)
                roof = next(p for p in proposal if p["mesh"] == "r9_porch_roof")
                self.assertEqual(roof["scale"][2], scale)
                beam = roof["loc"][2] - 0.21 * scale
                self.assertAlmostEqual(beam - entry["deck"], 2.48, places=5)
                for p in proposal:
                    if p["mesh"] == "r9_post":
                        self.assertAlmostEqual(
                            p["loc"][2] + 2.4 * p["scale"][2], beam, places=5
                        )
                for p in rows:
                    if "/roof/" in p["id"] or "/opening/" in p["id"]:
                        self.assertIn(p, proposal)


@unittest.skipUnless((TRIAL / "placements.json").exists(), "requires R11 porch holdout")
class TrialTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs, cls.results, cls.rows = [
            json.loads((TRIAL / f"{name}.json").read_bytes())
            for name in ("inputs", "results", "placements")
        ]

    def test_clear_both_held_spans_without_changing_the_shell(self):
        for key, left, right, depth, count in (
            ("VGIN:2317518", 0.49634, 7.86090, 2.03, 4),
            ("VGIN:2312821", 4.05349, 10.54913, 2.78, 3),
        ):
            with self.subTest(key=key):
                rows = [p for p in self.rows if p["site"] == key]
                args = self.inputs[key], self.results[key], rows
                cue = {"porch": True, "silhouette": [left, right], "porch_depth": depth}
                original, _, note = add_porch(*args, cue)
                self.assertIs(original, rows)
                self.assertEqual(note["reason"], "porch post clearance")
                cue["flexible_posts"] = True
                proposal, entry, note = add_porch(*args, cue)
                self.assertEqual(note["status"], "added", note)
                self.assertAlmostEqual(note["depth"], depth)
                self.assertEqual(entry["stair_width"], 1.50)
                self.assertEqual(len(entry["posts"]), count)
                self.assertTrue(left - 0.10 <= entry["left"] <= left)
                self.assertEqual(entry["right"], right)
                for x in entry["posts"]:
                    self.assertGreater(abs(x - entry["door_u"]), 0.75 + 0.15)
                for p in rows:
                    if (
                        not p["id"].endswith(("/landing", "/entry/hood"))
                        and "/steps/" not in p["id"]
                    ):
                        self.assertIn(p, proposal)

    def test_tight_offset_porch_brackets_entire_door_on_narrow_stairs(self):
        # The unmodified holdout has its door on the left. Exercise the
        # tight return there without needing a new entrance or scene.
        key = "VGIN:2313070"
        rows = [p for p in self.rows if p["site"] == key]
        args = self.inputs[key], self.results[key], rows
        cue = {
            "porch": True,
            "silhouette": [0.442, 3.349],
            "porch_depth": 1.90,
            "flexible_posts": True,
        }
        proposal, entry, note = add_porch(*args, cue)
        self.assertEqual(note["status"], "added", note)
        self.assertEqual(entry["stair_width"], 1.20)
        self.assertEqual(len(entry["posts"]), 2)
        for x in entry["posts"]:
            self.assertGreater(abs(x - entry["door_u"]), 0.637 + 0.15)
        steps = [p for p in proposal if "/steps/" in p["id"]]
        self.assertTrue(steps)
        self.assertTrue(all(p["scale"][0] == 1.20 for p in steps))
        # 1.20 m stairs alone would fit here but the 1.274 m casing would not.
        cue["silhouette"] = [0.52, 3.349]
        original, _, note = add_porch(*args, cue)
        self.assertIs(original, rows)
        self.assertEqual(note["reason"], "porch post clearance")

    def test_recheck_grade_at_new_deck_edge(self):
        key = "VGIN:2317518"
        rows = [p for p in self.rows if p["site"] == key]
        site, result = self.inputs[key], self.results[key]
        cue = {
            "porch": True,
            "silhouette": [0.49634, 7.86090],
            "porch_depth": 2.03,
            "flexible_posts": True,
        }
        grade_at, neighbors = local_site(site)

        def high_corner(pts):
            return [99 if x < 0.49 else z for (x, _), z in zip(pts, grade_at(pts))]

        with patch("shape_porch.local_site", return_value=(high_corner, neighbors)):
            proposal, entry, note = add_porch(site, result, rows, cue)
        self.assertIs(proposal, rows)
        self.assertIs(entry, result["entry"])
        self.assertIn("graded porch", note["reason"])


if __name__ == "__main__":
    unittest.main()
