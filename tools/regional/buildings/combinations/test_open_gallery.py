"""Wide open galleries on an evenly supported flat-roofed frontage."""

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from combinations import engine, porches, test_galleries


def house(width=11.3, **changes):
    return test_galleries.sample(width, **({"roof": "flat", "entry": "right"} | changes))


class OpenGallery(unittest.TestCase):
    def test_infer_only_the_aligned_end(self):
        for side in ("left", "right"):
            data = house(entry=side)
            model = test_galleries.PorchCombinations().fit(data, upper_gallery="open")
            record = model["record"]
            self.assertEqual(record["evidence"]["estimates"]["upper_entry"], side)
            self.assertNotIn("upper_entry", record["evidence"]["observed"])
            ground, upper = model["design"]["doors"]
            self.assertEqual(ground["loc"][:2], upper["loc"][:2])
            self.assertAlmostEqual(upper["loc"][2] - record["porch_combination"]["deck"][-1], 0.012)
            self.assertEqual(engine.for_street(data[0], record)["design"]["doors"], [ground])
            self.assertEqual(len(record["porch_combination"]["frame"]["posts"]), 4)

    def test_observed_upper_entry_wins(self):
        model = test_galleries.PorchCombinations().fit(house(), upper_gallery="open", upper_entry="left")
        ground, upper = model["design"]["doors"]
        self.assertLess(upper["loc"][0], ground["loc"][0])
        self.assertNotIn("upper_entry", model["record"]["evidence"].get("estimates", {}))

    def test_decline_unsupported_or_uncertain_gallery(self):
        uneven = house()
        post = uneven[1]["record"]["courses"]["posts"]["boxes"][1]
        post[0] -= 0.12
        post[3] -= 0.12
        inferred = house()
        del inferred[1]["record"]["evidence"]["observed"]["bays"]
        low = house()
        low[1]["record"]["volumes"][0]["top"] = 5.0
        for site, model in (uneven, inferred, low, house(12.4), house(roof="front_gable"),
                            house(entry="center"), house(entry="paired")):
            before = model["record"]
            record = porches.adjust(site, before, {"upper_gallery": "open"})
            self.assertFalse(record["decisions"].pop("combinations")["upper_gallery"]["applied"])
            self.assertEqual(record, before)
