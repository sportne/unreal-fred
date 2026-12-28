"""Keep the supplements distinct from the 12-site comparison and its evidence."""

import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import compare
import house_study
import range_study
import storefronts


class Study(unittest.TestCase):
    def test_libraries_exclude_test_buildings(self):
        if not compare.PIN.exists():
            self.skipTest("No local pilot")
        sites = set(compare.pinned())
        self.assertEqual(len(sites), 12)
        refs = set(compare.load(HERE / "floor_examples.json")["examples"])
        refs.update(
            e["id"] for e in compare.load(HERE / "roof_examples.json")["examples"]
        )
        for family in storefronts.examples().values():
            refs.update(family["sources"])
        self.assertFalse(sites & {ref.split("/")[0] for ref in refs})
        self.assertTrue(set(compare.load(compare.first.LOCK)["examples"]) <= refs)

    def test_figure_variants_have_different_geometry(self):
        examples = list(house_study.trials())
        self.assertEqual(len({range_study.geometry(e["new"]) for e in examples}), 5)
        self.assertEqual(len({e["figure"] for e in examples}), 5)
        self.assertEqual(len({str(e["plan"]["footprint"]) for e in examples}), 1)
        self.assertTrue(all("context" not in e["plan"] for e in examples))

    def test_narrow_lot_exposes_a_real_limit(self):
        prototype = next(k for k in house_study.EXAMPLES if k[0] == "gable")
        code, levels, kind, axis, wall, _, pitch, at, note, cues = prototype

        def fit(width):
            return house_study.house(
                code, levels, kind, axis, wall, (width, 12), pitch, at, note, cues
            )

        small = fit(6.5)
        self.assertFalse(small["info"]["checks"]["issues"])
        self.assertIn("attic", house_study.omissions(small))
        self.assertFalse(house_study.omissions(fit(11.5)))

    def test_colour_and_naming_cannot_inflate_geometry_count(self):
        spec = {"mesh": "case", "loc": [1, 2, 3], "scale": [1, 1, 1], "yaw": 90}
        blue = [{**spec, "id": "shop-a", "finish": "blue"}]
        red = [{**spec, "id": "shop-b", "finish": "red"}]
        self.assertEqual(range_study.geometry(blue), range_study.geometry(red))
        red[0]["scale"] = [1, 2, 1]
        self.assertNotEqual(range_study.geometry(blue), range_study.geometry(red))


if __name__ == "__main__":
    unittest.main()
