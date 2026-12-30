"""Check the windows under the garden decks and along exposed end walls."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from expansion import iyfronts, izfronts, jafronts


class NolanWindows(unittest.TestCase):
    def test_sills_and_heads(self):
        for block in (iyfronts, izfronts, jafronts):
            for owner, design in block.town.units.items():
                with self.subTest(owner=owner):
                    panels = block.panels(f"VGIN:{owner}")
                    deck, = [p for p in panels if p.mat == "BalconyDoor"]
                    pair = []
                    for p in panels:
                        edge, _, floor = p.indices
                        if floor or edge == design.front or p.mat != "HousePane":
                            continue
                        rear = edge in design.extra
                        if rear:
                            pair.append(p.origin[2])
                        # From upper door sill to deck underside or stone band.
                        limit = deck.origin[2] - (0.396 if rear else 0.451)
                        self.assertGreater(limit - p.origin[2] - p.h - 0.163, 0.059)
                        self.assertGreater(p.h, 0.8)
                        r = p.w / 2 + 0.121
                        grade = max(
                            block.town.grade(p, x, d)
                            for x in (-r, -r / 2, 0, r / 2, r)
                            for d in (0, p.depth, p.depth + 0.148)
                        )
                        self.assertGreater(p.origin[2] - 0.118 - grade, 0.10)
                    self.assertEqual(len(pair), 2)
                    self.assertAlmostEqual(*pair)


if __name__ == "__main__":
    unittest.main()
