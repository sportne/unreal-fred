"""Probe the single projecting deck on each tall Winchester row house or shop."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from expansion import abfronts as ab
from expansion.public import np
from hanover.building_check import intersections


class Winchester(unittest.TestCase):
    def test_third_storey_doors(self):
        owners = [i for i, design in ab.PLANS.items() if design.floors >= 3]
        self.assertEqual(len(owners), 15)
        for owner in owners:
            with self.subTest(owner=owner):
                mesh, panels = ab.group.build(f"VGIN:{owner}")
                door, = [p for p in panels if p.mat == "BalconyDoor"]
                front = ab.PLANS[owner].front
                self.assertEqual(door.indices, (front, 1, 2))
                below = next(p for p in panels if p.indices == (front, 1, 1))
                self.assertAlmostEqual(door.w, below.w)
                self.assertAlmostEqual(
                    door.origin[2] + door.h, below.origin[2] + below.h + 3.35
                )
                xyz = np.asarray(
                    [t for faces in mesh.values() for t, _, _ in faces], dtype="<f4"
                ) * [0.01, -0.01, 0.01]
                # Probe beyond the stone threshold, inside the front guard.
                for x in (-0.45 * door.w, 0, 0.45 * door.w):
                    for depth in (0.24, 0.65):
                        pt = np.array(door.pt(x, 0, door.depth + depth))
                        hits = intersections(xyz, pt, [0, 0, 1])
                        self.assertAlmostEqual(
                            max(z for z in hits if z < door.h), -0.05, delta=0.0001
                        )


if __name__ == "__main__":
    unittest.main()
