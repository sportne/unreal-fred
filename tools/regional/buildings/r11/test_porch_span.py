"""Check estimated porch extents on the four held R11 street entrances."""

import unittest

from shape_porch import _posts, add_porch, axes, np
from split_study import TARGET, load


class OffsetTests(unittest.TestCase):
    def test_move_posts_without_reducing_trim_clearance(self):
        spans = [(3.00, 4.50), (5.64, 6.87)]
        with self.assertRaisesRegex(ValueError, "post clearance"):
            _posts(2.25, 7.20, spans)
        posts = _posts(2.25, 7.20, spans, inset=0.15)
        self.assertEqual(len(posts), 3)
        self.assertGreater(posts[-1], 6.87 + 0.15)


@unittest.skipUnless((TARGET / "placements.json").exists(), "requires R11 split drafts")
class SpanTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs, cls.results, cls.rows = [
            load(TARGET / f"{part}.json")
            for part in ("inputs", "results", "placements")
        ]

    def draft(self, key):
        return (
            self.inputs[key],
            self.results[key],
            [p for p in self.rows if p["site"] == key],
        )

    def test_partial_and_full_spans(self):
        for key, left, right, depth in (
            ("VGIN:2324369", 2.25, 7.20, 1.88),
            ("VGIN:2324496", 0.13, 6.84, 2.07),
            ("VGIN:2321715", 0.13, 6.04, 1.83),
            ("VGIN:2320836", 0.22, 6.69, 2.16),
        ):
            with self.subTest(site=key):
                site, result, rows = self.draft(key)
                railing = key in {"VGIN:2321715", "VGIN:2320836"}
                light = key == "VGIN:2324496"
                cue = {
                    "porch": True,
                    "silhouette": [left, right],
                    "porch_depth": depth,
                    "railing": railing,
                    "light_porch": light,
                }
                proposal, entry, note = add_porch(site, result, rows, cue)
                self.assertEqual(note["status"], "added", note)
                self.assertAlmostEqual(note["depth"], depth)
                self.assertEqual((entry["left"], entry["right"]), (left, right))
                self.assertEqual(len({p["id"] for p in proposal}), len(proposal))
                door = next(p for p in rows if p["mesh"] == "fitted_door")
                self.assertIn(door, proposal)
                roof = next(p for p in proposal if p["mesh"] == "r9_porch_roof")
                self.assertAlmostEqual(roof["scale"][0], right - left + 0.16)
                self.assertEqual(roof["overrides"], {"iron": "cream"} if light else {})
                rails = [p for p in proposal if "/porch/rail/" in p["id"]]
                self.assertEqual(bool(rails), railing)
                for part in rails:
                    off = (np.array(part["loc"]) - door["loc"]) @ axes(door).T
                    self.assertGreater(off[0], entry["stair_width"] / 2)
                    self.assertLess(
                        part["loc"][2] + part["scale"][2], entry["deck"] + 0.69
                    )

    def test_reject_outside_wall_or_stairs_and_keep_input(self):
        site, result, rows = self.draft("VGIN:2324369")
        for span in ([0, 7.2], [2.25, 7.45], [3.2, 7.2], [2.25], [2.25, float("nan")]):
            proposal, entry, note = add_porch(
                site, result, rows, {"porch": True, "silhouette": span}
            )
            self.assertEqual(note["status"], "held", span)
            self.assertIs(proposal, rows)
            self.assertIs(entry, result["entry"])


if __name__ == "__main__":
    unittest.main()
