"""Street frame, context, grade and earlier-fit checks for the house study."""

import json
import math
import unittest
from itertools import pairwise
from unittest.mock import patch

if __package__:
    from . import house_sites as sites
else:
    import house_sites as sites


def area(ring):
    return sum(x * v - y * u for (x, y), (u, v) in pairwise([*ring, ring[0]])) / 2


class HouseSites(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sites = sites.load_sites()

    def test_named_street_frames(self):
        catalog = json.loads((sites.HERE.parent / "catalog/houses.json").read_bytes())
        index = {
            row["id"]: row
            for row in catalog
            if row["ref"] in ("H01", "H11", "H19", "H20")
        }
        self.assertEqual(self.sites.keys(), index.keys())
        for key, s in self.sites.items():
            self.assertEqual(s["ref"], index[key]["ref"])
            self.assertEqual(s["address"] + " Street", index[key]["address"])
            self.assertAlmostEqual(math.hypot(*s["frame"]["right"]), 1)
            self.assertEqual(s["envelope"][:2], [[0, 0], [s["width"], 0]])
            self.assertGreaterEqual(s["frontage"], s["width"])
            self.assertGreater(area(s["envelope"]), 0)
            for x, y in s["envelope"]:
                p = [x, y, 2.1]
                self.assertLess(math.dist(p, sites.local(s, sites.world(s, p))), 1e-8)

    def test_separate_outlines_belong_to_one_assembly(self):
        self.assertEqual(
            {s["ref"]: s["porch"]["id"] for s in self.sites.values() if "porch" in s},
            {"H11": "VGIN:2317153", "H20": "VGIN:2321588"},
        )
        for s in self.sites.values():
            context = list(s["neighbors"])
            if "porch" in s:
                context.append(s["porch"])
            ids = {s["id"], *(row["id"] for row in context)}
            self.assertEqual(len(ids), 1 + len(context))
            for row in context:
                self.assertGreater(area(row["footprint"]), 0, row["id"])

    def test_grade_nodes_and_curb_breaks(self):
        for s in self.sites.values():
            rows = s["grade_mm"]
            ys = [r[0] for r in rows]
            self.assertEqual(ys, sorted(set(ys)))
            curb = s["curb_y"]
            self.assertTrue(
                ys[2] < curb < s["walk"][0] <= ys[3] < ys[4] <= s["walk"][1]
            )
            for y, *heights in rows:
                for x, mm in zip(sites.STATIONS, heights, strict=True):
                    self.assertAlmostEqual(sites.grade(s, x, y), mm / 1000)
            self.assertAlmostEqual(
                sites.grade(s, 3, curb) - sites.grade(s, 3, curb - 1e-7),
                0.096,
                places=6,
            )
            for left, right in s["walk_gaps"]:
                x = (left + right) / 2
                self.assertAlmostEqual(
                    sites.grade(s, x, curb), sites.grade(s, x, curb - 1e-7)
                )
            if "side_curb" in s:
                x = s["side_curb"]
                self.assertLess(sites.STATIONS[0], x)
                self.assertLess(x, s["side_walk"][0])
                self.assertLess(s["side_walk"][0], sites.STATIONS[1])
                self.assertAlmostEqual(
                    sites.grade(s, x, 4) - sites.grade(s, x - 1e-7, 4), 0.096, places=6
                )
            self.assertLess(max(sites.grade(s, *p) for p in s["envelope"]), -0.03)

    def test_comparison_is_one_rigid_transform(self):
        for key, s in self.sites.items():
            orig = {
                "site": key,
                "mesh": "fitted_door",
                "yaw": 87,
                "loc": [42, -39, 17.2],
                "scale": [1, 1, 1],
            }
            with patch.object(sites, "_prior", return_value=[orig]):
                (row,) = sites.comparator({key: s})[key]
            self.assertLess(math.dist(sites.world(s, row["loc"]), orig["loc"]), 1e-8)
            a, b = s["frame"]["right"]
            self.assertAlmostEqual(
                row["yaw"] + math.degrees(math.atan2(b, a)), orig["yaw"]
            )
            self.assertEqual(dict(row, loc=orig["loc"], yaw=orig["yaw"]), orig)
            with (
                patch.object(sites, "_prior", return_value=[orig, orig]),
                self.assertRaisesRegex(ValueError, "ambiguous"),
            ):
                sites.comparator({key: s})

    @unittest.skipUnless(
        (sites.ROLL / "R3/grade/index.json").is_file()
        and (sites.ROLL / "R9/kit/transfer.json").is_file()
        and (sites.ROLL.parents[1] / "Saved/phase4c/work/ept_d9_0_play.npy").is_file()
        and all(
            (sites.ROLL / path).is_file() for path, digest in sites._PRIOR.values()
        ),
        "Original local studies, terrain and 3DEP cache required",
    )
    def test_pinned_source_replay(self):
        if __package__:
            from . import site_evidence
        else:
            import site_evidence

        results = site_evidence.audit()
        for key, row in results.items():
            self.assertGreater(row["input_outline"]["iou"], 0.9999, key)
            self.assertLess(row["input_outline"]["max_shift_mm"], 0.71, key)
            self.assertEqual(row["roof_abs_p50_p90_m"]["uncovered"]["earlier"], 0, key)
            if "porch" in row:
                self.assertGreater(row["porch"]["outline_iou"], 0.998, key)
        self.assertEqual(sum(r["prior_placements"] for r in results.values()), 332)
        self.assertEqual(sum(r["roof_returns"]["count"] for r in results.values()), 825)


if __name__ == "__main__":
    unittest.main()
