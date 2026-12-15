"""Small, offline B2 preflight. Run before a full build."""
from collections import defaultdict
from unittest import TestCase, main
from unittest.mock import patch

import greybox as gb
from greybox import np, sh
import bridges
import geo_b2


def crossing(angle=90, half=8.7, fixed=None, extra=None):
    t = np.radians(angle)
    run = np.array([np.cos(t), np.sin(t)]) * 200
    line = sh.LineString([(-150, 0), (150, 0)])
    lower = sh.LineString([-run, run])
    river = sh.LineString([(0, 300), (100, 300)])
    corridors = {"upper": (line, line.buffer(10), 10),
                 "rail": (lower, lower.buffer(half), half),
                 "river": (river, river.buffer(8), 8)}
    if extra is not None:
        corridors["other"] = (line, extra, 2)
    decks = [dict(id=k, poly=p, line=g, ss=[0., g.length], grade=k == "upper",
                  tri=np.array([[(x,y,8.) for x,y in t] for t in gb.tri_poly(p)]))
             for k, (g, p, w) in corridors.items() if k in ("upper", "river")]
    cross = [dict(upper="upper", lower="rail", xy=[0., 0.], why="class-17")]
    nbi = [dict(id="001234567", feature="Rappahannock", facility="road", geom=river.centroid,
                length_m=100., main=4, appr=0)]
    meshes = defaultdict(list)
    with patch.object(gb, "DECK_POLYS", decks), patch.object(bridges, "nbi_structures", return_value=nbi), \
            patch.object(gb, "deck_surface_z", lambda r, xy: np.full(len(xy), 8.)), \
            patch.object(gb, "surface_z", lambda xy: np.zeros(len(xy))):
        result = gb.piers(meshes, {"+00_+00", "-01_+00"}, cross * 2, corridors,
                          fixed if fixed is not None else sh.GeometryCollection())
    feet = {}
    for ms in meshes.values():
        for m in ms:
            for obj in m.objects:
                s = obj["face_start"]
                v = np.array(m.v)[np.array(m.f[s:s + obj["face_count"]])]
                feet[obj["id"]] = sh.MultiPoint(v.reshape(-1, 3)[:, :2]).convex_hull
    return result, feet, corridors["rail"][1]


class Preflight(TestCase):
    def test_parapet(self):
        xy = np.array([[0., 1.], [2., 3.]])
        decks = {(0., 1.): 16.7, (2., 3.): 16.9}
        seen = set()
        self.assertIsNone(gb.parapet_edge(decks, xy, [.35, .36], seen))
        self.assertIsNone(gb.parapet_edge(decks, xy, [16.7, 9.], seen))
        z = gb.parapet_edge(decks, xy, [16.7003, 16.8999], seen)
        np.testing.assert_array_equal(z, [16.7, 16.9])
        self.assertIsNone(gb.parapet_edge(decks, xy[::-1], z[::-1], seen))

    def test_skew(self):
        for angle, half in [(90, 8.7), (45, 6.5), (15, 4.5)]:
            r, f, low = crossing(angle, half)
            self.assertEqual(r["piers"], 5)
            self.assertEqual(len(f), 5)
            self.assertGreater(min(g.distance(low) for g in f.values()), 1)
            self.assertEqual(geo_b2.pier_summary(r), [("upper", "grade", 2), ("river", "234567", 4, 25., 100., 3)])

    def test_skip(self):
        r, f, _ = crossing(0)
        self.assertEqual(r["piers"], 3)
        r, f, _ = crossing(fixed=sh.box(9, 6, 13, 10), extra=sh.box(48, 303, 51, 308))
        self.assertEqual(r["piers"], 3)
        self.assertEqual(len(f), 3)

    def test_deck_fit(self):
        rec = dict(tri=np.array([[[0, 0, 4], [10, 0, 4], [10, 10, 6]],
                                 [[0, 0, 4], [10, 10, 6], [0, 10, 4]]], float))
        ring = gb.pier_head(rec, np.array([[1., 3.], [9., 3.], [9., 7.], [1., 7.]]))
        self.assertEqual(len(ring), 6)
        np.testing.assert_allclose(ring[:, 2], 4 + .2 * np.minimum(ring[:, 0], ring[:, 1]))

    def test_buffer_and_stream(self):
        poly = sh.box(0., 0., 2., 2.)
        self.assertTrue(gb.deck_margin(poly).equals_exact(poly.buffer(5), 0.))
        self.assertIs(gb.deck_margin(poly), gb.deck_margin(poly))
        long = sh.box(-890, -100, 960, 140)
        points = np.zeros((200010, 5), dtype=np.float32)
        points[:, :2] = 2000
        points[[1, 199997, 200002], :2] = [(1, 1), (-820, 3), (900, 0)]
        blds = [dict(geom=poly), dict(geom=long), dict(geom=sh.Polygon())]
        with patch.object(gb, "load_ept", return_value=(points, [])):
            full = gb.roof_heights(blds, {})
            part = gb.roof_heights(blds, {}, {"+00_+00": sh.box(0, 0, 500, 500)})
        self.assertNotIn(2, full)
        self.assertNotIn(2, part)
        for i, b in enumerate(blds[:2]):
            expected = points[sh.contains_xy(b["geom"], points[:, 0], points[:, 1])]
            np.testing.assert_array_equal(full[i], expected)
            np.testing.assert_array_equal(part[i], expected)

    def test_collision(self):
        for order in (["near", "play", "far"], ["play", "far", "near"]):
            batches = {}
            for kind in ("building", "building_provisional"):
                for z in order:
                    b = gb.building_batch(batches, "t", kind, z)
                    self.assertEqual(b.collision, z == "play")
            self.assertEqual(len({b.name for b in batches.values()}), 4)
        gb.extrude(b, gb.mass_parts(sh.box(0, 0, 1.5, 3), 2), 0, 4)
        self.assertTrue(b.f)
        old = sh.Polygon([(0, 0), (2, 0), (2, 2), (1, 1.8), (0, 2)])
        self.assertLess(old.area, 4)
        self.assertEqual(next(gb.mass_parts(old, .3)).area, 4)
        self.assertFalse(list(gb.mass_parts(sh.box(0, 0, 1, 2), .3)))

    def test_exit(self):
        edge = sh.LineString([(-100, 0), (0, 0), (80, 30)])
        corridor = sh.LineString([(-30, -10), (50, 35)])
        wide = corridor.buffer(12)
        parts = gb.exit_lines(edge, sh.Point(0, 0), ["99"], {"road:99": (corridor, wide, 12)})
        self.assertTrue(edge.intersection(wide).difference(sh.union_all(parts).buffer(.001)).is_empty)


if __name__ == "__main__":
    main()
