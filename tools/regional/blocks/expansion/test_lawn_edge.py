"""Run with python -B test_lawn_edge.py and the local regional ground inputs."""

import sys
import unittest
from copy import deepcopy
from importlib import import_module
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from expansion import lawn_edge as edge
else:
    from . import lawn_edge as edge

np, sh, palette = edge.np, edge.sh, edge.low.PALETTE


class LawnEdge(unittest.TestCase):
    def test_ground_registers_east_and_north_at_cell_centers(self):
        pixels = np.array([[0, 1, 1], [2, 3, 3]])
        colors = np.eye(4, 3)
        with patch.object(edge, "_ground", return_value=(pixels, [-6, 4], colors)):
            sample = edge._substrate(np.array([[-5.5, 4.5], [-5, 5], [-4.5, 4.5]]))
            np.testing.assert_allclose(sample, [[1, 0, 0], [0.25] * 3, [0, 1, 0]])
            with self.assertRaises(ValueError):
                edge._substrate(np.array([[-7, 5]]))

    def test_whole_patch_must_be_grass_and_fit_the_page(self):
        pixels = np.ones((20, 20), dtype=int)
        pixels[:10] = 3
        info = {
            "bounds": {"Core": [-18, -18, 18, 18]},
            "classes": ["unassigned", "turf", "woodland", "rough", "hard"],
        }
        region = sh.box(-10, -10, 10, 10)
        with (
            patch.object(edge, "_pages", return_value=info),
            patch.object(edge, "_ground", return_value=(pixels, [-10, -10], None)),
        ):
            page = "/Game/RegionalGround/MI_Ground_Core"
            self.assertEqual(edge._grass_page(region), page)
            self.assertIsNone(edge._grass_page(region.buffer(1)))
            pixels[4, 12] = 4
            self.assertIsNone(edge._grass_page(region))
            self.assertEqual(edge._grass_page(region - sh.box(2, -6, 3, -5)), page)

    def test_clearing_fades_without_touching_soil_or_cached_data(self):
        site = SimpleNamespace(GRID=np.eye(2))
        group = SimpleNamespace(
            data={"garden_depth": 10}, clearing=sh.box(1, 2, 11, 12)
        )
        plants = SimpleNamespace(group=group)
        xyz = [[0, 0, 0], [200, 0, 0], [500, 100, 1]]
        face = (xyz, [[0, 0], [1, 0], [0, 1]], [[1, 1, 1]] * 3)
        slots = {edge.kit.SOD: [face], edge.kit.SOIL: [face], palette: [face]}
        actor = dict(
            id="Plant_JFGreen", mesh="bed", xyz_cm=[100, -700, 0], evidence="JF"
        )
        original = deepcopy((slots, actor))
        rows, shapes = [actor], {"bed": slots}
        edge.apply("H", None, None, rows, shapes)
        self.assertIs(shapes["bed"], slots)
        self.assertIs(rows[0], actor)
        with patch.object(edge, "_substrate", return_value=np.full(3, 0.05)):
            edge.apply("JF", site, plants, rows, shapes)
        self.assertEqual((slots, actor), original)
        self.assertIs(shapes["bed"][edge.kit.SOIL], slots[edge.kit.SOIL])
        self.assertNotIn(edge.kit.SOD, shapes["bed"])
        retained, lawn = shapes["bed"][palette]
        self.assertIs(retained, face)
        self.assertEqual(lawn[:2], face[:2])
        rgb = np.array(lawn[2])
        np.testing.assert_allclose(rgb[0], 0.05)
        self.assertTrue((rgb[0] < rgb[1]).all() and (rgb[1] < rgb[2]).all())

    def test_small_residential_lawns_keep_original_sod(self):
        for code in ("GZ", "HB"):
            with self.subTest(code=code):
                plants = import_module(f"{edge.__package__}.{code.lower()}plants")
                rows = list(plants.placements())
                bed = next(r for r in rows if r["id"] == f"Plant_{code}Green")
                shapes = plants.geometry().copy()
                original = shapes[bed["mesh"]]
                edge.apply(code, plants.group.public, plants, rows, shapes)
                self.assertIs(shapes[bed["mesh"]], original)
                self.assertTrue(original[edge.kit.SOD])
                self.assertEqual(rows, plants.placements())

    def test_packed_station_stalls_clear_the_actual_asphalt(self):
        for code in ("BL", "BM"):
            with self.subTest(code=code):
                prefix = edge.__package__ + "." + code.lower()
                site = import_module(prefix + "public")
                plants = import_module(prefix + "plants")
                rows = site.placements() + plants.placements()
                base = site.geometry() | plants.geometry()
                shapes = base.copy()
                edge.apply(code, site, plants, rows, shapes)
                key = code + "_Lot"
                changed = {
                    r["id"] for r in rows
                    if shapes.get(r["mesh"]) is not base.get(r["mesh"])
                }
                stall = "YD_" + key + "_Stalls"
                self.assertEqual(changed, {stall})
                lawn = next(r for r in rows if r["id"] == f"Plant_{code}Green")
                self.assertIn(edge.kit.SOD, shapes[lawn["mesh"]])
                path = next(r["mesh"] for r in rows if r["id"] == stall)
                self.assertIn(edge.public.kit.STRIPE, base[path])
                paint_colors = np.array([c for _, _, c in shapes[path][palette]])
                self.assertTrue(((paint_colors > 0.24) & (paint_colors < 0.5)).all())

                def packed(name):
                    row = next(r for r in rows if r["id"] == name)
                    faces = next(iter(shapes[row["mesh"]].values()))
                    raw = np.array([v for v, _, _ in faces], dtype="<f4")
                    return (raw + row["xyz_cm"]) / [100, -100, 100] + [0, 0, 10]

                paint, lot = packed(stall), packed("YD_" + key)
                outline = sh.union_all(sh.polygons(paint[:, :, :2] @ site.GRID.T))
                self.assertLess((outline ^ site.markings()[key]).area, 0.001)
                self.assertLess((outline - site.yards()[key]).area, 0.001)
                points = np.vstack([paint.reshape(-1, 3), paint.mean(1)])
                asphalt = edge.public.central._heights(lot, points[:, :2])
                np.testing.assert_allclose(points[:, 2] - asphalt, 0.006, atol=1e-6)

    def test_campus_buckner_and_shelters_use_whole_lawns(self):
        for code in ("HS", "HU", "JQ", "JR"):
            with self.subTest(code=code):
                plants = import_module(f"{edge.__package__}.{code.lower()}plants")
                spec = next(plants.lawns())
                lawn = spec[1]
                rows, shapes = [], {}
                plants.group.lawn(*spec).finish(rows, shapes)
                bed = next(r for r in rows if r["id"] == f"Plant_{code}Green")
                path = bed["mesh"]
                original = shapes[path][edge.kit.SOD]
                edge.apply(code, plants.group.public, plants, rows, shapes)
                slots = shapes[path]
                self.assertCountEqual(
                    [(id(p), id(uv)) for p, uv, _ in original],
                    [(id(p), id(uv)) for k, faces in slots.items()
                     if k != edge.kit.SOIL for p, uv, _ in faces],
                )
                raw = np.array([p for p, _, _ in slots[edge.PRIVET]])[:, :, :2]
                xy = (raw + bed["xyz_cm"][:2]) / [100, -100]
                turf = sh.union_all(sh.polygons(xy @ edge.public.GRID.T))
                if code == "HS":
                    # The campus extends past the commons outline in places.
                    # Every lawn crossing that line must stay in one finish.
                    self.assertTrue(sh.contains_xy(turf, -1294, 456))
                    self.assertTrue(sh.contains_xy(turf, -1286, 592))
                    self.assertLess(turf.bounds[2], -1000)  # Keep fields clear.
                    for part in sh.get_parts(lawn):
                        overlap = turf.intersection(part).area
                        self.assertLess(min(overlap, part.area - overlap), 1e-5)
                elif code == "HU":
                    buckner = next(
                        p for p in sh.get_parts(lawn) if sh.contains_xy(p, -1845, -33)
                    )
                    self.assertLess((turf ^ buckner).area, 1e-5)
                else:
                    self.assertLess((turf ^ lawn).area, 1e-5)

    def test_gilmore_lawns_stop_at_the_woods_and_match_two_grass_patches(self):
        plants = import_module(edge.__package__ + ".japlants")
        rows = list(plants.placements())
        shapes = plants.geometry().copy()
        bed = next(r for r in rows if r["id"] == "Plant_JAGreen")
        path = bed["mesh"]
        original = shapes[path][edge.kit.SOD]
        edge.apply("JA", plants.group.public, plants, rows, shapes)
        slots = shapes[path]
        page = "/Game/RegionalGround/MI_Ground_C313"
        self.assertEqual(set(slots), {edge.PRIVET, page})
        self.assertCountEqual(map(id, original), map(id, slots[edge.PRIVET] + slots[page]))

        lawn = next(plants.lawns())[1]
        parts = sh.get_parts(lawn)
        deck = next(p for p in parts if sh.contains_xy(p, -2443, 370.8))
        self.assertIsNone(edge._grass_page(sh.transform(deck, lambda xy: xy @ edge.public.GRID)))
        grass = sh.union_all([
            next(p for p in parts if sh.contains_xy(p, u, v))
            for u, v in [(-2336.4, 491.2), (-2405.5, 388.1)]
        ])
        for material, expected in ((page, grass), (edge.PRIVET, lawn - grass)):
            raw = np.array([p for p, _, _ in slots[material]])[:, :, :2]
            xy = (raw + bed["xyz_cm"][:2]) / [100, -100]
            actual = sh.union_all(sh.polygons(xy @ edge.public.GRID.T))
            self.assertLess((actual ^ expected).area, 1e-5)

    def test_greenbrier_patch_preserves_all_original_triangles_and_uvs(self):
        plants = import_module(edge.__package__ + ".jdplants")
        rows = list(plants.placements())
        shapes = plants.geometry().copy()
        path = next(r["mesh"] for r in rows if r["id"] == "Plant_JDGreen")
        original = shapes[path][edge.kit.SOD]
        edge.apply("JD", plants.group.public, plants, rows, shapes)
        turf = shapes[path][edge.PRIVET]
        rest = shapes[path][palette]
        self.assertCountEqual(
            [(id(p), id(uv)) for p, uv, _ in original],
            [(id(p), id(uv)) for p, uv, _ in turf + rest],
        )
        lawn = next(plants.lawns())[1]
        wing = next(p for p in sh.get_parts(lawn) if sh.contains_xy(p, -2340, -508))
        raw = np.asarray([xyz for xyz, _, _ in turf])[:, :, :2] / [100, -100]
        self.assertAlmostEqual(sh.area(sh.polygons(raw)).sum(), wing.area, places=4)


if __name__ == "__main__":
    unittest.main()
