"""Offline frame, terrain and earlier-model checks for the four urban sites."""

import json
import math
import unittest
from itertools import pairwise
from unittest.mock import patch

if __package__:
    from . import urban_sites as sites
else:
    import urban_sites as sites


def area(q):
    return sum(x * b - y * a for (x, y), (a, b) in pairwise([*q, q[0]])) / 2


class UrbanSites(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sites = sites.load_sites()
        cls.by_ref = {s["ref"]: s for s in cls.sites.values()}

    def test_named_street_frames(self):
        catalog = json.loads((sites.HERE.parent / "catalog/urban.json").read_bytes())
        expected = {
            r["id"]: r for r in catalog if r["ref"] in {"U05", "U06", "U13", "U22"}
        }
        self.assertEqual(self.sites.keys(), expected.keys())
        for key, site in self.sites.items():
            self.assertEqual(site["address"] + " Street", expected[key]["address"])
            self.assertEqual(site["ref"], expected[key]["ref"])
            self.assertEqual(site["envelope"][:2], [[0, 0], [site["width"], 0]])
            self.assertAlmostEqual(math.hypot(*site["frame"]["right"]), 1)
            left, right = site["front_span"]
            self.assertLessEqual(left, 0)
            self.assertGreaterEqual(right, site["width"])
            self.assertAlmostEqual(right - left, site["frontage"])
            self.assertGreater(area(site["envelope"]), 0)
            for x, y in site["envelope"]:
                xyz = [x, y, 3.4]
                back = sites.local(site, sites.world(site, xyz))
                self.assertLess(math.dist(back, xyz), 1e-8)

    def test_only_the_two_actual_cross_streets(self):
        left = {
            ref: s["side_road"] for ref, s in self.by_ref.items() if "side_road" in s
        }
        self.assertEqual(left, {"U06": 353269, "U13": 353528})
        church = self.by_ref["U13"]
        self.assertEqual((church["edge"], church["road"]), (4, 353038))
        # Princess Anne is southwest. The earlier shell's Wolfe-facing
        # entrance would instead put the main approach on the northwest.
        a, b = church["frame"]["right"]
        self.assertTrue(b < 0 and -a < 0)
        self.assertLess(sites.grade(church, 28.85, 22.84), -2.4)
        self.assertGreater(sites.grade(church, 7, 0), -0.8)

    def test_adjoining_ids_have_one_owner(self):
        parts = {
            ref: {item["id"] for item in s["auxiliary"]}
            for ref, s in self.by_ref.items()
            if s["auxiliary"]
        }
        self.assertEqual(
            parts,
            {
                "U05": {"VGIN:2317270", "VGIN:2317275"},
                "U06": {"VGIN:2317225", "VGIN:2317232"},
            },
        )
        for s in self.sites.values():
            all_parts = s["auxiliary"] + s["neighbors"]
            self.assertEqual(
                len({s["id"], *(p["id"] for p in all_parts)}), len(all_parts) + 1
            )
            for p in all_parts:
                self.assertGreater(area(p["footprint"]), 0)
        for p in self.by_ref["U06"]["auxiliary"]:
            self.assertLess(max(x for x, y in p["footprint"]), -5.75)

    def test_grid_interpolation_and_curb_breaks(self):
        for site in self.sites.values():
            xs = site["stations"]
            ys = [r[0] for r in site["grade_mm"]]
            self.assertEqual(xs, sorted(set(xs)))
            self.assertEqual(ys, sorted(set(ys)))
            for y, *heights in site["grade_mm"]:
                for x, mm in zip(xs, heights, strict=True):
                    self.assertAlmostEqual(sites.grade(site, x, y), mm / 1000)
            curb = site["curb_y"]
            self.assertTrue(ys[2] < curb < site["walk"][0] <= ys[3])
            self.assertTrue(ys[3] < ys[4] <= site["walk"][1])
            self.assertAlmostEqual(
                sites.grade(site, 4, curb) - sites.grade(site, 4, curb - 1e-8),
                0.096,
            )
            for a, b in site["walk_gaps"]:
                x = (a + b) / 2
                self.assertAlmostEqual(
                    sites.grade(site, x, curb), sites.grade(site, x, curb - 1e-8)
                )
            if "side_curb" in site:
                x = site["side_curb"]
                self.assertAlmostEqual(
                    sites.grade(site, x, 6) - sites.grade(site, x - 1e-8, 6), 0.096
                )

    def test_r11_reframing_only_changes_position_and_yaw(self):
        for key, site in self.sites.items():
            if key == sites.CHURCH:
                continue
            row = {"site": key, "mesh": "fitted_door", "loc": [5, 7, 9], "yaw": 121}
            with patch.object(sites, "_prior", return_value=[row]):
                (moved,) = sites.comparator({key: site})[key]
            pos = sites.world(site, moved["loc"])
            self.assertLess(math.dist(row["loc"], pos), 1e-8)
            a, b = site["frame"]["right"]
            self.assertAlmostEqual(moved["yaw"] + math.degrees(math.atan2(b, a)), 121)
            self.assertEqual(dict(moved, yaw=121, loc=row["loc"]), row)
            self.assertFalse(sites.comparator_definitions(site))
            with (
                patch.object(sites, "_prior", return_value=[row, row]),
                self.assertRaisesRegex(ValueError, "ambiguous"),
            ):
                sites.comparator({key: site})

    @unittest.skipUnless(
        (sites.PHASE2 / "SM_Regional02_0199.bin").is_file()
        and (sites.ROLL / "R3a/work/0199/owners.npz").is_file(),
        "Original Phase 2 and R3a records required",
    )
    def test_phase2_mesh_uses_the_wolfe_door_and_original_atlas(self):
        s = self.by_ref["U13"]
        (row,) = sites.comparator({s["id"]: s})[s["id"]]
        mesh = sites.comparator_definitions(s)[row["mesh"]]
        self.assertEqual(len(mesh), 5146)
        palette = {}
        sites.comparator_finishes(palette)
        self.assertEqual(set(palette), {slot for slot, v, uv in mesh})
        atlas = [(v, uv) for slot, v, uv in mesh if slot == "phase2_Atlascottage"]
        self.assertEqual(len(atlas), 2 * (91 + 1))
        door = [(v, uv) for v, uv in atlas if min(u for u, h in uv) > 0.5]
        self.assertEqual(len(door), 2)
        for points, uv in door:
            for (x, y, z), (u, v) in zip(points, uv, strict=True):
                self.assertAlmostEqual(x, 0.196, places=2)
                self.assertTrue(12 < y < 14)
                self.assertAlmostEqual(
                    z + s["frame"]["origin"][2], 11.272 if v < 0.5 else 13.632, places=4
                )

    @unittest.skipUnless(
        (sites.ROLL / "R3/grade/index.json").is_file()
        and (sites.ROLL / "R9/kit/transfer.json").is_file()
        and (sites.ROLL.parent / "phase4c/work/ept_d9_0_play.npy").is_file()
        and (sites.PHASE2 / "SM_Regional02_0199.bin").is_file()
        and (sites.ROLL / "R3a/work/0199/owners.npz").is_file()
        and all((sites.ROLL / path).is_file() for path, stamp in sites._PRIOR.values()),
        "Local R11 studies, terrain, Phase 2 transfer and 3DEP cache required",
    )
    def test_source_replay(self):
        if __package__:
            from . import site_evidence
        else:
            import site_evidence

        report = site_evidence.audit()
        self.assertEqual(sum(r["grade"]["nodes"] for r in report.values()), 4850)
        self.assertEqual(sum(r["roof_returns"]["count"] for r in report.values()), 7634)
        self.assertEqual(sum(r["prior_placements"] for r in report.values()), 553)
        for row in report.values():
            self.assertGreater(row["input_outline"]["iou"], 0.9999)
            self.assertLess(row["input_outline"]["max_shift_mm"], 0.71)
            self.assertEqual(row["roof_abs_p50_p90_m"]["uncovered"]["earlier"], 0)
        bank = report[self.by_ref["U05"]["id"]]["rear_y19.2_to_28_all_classes"]
        self.assertGreater(bank["x=5..6.5"]["local_z10_50_90_m"][1], 8)
        self.assertLess(bank["x=9.5..11.6"]["local_z10_50_90_m"][2], 0.1)


if __name__ == "__main__":
    unittest.main()
