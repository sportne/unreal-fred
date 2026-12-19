import unittest

import plan
from plan import sh

SHELL = sh.Polygon([(0, 0), (12, 0), (12, 6), (0, 6)])
ROADS = {("1", "Lane"): sh.box(-10, -10, 20, -8)}


def roof(pitch):
    return [[[0, 0, 4], [12, 0, 4], [0, 6, 4 + 6 * pitch]]]


def fit(key):
    if key == "protected":
        raise ValueError("authored")
    return dict(
        id=key,
        footprint=list(SHELL.exterior.coords)[:-1],
        ground=0,
        eaves=[[[0, 0, 4], [12, 0, 4]]] * 4,
        roof=roof(0.4),
    )


class TestPlanner(unittest.TestCase):
    def test_fallback(self):
        from types import SimpleNamespace
        triangles = roof(0) + [[[12, 0, 4], [12, 6, 4], [0, 6, 4]]]
        def unavailable(key):
            raise ValueError('insufficient returns')

        region = SimpleNamespace(
            fit=unavailable, info={"raw": dict(zone="play", ground=0, seed_top=4)},
            seeds={},
        )
        def run(shell):
            return plan.generate(region, {"raw": shell}, ROADS, ["raw"], 1, True)
        self.assertIn("raw", run(SHELL)["skipped"])
        # Simulate a failed fit for a raw shell by adding a validated seed.
        region.seeds["raw"] = (plan.np.asarray(triangles), True)
        self.assertEqual(run(SHELL)["buildings"][0]["tier"], "simplified")
        courtyard = SHELL.difference(sh.box(1, 1, 3, 3))
        row = run(courtyard)["buildings"][0]
        self.assertEqual(row["tier"], "minimum")
        self.assertEqual(row["seed_triangles"], triangles)

    def test_access(self):
        road = plan.entrance(fit("A"), {}, ROADS)
        self.assertEqual(road["access"]["door"], [7.5, 0])
        self.assertEqual(road["access"]["mode"], "road")
        blocked = plan.entrance(fit("A"), {"B": sh.box(7, -6, 8, -5)}, ROADS)
        self.assertEqual(blocked["access"]["mode"], "yard")
        self.assertEqual(blocked["front"], 2)
        for gap, hidden in [(3, True), (3.01, False)]:
            result = plan.entrance(fit("A"), {"B": sh.box(1, -6, 2, -gap)}, ROADS)
            self.assertEqual(0 in result["suppress"], hidden)
            self.assertEqual(result["front"] != 0, hidden)

    def test_slopes(self):
        self.assertEqual(plan.roof_options(roof(0.02)), ["Membrane"])
        self.assertEqual(plan.roof_options(roof(0.2)), ["Zinc", "Steel"])
        self.assertIn("Slate", plan.roof_options(roof(0.4)))
        with self.assertRaises(ValueError):
            plan.roof_options(roof(0.02) + roof(0.4))

    def test_context(self):
        buildings = {"A": SHELL, "protected": sh.box(20, 0, 50, 30)}
        batch = plan.generate(self, buildings, ROADS, ["protected", "A"], 123)
        self.assertEqual(batch["skipped"], {"protected": "authored"})
        solo = plan.generate(self, buildings, ROADS, ["A"], 123)
        self.assertEqual(batch["buildings"], solo["buildings"])
        before = plan.choices(fit("A"), {}, 123)
        after = solo["buildings"][0]
        self.assertGreater(
            after["draws"]["style"]["weights"]["workshop"],
            before["draws"]["style"]["weights"]["workshop"],
        )
        self.assertEqual(
            after["draws"]["style"]["roll"], before["draws"]["style"]["roll"]
        )

    fit = staticmethod(fit)
    info = {"A": {"source": "fixture"}}


if __name__ == "__main__":
    unittest.main()
