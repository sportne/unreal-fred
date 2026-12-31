"""Offline R15B checks. Run python -B tools/regional/r15/sections_test.py."""
from collections import Counter
import random
import unittest

from sections import Section, area, envelope, plan


BOX = (0, 0, 0, 10000, 10000, 1000)


def part(*rows):
    return [Section(m, n, BOX) for m, n in rows]


class SectionsTest(unittest.TestCase):
    def test_exact_material_path_and_determinism(self):
        parts = [part(("/A/Brick", 100), ("/A/Blue", 25)),
                 part(("/B/Brick", 100), ("/A/Blue", 75))]
        self.assertEqual(plan(parts), [[0, 1], [1, 1]])
        self.assertEqual(plan(parts), plan(parts))

    def test_compact_target_and_pin(self):
        parts = [part(("wall", 500), ("sash", 20)),
                 part(("wall", 500), ("sash", 15)),
                 part(("wall", 500), ("sash", 10))]
        dest = plan(parts)
        self.assertEqual([slots[1] for slots in dest], [0, 0, 0])

    def test_limits(self):
        parts = [part(("wall", 100000), ("sash", 65001)),
                 part(("brick", 100000), ("sash", 10000))]
        self.assertEqual(plan(parts), [[0, 0], [1, 1]])
        self.assertEqual(plan([part(("wall", 40)), part(("wall", 100))]), [[0], [1]])
        parts = [part(("wall", 100), ("sash", 10)), part(("brick", 100), ("sash", 50))]
        parts[1] = [Section(s.material, s.count, (0, 0, 1000, 10000, 10000, 2000))
                    for s in parts[1]]
        self.assertEqual(plan(parts), [[0, 0], [1, 1]])

    def test_cumulative_expansion(self):
        # Either incoming piece qualifies, both would exceed the 10% area cap.
        parts = [part(("wall", 100), ("a", 50), ("b", 50)),
                 [Section("brick", 100, BOX), Section("a", 5, (-500, 0, 0, 500, 10000, 1000))],
                 [Section("zinc", 100, BOX), Section("b", 6, (0, -500, 0, 10000, 500, 1000))]]
        # The pinned target for "a" stays in place. Slot "b" may move back to 2.
        self.assertEqual(plan(parts), [[0, 0, 2], [1, 0], [2, 2]])

    def test_fuzz(self):
        gen = random.Random(15)
        for _ in range(200):
            parts = []
            for i in range(gen.randrange(2, 5)):
                x = gen.randint(-1500, 1500)
                mats = gen.sample("abcdefgh", 5)
                parts.append([Section(m, gen.randrange(1, 22000),
                                      (x, 0, 0, x+10000, 10000, 1000)) for m in mats])
            dest = plan(parts)
            targets = [[] for _ in parts]
            moved = 0
            for i, row in enumerate(parts):
                for j, s in enumerate(row):
                    targets[dest[i][j]].append(s)
                    moved += dest[i][j] != i
            self.assertEqual(Counter(s for p in parts for s in p),
                             Counter(s for p in targets for s in p))
            self.assertEqual(sum(map(len, parts))-moved,
                             sum(len({s.material for s in p}) for p in targets))
            for before, after in zip(parts, targets):
                a = envelope(s.bounds for s in before)
                b = envelope(s.bounds for s in after)
                self.assertLessEqual(area(b), 1.1*area(a))
                self.assertGreaterEqual(4*sum(s.count for s in after), sum(s.count for s in before))
                self.assertLessEqual(sum(s.count for s in after), 165000)


if __name__ == "__main__":
    unittest.main()
