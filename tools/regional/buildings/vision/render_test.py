"""Run with python -B <this file>. Synthetic inputs only, unrelated to readings."""

import unittest

from render_model import DOORS, Draft, pack, positions


def fixtures():
    widths = [12.4, 7.9, 10.6, 11.6, 5.3, 8.9, 7.8, 14.7]
    roofs = ["cross_gable", "shed", "side_gable", "gambrel",
             "front_gable", "hip", "flat", "mansard"]
    cases = {}
    for i, (width, roof) in enumerate(zip(widths, roofs)):
        shop = i in (1, 6)
        lower = [["paired", .18], ["door", .5], ["triple", .80]]
        if shop:
            lower = [["display", .18], ["double_door", .51], ["display", .82]]
        if i == 0:
            lower = [["door", .13], ["paired", .35], ["door", .68], ["passage", .88]]
        if i == 4:
            lower = [["door", .19], ["window", .69]]
        levels = (2, 3, 1, 1, 2, 1, 2, 2)[i]
        row = [["window", x] for x in (.16, None, .84)]
        obs = dict(use="shop" if shop else "house", floors=levels, roof=roof, attic=2 if i == 4 else 0,
                   dormers=(0, 0, 2, 3, 0, 1, 0, 2)[i], chimneys=[.19] if not shop else [],
                   rows=[lower, *([row] * (levels - 1))], wall="brick" if i % 2 else "siding",
                   color="red" if i % 2 else "cream", trim="white", shutters=i in (2, 3, 4),
                   roof_color="dark", porch="none" if shop or not i else "full",
                   cover=None if shop or not i else ["shed", "hip", "gable", "flat"][i % 4],
                   rail=not shop and bool(i), steps=0 if shop else 4, awning=shop)
        cases[f"S{i}"] = {"width": width, "arms": {"a": obs}}
    return cases


class CommonFixture(unittest.TestCase):
    def test_roofs(self):
        for case in fixtures().values():
            obs = case["arms"]["a"]
            with self.subTest(roof=obs["roof"]):
                draft = Draft(case["width"], obs).build()
                self.assertEqual(draft.fitted["roof"], obs["roof"])
                self.assertEqual(len(draft.fitted.get("dormers", [])), obs["dormers"])
                self.assertEqual(draft.fitted.get("attic", 0), obs["attic"])
                self.assertTrue(all(min(p["scale"]) > 0 for p in draft.items.values()))

    def test_door_fallback(self):
        for w, n in ((8, 3), (5.3, 2)):
            model = Draft(w, {"rows": [[]]}).build()
            self.assertEqual(len(model.rows[0]), n)
            self.assertTrue(any(k in DOORS for k, *_ in model.rows[0]))
        seen = [["window", .15], ["window", .82]]
        model = Draft(8, {"rows": [seen]}).build()
        self.assertEqual([kind for kind, *_ in model.rows[0]], ["window", "door", "window"])
        packed = [["window", .12], ["window", .36], ["window", .60], ["window", .85]]
        model = Draft(4.8, {"rows": [packed]}).build()
        self.assertTrue(any("Replaced" in s for s in model.changes))

    def test_fit(self):
        row = [["door", .02], ["window", .01], ["display", None], ["paired", .99]]
        fits = pack(positions(row, 8), 8, [], 0)
        edges = [(x - w / 2, x + w / 2) for _, x, w in fits]
        self.assertGreater(edges[0][0], .20)
        self.assertLess(edges[-1][1], 7.8)
        for (_, r), (l, _) in zip(edges, edges[1:]):
            self.assertGreaterEqual(l - r, .299)

    def test_porch_approach(self):
        # Include any near-edge stair in the partial cover. A distant
        # entrance retains its separate stoop and its side of the front.
        for span, frac, covered in (("left", .505, True), ("right", .52, True),
                                    ("right", .14, False), ("left", .85, False)):
            obs = dict(rows=[[["door", frac]]], porch=span, steps=4, rail=True)
            draft = Draft(9, obs).build()
            p = draft.fitted["porch"]
            self.assertEqual(p["left"] <= 9 * frac - .68 and 9 * frac + .68 <= p["right"],
                             covered)
            self.assertEqual("Study/steps/0/0" in draft.items, not covered)

    def test_repeat(self):
        obs = fixtures()["S3"]["arms"]["a"]
        first = Draft(8, obs).build()
        again = Draft(8, obs).build()
        self.assertEqual(first.report(), again.report())
        self.assertEqual(first.items, again.items)


if __name__ == "__main__":
    unittest.main()
