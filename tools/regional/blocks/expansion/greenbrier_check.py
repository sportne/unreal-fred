"""Check the garden windows and balcony soffits on the Greenbrier slope."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from expansion import jcfronts, jdfronts


class Greenbrier(unittest.TestCase):
    def test_garden_windows(self):
        for block in (jcfronts, jdfronts):
            for owner, design in block.PLANS.items():
                if design.floors != 3:
                    continue
                panels = block.panels(f"VGIN:{owner}")
                for edge, (count, _) in design.extra.items():
                    panes = [
                        p for p in panels
                        if p.mat == "HousePane" and p.indices[::2] == (edge, 0)
                    ]
                    with self.subTest(owner=owner, edge=edge):
                        self.assertEqual(len({tuple(p.origin) for p in panes}), count)
                        self.assertEqual(len(panes), count)
                        # Deck level is 81 mm below the upstairs door.
                        soffit = min(
                            p.origin[2] for p in panels
                            if p.mat == "BalconyDoor" and p.indices[::2] == (edge, 1)
                        ) - 0.081 - 0.197
                        for pane in panes:
                            self.assertGreater(pane.h, 1.3)
                            self.assertGreater(soffit - pane.origin[2] - pane.h, 0.21)
                            # Check both recessed glazing and projecting stone.
                            r = pane.w / 2 + 0.065
                            grade = max(
                                block.group.grade(pane, x, depth)
                                for x in (-r, 0, r)
                                for depth in (0, pane.depth, pane.depth + 0.055)
                            )
                            self.assertGreater(pane.origin[2] - 0.067 - grade, 0.10)


if __name__ == "__main__":
    unittest.main()
