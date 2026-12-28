"""Run python -B -m unittest discover -s tools/regional/buildings/storefronts -p test_sites.py."""

import json
import math
import unittest
from collections import Counter
from functools import partial
from itertools import pairwise

if __package__:
    from . import sites
else:
    import sites

CAROLINE, WILLIAM = "VGIN:2317560", "VGIN:2317293"


def area(ring):
    return sum(p[0] * q[1] - q[0] * p[1] for p, q in pairwise([*ring, ring[0]])) / 2


class SiteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.shops = sites.load_sites()

    def test_street_frames(self):
        for s in self.shops.values():
            self.assertAlmostEqual(math.hypot(*s["frame"]["right"]), 1)
            for x, y in s["footprint"]:
                p = [x, y, 2.15]
                self.assertLess(math.dist(p, sites.local(s, sites.world(s, p))), 1e-8)
            self.assertEqual(s["footprint"][:1], [[0, 0]])
            self.assertEqual(s["floors"][1]["footprint"][1], [s["width"], 0])

    def test_mapped_recess_only_once(self):
        s = self.shops[CAROLINE]
        left, right, depth = s["entry"]
        self.assertAlmostEqual(depth, 0.77)
        self.assertEqual(
            s["footprint"][1:5], [[left, 0], [left, depth], [right, depth], [right, 0]]
        )
        self.assertAlmostEqual(
            area(s["floors"][1]["footprint"]) - area(s["footprint"]),
            (right - left) * depth,
        )
        self.assertGreater(min(s["passages"].values()), 1.5)
        self.assertIsNone(self.shops[WILLIAM]["entry"])
        self.assertFalse(self.shops[WILLIAM]["passages"])

    def test_roof_coverage(self):
        for site in self.shops.values():
            projected = 0
            for roof in site["roofs"]:
                floor = site["floors"][roof["floor"]]
                self.assertGreaterEqual(roof["eave"], floor["top"])
                edges = Counter()
                for face in roof["faces"]:
                    self.assertGreater(area(face), 0.001)
                    edges.update(pairwise([*map(tuple, face), tuple(face[0])]))
                self.assertEqual(max(edges.values()), 1)
                ring = roof["footprint"]
                for a, b in edges:
                    if (b, a) not in edges:
                        # An unpaired seam must lie entirely on the perimeter.
                        mid = [(x + y) / 2 for x, y in zip(a[:2], b[:2])]
                        self.assertTrue(
                            any(
                                math.dist(u, mid) + math.dist(v, mid) - math.dist(u, v)
                                < 1e-7
                                for u, v in pairwise([*ring, ring[0]])
                            )
                        )
                self.assertAlmostEqual(
                    sum(area(f) for f in roof["faces"]), area(ring), places=5
                )
                projected += area(ring)
            self.assertAlmostEqual(
                projected, max(area(f["footprint"]) for f in site["floors"]), places=5
            )
        low, middle, high = self.shops[WILLIAM]["roofs"]
        self.assertGreater(high["eave"] - middle["peak"], 2)
        self.assertGreater(middle["eave"] - low["peak"], 2)
        self.assertGreater(max(y for _, y in low["footprint"]), 22)

    def test_local_grade(self):
        for site in self.shops.values():
            x = site["width"] / 2
            y = site["curb_y"]
            g = partial(sites.grade, site)
            self.assertAlmostEqual(g(x, y) - g(x, y - 0.000001), 0.096, places=5)
            self.assertTrue(0.08 < site["deck"] - g(x, 0) < 0.17)
            for u, v in site["footprint"]:
                self.assertLess(site["footing"], g(u, v))
            self.assertTrue(math.isfinite(g(-21, 35)))

    def test_edited_plan_uses_geometry(self):
        facts = json.loads((sites.HERE / "sites.json").read_bytes())[WILLIAM]
        facts["entry"] = [2, 4, 0.9]
        facts["levels"][1]["turns"][-1][1] = 18.1
        model = sites.expand("shop", facts)
        self.assertEqual(model["footprint"][2:4], [[2, 0.9], [4, 0.9]])
        self.assertIn([2.45, 18.1], model["roofs"][0]["footprint"])
        facts["entry"] = [4, 2, 0.9]
        with self.assertRaisesRegex(ValueError, "recess"):
            sites.expand("shop", facts)

    @unittest.skipUnless(
        (sites.R11 / "placements.json").is_file(), "Local R11 study absent"
    )
    def test_comparator_is_rigid_transform(self):
        rows = sites.comparator(self.shops)
        raw = json.loads((sites.R11 / "placements.json").read_bytes())
        for k, s in self.shops.items():
            original = [r for r in raw if r["site"] == k]
            a, b = s["frame"]["right"]
            for before, after in zip(original, rows[k], strict=True):
                self.assertLess(
                    math.dist(before["loc"], sites.world(s, after["loc"])), 1e-8
                )
                self.assertAlmostEqual(
                    after["yaw"] + math.degrees(math.atan2(b, a)), before["yaw"]
                )
                self.assertEqual(
                    dict(after, loc=before["loc"], yaw=before["yaw"]), before
                )

    @unittest.skipUnless(
        (sites.R11 / "inputs.json").is_file()
        and (sites.ROLL / "R3/grade/index.json").is_file(),
        "Local R11 study or terrain absent",
    )
    def test_source_fits(self):
        if __package__:
            from . import site_evidence
        else:
            import site_evidence

        for key, result in site_evidence.audit().items():
            self.assertEqual(result["new_overlap_m2"], 0, key)
            self.assertGreater(result["footprint_iou"], 0.999, key)
            self.assertLess(result["grade"]["max_entry_error_mm"], 5, key)
            for strip in result["roof_absolute_errors"].values():
                self.assertGreater(strip["count"], 0)
                self.assertLess(
                    strip["proposed"]["median_m"], strip["r11"]["median_m"], key
                )


if __name__ == "__main__":
    unittest.main()
