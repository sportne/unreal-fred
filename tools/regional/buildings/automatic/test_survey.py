"""Street, footprint and grade checks using synthetic sites and development data."""

import sys
import unittest
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from automatic import survey as s
from transfer import context


class TileReadback(unittest.TestCase):
    def test_grade_and_signed_readbacks_remain_required(self):
        ground = s.np.zeros((1, 3, 3))
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "road.read"
            raw = bytes(64)  # slot, triangle xyz and three uv pairs
            path.write_bytes(raw)
            mesh = {
                "readback": {"path": path, "sha256": sha256(raw).hexdigest()},
                "labels": ["Asphalt"],
                "actor_origin_ue_cm": [0, 0, 0],
            }
            meshes = {"SM_WP_C319_road_block": mesh}
            read = s._tile.__wrapped__  # Avoid cached surfaces masking failures.
            with patch.object(s, "_indexes", return_value=({}, meshes)), patch.object(
                s, "tile_data", return_value=ground
            ) as grade:
                self.assertEqual(set(read("C319")), {"ground", "Asphalt"})
                with self.assertRaisesRegex(KeyError, "C320_terrain"):
                    read("C320")
                with self.assertRaisesRegex(KeyError, "C326_road"):
                    read("C326")
                path.write_bytes(raw + b"x")
                with self.assertRaisesRegex(ValueError, "Changed input"):
                    read("C319")
                grade.side_effect = FileNotFoundError
                with self.assertRaises(FileNotFoundError):
                    read("C319")

    @unittest.skipUnless(
        (s.ROLLOUT / "R3/grade/index.json").exists()
        and (s.ROLLOUT / "R2-test/mesh_map.json").exists(),
        "Requires pinned regional readbacks",
    )
    def test_road_only_catalog_and_adjacent_urban_tile(self):
        grade, meshes = s._indexes()
        self.assertEqual(
            s.R2_ROAD_ONLY,
            {
                rec["area"]
                for key, rec in grade.items()
                if not rec["far"] and key not in meshes
                and f"SM_WP_{rec['area']}_road_block" in meshes
            },
        )
        for tile in ("C319", "C308", "C326", "C320"):
            with self.subTest(tile=tile):
                layers = s._tile(tile)
                self.assertGreater(len(layers["ground"][0]), 0)
                self.assertGreater(len(layers["Asphalt"][0]), 0)
                self.assertEqual("Curb" in layers, tile == "C320")


class Geometry(unittest.TestCase):
    def test_named_street_beats_nearer_cross_street_and_includes_both_bays(self):
        poly = s.sh.Polygon([(0, 0), (3, 0), (3, -1), (6, -1), (6, 9), (0, 9)])
        roads = {
            "1": {"name": "Cross St", "xy": [(-3, -15), (-3, 20)]},
            "2": {"name": "Two Words St", "xy": [(-7, -10), (14, -10)]},
        }
        link, edge, frame, span = s._front(poly, "23 Two Words Street", roads)
        self.assertEqual((link, edge, span), (2, 0, [0, 6]))
        self.assertEqual(frame["right"], [1, 0])
        with self.assertRaisesRegex(ValueError, "No centerline"):
            s._front(poly, "23 Other Street", roads)

    def test_outward_strip_respects_party_walls_and_ignores_corner_contact(self):
        site = {
            "edge": 2,
            "envelope": [[0, 0], [6, 0], [6, 8], [0, 8]],
            "holes": [],
            "neighbors": [{"footprint": [[-4, -1], [0, -1], [0, 9], [-4, 9]]}],
            "auxiliary": [{"footprint": [[6.8, 1], [8, 1], [8, 7], [6.8, 7]]}],
        }
        s._walls(site)
        self.assertEqual(site["eligible_sides"], ["front", "rear"])
        self.assertEqual(site["clearances"]["right"], 0.8)
        self.assertEqual([w["source_index"] for w in site["walls"]], [2, 3, 0, 1])
        site["neighbors"].append({"footprint": [[2, -2], [4, -2], [4, 0], [2, 0]]})
        s._walls(site)
        self.assertEqual(site["walls"][0]["clear_runs"], [[0, 2], [4, 6]])
        self.assertIn("front", site["eligible_sides"])

    def test_missing_paving_keeps_yard_and_marks_whole_nominal_walk_as_a_gap(self):
        site = {"stations": [-5, 10], "front_span": [0, 5]}
        s._walk(site, {}, -4)
        self.assertEqual(site["approach"], "yard")
        self.assertFalse(site["walk_measured"])
        self.assertEqual(site["walk_gaps"], [[-5, 10]])


@unittest.skipUnless(
    (s.ROLLOUT / "R3/grade/index.json").exists()
    and (s.ROOT / "Saved/phase4c/work/ept_d9_0_play.npy").exists(),
    "Requires local regional source caches",
)
class DevelopmentReplay(unittest.TestCase):
    def test_residential_and_transfer_sites(self):
        houses = s.load(s.HERE.parent / "residential/sites.json")
        rows = [
            r
            for r in s.load(s.HERE.parent / "catalog/houses.json")
            if r["id"] in houses
        ]
        sample = s.load(s.HERE.parent / "transfer/sample.json")["sites"]
        missing = {"id": "missing", "ref": "bad", "address": "1 Main Street"}
        sites = s.survey([*rows, missing, *sample])
        self.assertIn("hold", sites.pop("missing"))
        self.assertEqual(len(sites), 14)
        self.assertEqual(sum(len(sites[r["id"]]["roof_points"]) for r in sample), 2133)
        for key, site in sites.items():
            with self.subTest(site=site["ref"]):
                self.assertNotIn("hold", site)
                if key in houses:
                    old = houses[key]
                    edge, curb, material = (
                        old["edge"],
                        old["curb_y"],
                        old["walk_material"],
                    )
                else:
                    edge, link, _, curb, *_ = context.SURVEY[key]
                    self.assertEqual(site["road"], link)
                    material = "SiteBrick" if site["ref"] == "T09" else "SiteSlab"
                self.assertEqual(
                    (site["edge"], site["walk_material"]), (edge, material)
                )
                self.assertLess(abs(site["curb_y"] - curb), 0.12)
                self.assertLess(site["foundation"], 0)
                self.assertTrue(site["walk_measured"])
                for family in ("residential", "storefronts", "urban"):
                    fit = context.for_family(site, family)
                    self.assertTrue(
                        all(len(r) == len(fit["stations"]) + 1 for r in fit["grade_mm"])
                    )
                for row in site["grade_mm"]:
                    self.assertAlmostEqual(
                        context.grade(site, site["stations"][0], row[0]), row[1] / 1000
                    )
        by_ref = {v["ref"]: v for v in sites.values()}
        self.assertEqual(len(by_ref["T08"]["holes"][0]), 4)
        self.assertTrue(by_ref["T08"]["auxiliary"][0]["linked"])
        self.assertEqual(by_ref["T03"]["auxiliary"], [])


if __name__ == "__main__":
    unittest.main()
