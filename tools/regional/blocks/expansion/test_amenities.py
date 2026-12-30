"""Check packed pool and picnic furniture against the actual preview surfaces."""

import sys
import unittest
from importlib import import_module
from itertools import combinations
from pathlib import Path

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from expansion import amenities, furnish
else:
    from . import amenities, furnish

public = amenities.public
GRID, np, sh = public.GRID, public.np, public.sh


def world(row, meshes):
    faces = meshes[row["mesh"]].values()
    vertices = np.array([p for slot in faces for p, _, _ in slot], dtype="<f4")
    return (vertices + row["xyz_cm"]) / [100, -100, 100] + [0, 0, 10]


def depths(mesh, floor):
    points = np.unique(mesh.reshape(-1, 3), axis=0)
    z = public.central._heights(floor, points[:, :2])
    return z - points[:, 2]


class Amenities(unittest.TestCase):
    def preview(self, code):
        stem = amenities.__package__ + "." + code.lower()
        site = import_module(stem + "public")
        plants = import_module(stem + "plants")
        base = site.placements() + plants.placements()
        added, _, drop = furnish.apply(code, site, plants, base)
        rows = [r for r in base if r["id"] not in drop] + added
        new, shapes, removed = amenities.apply(code, site, plants, rows)
        self.assertFalse(removed)
        self.assertEqual(len(new), len(shapes))
        self.assertEqual({r["mesh"] for r in new}, shapes.keys())
        self.assertTrue(set(shapes).isdisjoint(site.geometry() | plants.geometry()))
        for r in new:
            self.assertTrue(r["id"].startswith(f"Amenity_{code}_"))
            xyz = world(r, shapes)
            n = np.cross(xyz[:, 1] - xyz[:, 0], xyz[:, 2] - xyz[:, 0])
            self.assertTrue((np.linalg.norm(n, axis=1) > 1e-6).all())
            self.assertGreater((n * xyz.mean(1)).sum(), 0)
        return site, import_module(stem + "fronts"), rows, new, shapes

    def test_gate_and_post_bearings(self):
        site, fronts, rows, new, shapes = self.preview("JC")
        (fence,) = new
        apron = next(r for r in rows if r["id"] == "JC_Apron")
        rail = world(fence, shapes)
        depth = depths(rail, world(apron, site.geometry()))
        self.assertTrue(np.isfinite(depth).all())
        # Each capped post has four embedded corners, no floating posts.
        caps = shapes[fence["mesh"]][amenities.CAP]
        self.assertEqual((depth > 0).sum(), 4 * (len(caps) // 12))
        self.assertLess(depth.max(), 0.05)
        slabs = sh.polygons(rail[:, :, :2] @ GRID.T)
        footprint = sh.union_all(slabs[sh.area(slabs) > 1e-8])
        basin = site.DATA["pools"]["JC_Basin"]
        deck = sh.Polygon(basin["terrace"]).buffer(0.075, join_style="mitre")
        shed = sh.transform(fronts.group.site(2306390), lambda p: p @ GRID.T)
        self.assertGreater(footprint.distance(shed), 1.25)
        self.assertGreater(footprint.distance(deck), 1.25)
        bin_row = next(r for r in rows if r["id"] == "Furniture_JC_PoolWalk")
        center = np.array(bin_row["xyz_cm"][:2]) / [100, -100] @ GRID.T
        self.assertGreater(footprint.distance(sh.Point(center)), 1.5)
        door = next(p for p in fronts.panels("VGIN:2306420") if p.mat == "HouseDoor")
        axis = sh.LineString(
            (door.origin[:2] + np.outer([0.3, 13.6], door.n)) @ GRID.T
        )
        self.assertGreater(axis.distance(footprint), 0.9)
        self.assertTrue(axis.intersects(deck))
        route = axis.buffer(door.w / 2, cap_style="flat")
        paving = sh.union_all([*site.yards().values(), sh.Polygon(basin["apron"])])
        self.assertLess((route - paving).area, 1e-5)

    def test_tables_land_on_shelter_slabs(self):
        for code, owner in (("JQ", 2322066), ("JR", 2322208)):
            with self.subTest(code=code):
                _, fronts, _, tables, meshes = self.preview(code)
                self.assertEqual(len(tables), 4)
                roof = fronts.group.site(owner)
                if code == "JQ":
                    roof = roof.union(fronts.group.site(2322067))
                    roof = roof.minimum_rotated_rectangle
                building = fronts.group.build(f"VGIN:{owner}")[0]
                stone = building["/Game/MarketSquare/Exteriors_3L1/MI_3L_Stone"]
                raw = np.array([p for p, _, _ in stone], dtype="<f4")
                floor = raw / [100, -100, 100]
                areas = []
                for row in tables:
                    table = world(row, meshes)
                    depth = depths(table, floor)
                    self.assertTrue(np.isfinite(depth).all())
                    self.assertEqual((depth > 0).sum(), 8)  # Two corners per foot.
                    self.assertLess(depth.max(), 0.03)
                    footprint = sh.MultiPoint(table.reshape(-1, 3)[:, :2]).convex_hull
                    self.assertTrue(roof.buffer(-1.8).covers(footprint))
                    areas.append(footprint)
                for a, b in combinations(areas, 2):
                    self.assertGreater(a.distance(b), 2.5)

    def test_other_sites_are_unchanged(self):
        self.assertEqual(amenities.apply("JS", None, None, []), ([], {}, set()))


if __name__ == "__main__":
    unittest.main()
