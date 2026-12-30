"""Check Charles owner fit, apertures and unchanged city batches offline."""

import math
import struct
import sys
import unittest
from collections import Counter, defaultdict
from functools import cache
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from charles import buildings as b
from charles import public
from hanover.building_check import intersections, near

c = b.c
np = public.np


def body(key):
    return b.geometry()["BlockBuilding_" + key[5:]]


@cache
def triangles(key):
    xyz = [t for group in body(key).values() for t, _, _ in group]
    return np.asarray(xyz, dtype="<f4") * [0.01, -0.01, 0.01]


def ground_offset(key, p, s):
    origin = np.array(p.pt(s, 0, p.depth + 0.08))
    layers = [public.surface(origin[:2])[0] - origin[2]]
    for k in [key, "VGIN:2317278"] if key == "VGIN:2317284" else [key]:
        xyz = near(triangles(k), origin, 0.6)
        layers.extend(intersections(xyz, origin, [0, 0, 1]))
    return -max(z for z in layers if z < 0.3)


class Charles(unittest.TestCase):
    def test_installed(self):
        self.assertEqual(len(b.TARGETS), 21)
        self.assertEqual(len(b.sources()), 50)
        self.assertEqual({m for m, _ in b.sources().values()}, set(b.HIDE))
        self.assertNotIn(b.kit.CHURCH, b.sources())
        rows = list(b.placements())
        self.assertEqual(len(rows), len({r["id"] for r in rows}))
        self.assertEqual({r["mesh"] for r in rows}, set(b.geometry()))
        self.assertTrue(all(r["xyz_cm"] == [0, 0, -1000] for r in rows))

        def pack(xyz):
            return struct.pack("<9f", *(v for p in xyz for v in p))

        for k, (_, source) in b.sources().items():
            if k in b.TARGETS:
                continue
            if k in c.TARGETS:
                trim = defaultdict(list)
                c.detail(k, source, fittings=trim)
                original = c.geometry()["BlockBuilding_" + k[5:]]
                self.assertEqual(original.keys(), trim.keys() | body(k).keys())
                for path, faces in original.items():
                    self.assertEqual(
                        Counter(faces), Counter(trim[path] + body(k).get(path, [])), k
                    )
            else:
                self.assertEqual(
                    Counter(
                        (a, pack(map(c.ue, t)), c.DEFAULT, c.PIGMENT)
                        for _, t, a in source
                    ),
                    Counter(
                        (a, pack(t), uv, rgb)
                        for a, g in body(k).items()
                        for t, uv, rgb in g
                    ),
                    k,
                )

    def test_transfer(self):
        for key in b.sources():
            seen = set()
            for path, faces in body(key).items():
                self.assertTrue(
                    (c.ROOT / "Content" / (path[6:] + ".uasset")).is_file(), path
                )
                data = np.concatenate(
                    tuple(map(np.asarray, zip(*faces))), axis=2
                ).astype("<f4")
                self.assertEqual(data.shape, (len(faces), 3, 8))
                self.assertTrue(np.isfinite(data).all())
                xyz = data[:, :, :3]
                area = np.linalg.norm(
                    np.cross(xyz[:, 1] - xyz[:, 0], xyz[:, 2] - xyz[:, 0]), axis=1
                )
                self.assertGreater(area.min(), 1e-6, (key, path))
                seen.update(frozenset(p.tobytes() for p in tri) for tri in xyz)
            self.assertEqual(len(seen), len(triangles(key)), key)

    def test_thresholds(self):
        doors = list(b.entrances())
        self.assertEqual(len(doors), 56)
        for key, p in doors:
            with self.subTest(key=key, index=p.indices[0]):
                for s in (-0.43 * p.w, 0, 0.43 * p.w):
                    off = ground_offset(key, p, s)
                    self.assertTrue(0 < off < 0.20, (s, off))

    def hits(self, key, p, x, z, d=0):
        pos = np.array(p.pt(x, z, d))
        return intersections(near(triangles(key), pos, 0.73), pos, [*p.n, 0])

    def test_glass_and_cases(self):
        self.assertEqual(sum(len(b.panels(k)) for k in b.TARGETS), 428)
        for key in b.TARGETS:
            cases = b.DISPLAYS.get(int(key[5:]), {})
            panes = {p.indices[0]: p for p in b.panels(key)}
            for p in panes.values():
                self.assertGreater(p.depth, 0.12, (key, p))
                self.assertAlmostEqual(math.hypot(*p.n), 1)
            for i in cases:
                p = panes[i]
                self.assertIn(p.mat, b.GLASS)
                hits = self.hits(key, p, p.w * 0.13, 1.044)
                self.assertTrue((abs(hits + 0.57) < 0.0001).any(), (key, i, hits))
                self.assertFalse((abs(hits) < 0.0001).any(), (key, i, hits))
        key = "VGIN:2317298"
        for i in b.TILTED:
            p = b.slanted(defaultdict(list), b.sources()[key][1], i)
            self.assertTrue(0.14 < p.slope < 0.20)
            for z in (0.3, p.h - 0.43):
                hits = self.hits(key, p, p.w * 0.12, z)
                self.assertTrue((abs(hits) < 0.0001).any(), (i, z, hits))

    def test_william_hip(self):
        hip = defaultdict(list)
        b.copper_hip(hip)
        self.assertEqual(len(hip[c.LIB + "sage"]), 7)
        self.assertEqual(len(hip[c.LIB + "Zinc"]), 82)
        self.assertNotIn(c.LIB + "Patina", hip)

    def test_review_changes(self):
        key = "VGIN:2317339"
        self.assertEqual(sum(len(g) for g, _, _ in b.COURT_DORMERS), 8)
        for centers, v, z in b.COURT_DORMERS:
            for u in centers:
                # Look out from each dormer light. Its glazing is in front
                # of the existing slope with a clear line into the court.
                pos = np.array(c.xyz(u + 0.17, v - 0.136, z + 0.52))
                axis = np.array(c.xyz(0, 1, 0))
                hits = intersections(near(triangles(key), pos, 1.1), pos, axis)
                self.assertAlmostEqual(hits.max(), 0, delta=0.0001)
                self.assertTrue(((hits < -0.38) & (hits > -0.6)).any(), (u, hits))
        for owner, (i, other) in b.WINGS.items():
            key = "VGIN:" + str(owner)
            faces = b.sources()[key][1]
            p = c.plane(faces, i)
            if owner == 2317284:
                self.assertIn(faces[i][2], body(key))
                right, corner = faces[other][1][1:]
                p.origin = tuple((x + y) / 2 for x, y in zip(right[:2], corner[:2])) + (
                    p.origin[2],
                )
            for _, pane in b.wing_panels(owner, p):
                hits = self.hits(key, pane, 0.15, 0.68)
                self.assertTrue((abs(hits) < 0.0001).any(), (pane, hits))
                self.assertFalse((abs(hits - pane.depth) < 0.0001).any(), (pane, hits))

    def test_court(self):
        key = "VGIN:2317339"
        faces = b.sources()[key][1]
        panes = [p for i in b.COURT for _, p in b.court_panels(faces, i)]
        self.assertEqual(len(panes), 52)
        for p in panes:
            hits = self.hits(key, p, 0.12, 0.68)
            self.assertTrue((abs(hits) < 0.0001).any(), (p, hits))
            self.assertFalse((abs(hits - p.depth) < 0.0001).any(), (p, hits))
            for side in (-1, 1):
                pos = np.array(p.pt(0, 0.79, 0.115))
                axis = [-p.n[1] * side, p.n[0] * side, 0]
                hits = intersections(near(triangles(key), pos, 0.66), pos, axis)
                self.assertTrue((abs(hits - p.w / 2) < 0.0001).any(), (p, hits))


if __name__ == "__main__":
    unittest.main()
