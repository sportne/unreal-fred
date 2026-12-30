"""Offline checks for expansion exteriors, in packed export precision."""

import math
import struct
import sys
import unittest
from collections import Counter
from functools import cache
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from expansion import buildings as b
from expansion import houses as h
from expansion import public
from hanover.building_check import intersections

np, c = public.np, b.c


def body(key):
    return b.geometry()["BlockBuilding_" + key[5:]]


@cache
def bounds(key):
    xyz = np.asarray(
        [tri for group in body(key).values() for tri, _, _ in group], dtype="<f4"
    ) * [0.01, -0.01, 0.01]
    return xyz, xyz.min(1), xyz.max(1)


def local(key, p, r):
    xyz, lo, hi = bounds(key)
    return xyz[((lo <= p + r) & (hi >= p - r)).all(1)]


class Expansion(unittest.TestCase):
    def test_ownership(self):
        placements = list(b.placements())
        self.assertEqual(len({p["id"] for p in placements}), len(placements))
        self.assertEqual({p["mesh"] for p in placements}, set(b.geometry()))
        self.assertEqual(
            set(b.TARGETS),
            {"VGIN:" + p["id"][9:] for p in placements if p["role"] == "exterior"},
        )
        self.assertEqual(len(b.TARGETS), sum(map(len, b.BLOCKS.values())))
        self.assertTrue(all(p["xyz_cm"] == [0, 0, -1000] for p in placements))
        for key in b.sources().keys() - b.TARGETS.keys():
            name, src = b.sources()[key]
            self.assertIn(name, b.HIDE)

            def pack(tri):
                return struct.pack("<9f", *(n for v in tri for n in v))

            self.assertEqual(
                Counter(
                    (mat, pack(map(c.ue, tri)), c.DEFAULT, c.PIGMENT)
                    for _, tri, mat in src
                ),
                Counter(
                    (mat, pack(tri), uv, rgb)
                    for mat, group in body(key).items()
                    for tri, uv, rgb in group
                ),
                key,
            )

    def test_transfer(self):
        for key in b.sources():
            seen = set()
            for path, faces in body(key).items():
                self.assertTrue(
                    (c.ROOT / "Content" / (path[6:] + ".uasset")).is_file(), path
                )
                a = np.concatenate(tuple(map(np.asarray, zip(*faces))), axis=2).astype(
                    "<f4"
                )
                self.assertEqual(a.shape, (len(faces), 3, 8))
                self.assertTrue(np.isfinite(a).all(), (key, path))
                corners = a[:, :, :3]
                areas = np.linalg.norm(
                    np.cross(
                        corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0]
                    ),
                    axis=1,
                )
                self.assertGreater(areas.min(), 1e-6, (key, path))
                seen.update(frozenset(pt.tobytes() for pt in tri) for tri in corners)
            self.assertEqual(len(seen), len(bounds(key)[0]), key)

    def test_thresholds(self):
        doors = list(b.entrances())
        self.assertEqual(
            {k for k, p in doors},
            b.TARGETS.keys() - {"VGIN:2317227", "VGIN:2317234", "VGIN:2317210"},
        )
        others = {"VGIN:2317230": "VGIN:2317227", "VGIN:2317235": "VGIN:2317234"}
        for key, p in doors:
            for x in (-0.43 * p.w, 0, 0.43 * p.w):
                pos = np.array(p.pt(x, 0, p.depth + 0.08))
                heights = [public.surface(pos[:2])[0] - pos[2]]
                if key in h.HOUSES:
                    # The stone toe covers the first 19 cm. Check the underlying
                    # grade as well as the actual step to the top of the stone.
                    self.assertTrue(-0.20 < heights[0] < 0, (key, p.indices, heights))
                for member in {key, others.get(key, key)}:
                    heights.extend(
                        intersections(local(member, pos, 0.6), pos, [0, 0, 1])
                    )
                off = -max(z for z in heights if z < 0.3)
                self.assertTrue(0 < off < 0.20, (key, p.indices, off))

    def test_apertures(self):
        for key in b.TARGETS:
            for p in b.panels(key):
                self.assertAlmostEqual(math.hypot(*p.n), 1)
                self.assertGreater(p.depth, 0.095, (key, p.indices))
                if key not in h.HOUSES:
                    continue
                with self.subTest(key=key, indices=p.indices):
                    pos = np.array(p.pt(0, 0.6, p.depth * 0.5))
                    xyz = local(key, pos, 2.8)
                    for x in (-0.37 * p.w, 0.13 * p.w, 0.37 * p.w):
                        origin = np.array(p.pt(x, 0.648, 0))
                        hits = intersections(xyz, origin, [*p.n, 0])
                        self.assertTrue((abs(hits) < 0.0001).any(), hits)
                        self.assertFalse(
                            ((hits >= p.depth - 0.0001) & (hits < 1.15)).any(), hits
                        )
                    for sign in (-1, 1):
                        hits = intersections(
                            xyz, pos, [-p.n[1] * sign, p.n[0] * sign, 0]
                        )
                        self.assertTrue((abs(hits - p.w / 2) < 0.0001).any(), hits)
                    hits = intersections(xyz, pos, [0, 0, 1])
                    self.assertTrue((abs(hits - p.h + 0.6) < 0.0001).any(), hits)

    def test_trellis(self):
        key = "VGIN:2317210"
        xy = bounds(key)[0][:, :, :2]
        frame = h.sh.union_all(h.sh.polygons(xy))
        for i in (2317197, 2317205, 2317209):
            self.assertGreater(frame.distance(h.footprint(f"VGIN:{i}")), 1.10)
        courts = h.footprint(key).interiors
        self.assertEqual(len(courts), 2)
        for ring in courts:
            center = np.array([*h.sh.Polygon(ring).centroid.coords[0], 22])
            self.assertFalse(len(intersections(bounds(key)[0], center, [0, 0, 1])))


if __name__ == "__main__":
    unittest.main()
