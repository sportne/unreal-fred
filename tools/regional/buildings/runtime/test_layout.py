"""Protect the comparison itself, including the ordered transforms in both layouts."""
import math
import unittest
from collections import Counter

if __package__:
    from . import trial_layout as plan, routes
else:
    import trial_layout as plan
    import routes


class Grid(unittest.TestCase):
    def test_placement_equivalence(self):
        houses = {}
        pairs = {}
        for first, second in plan.STREETS:
            for x, key in enumerate((first, second)):
                points = [(.25, 0.0, 100.0), (1.0, 2.0, 4.0), (1.0, 1.0, 3.0)]
                uv = [(2, 0), (0, 1), (4, 0)]
                houses[key] = ((points, uv, [0]), dict(
                    id=key, slots=["K"+key], pivot=[10*x, 11*x, 56*x]))
            pairs[first+"_"+second] = plan.pair(houses, (first, second))
        def rendered(records):
            counts = Counter()
            for key, xyz, yaw in plan.grid({k: v[1] for k, v in records.items()}):
                (points, uv, ids), row = records[key]
                for j, src in enumerate(points):
                    target = plan.place(dict(pivot=src), (0, 0, 0), yaw, xyz)
                    counts[(row["slots"][ids[j//3]], uv[j],
                            tuple(round(i, 6) for i in target))] += 1
            return counts

        solo = rendered(houses)
        self.assertEqual(sum(solo.values()), plan.COUNT*3)
        self.assertEqual(solo, rendered(pairs))
        self.assertEqual(len(list(plan.grid({k: v[1] for k, v in pairs.items()}))), 72)

    def test_pad_is_outside_wolfe(self):
        self.assertGreater(math.dist(plan.CENTER[:2], (1600, 53000)), 300000)
        points, uv, slots = plan.ground()
        self.assertEqual(len(slots)*3, len(points))
        self.assertEqual(len(points), len(uv))
        self.assertEqual(set(slots), {0, 1, 2})
        for i in range(0, len(points), 3):
            a, b, c = points[i:i+3]
            self.assertLess((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]), 0)

    @unittest.skipUnless((routes.ROOT/"Wolfe6/geometry/light/manifest.json").exists(),
                         "Run M6 replay")
    def test_views(self):
        dataset = routes.plan()
        self.assertEqual(len(dataset["paths"]), 5)
        for route in dataset["paths"]:
            self.assertEqual(len(route), 240)
            coords = [list(map(float, v.split()))[:3] for v in route]
            self.assertLessEqual(max(math.dist(p,q) for p,q in zip(coords,coords[1:])), 301)
            self.assertLess(sum(len(x)+13 for x in route), 14800)
        self.assertEqual(dataset["poses"]["Odd"], dataset["poses"]["HomeAgain"])


if __name__ == "__main__":
    unittest.main()
