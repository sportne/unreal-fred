"""Offline export and fit regressions. Use python -B tools/regional/blocks/hanover/building_check.py."""

import math
import struct
import sys
import unittest
from collections import Counter
from functools import cache
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from hanover import buildings as b
from hanover import public

np = public.np
c = b.c


def body(key):
    return b.geometry()["BlockBuilding_" + key[5:]]


@cache
def triangles(key):
    """Read exported corners at the actual transfer precision, in ENZ metres."""
    xyz = [t for group in body(key).values() for t, _, _ in group]
    return np.asarray(xyz, dtype="<f4") * [0.01, -0.01, 0.01]


def intersections(xyz, origin, axis):
    """Signed line–triangle depths. Keep either winding when checking coverage."""
    a, x, y = xyz[:, 0], xyz[:, 1], xyz[:, 2]
    u, v = x - a, y - a
    h = np.cross(axis, v)
    dot = lambda q, r: np.einsum("ij,ij->i", q, r)
    den = dot(u, h)
    den[abs(den) < 1e-9] = np.nan
    s = origin - a
    t = np.cross(s, u)
    x, y = dot(s, h) / den, (t @ axis) / den
    return (dot(v, t) / den)[(x >= -1e-6) & (y >= -1e-6) & (x + y <= 1.000001)]


def near(xyz, origin, radius):
    return xyz[
        (
            (xyz.min(axis=1) <= origin + radius) & (xyz.max(axis=1) >= origin - radius)
        ).all(axis=1)
    ]


def ground_offset(key, p, s):
    """Ground and authored stoops both count, including the adjoining Sophia porch."""
    origin = np.array(p.pt(s, 0, p.depth + 0.08))
    layers = [public.surface(origin[:2])[0] - origin[2]]
    for k in [key, "VGIN:2317296"] if key == "VGIN:2317303" else [key]:
        xyz = near(triangles(k), origin, 0.6)
        layers.extend(intersections(xyz, origin, [0, 0, 1]))
    return -max(z for z in layers if z < 0.3)


class Hanover(unittest.TestCase):
    def test_review_fixes(self):
        # Match the original cut returns and wall corners in exported space.
        for key, face, material in (
            ("VGIN:2317271", 3424, c.LIB + "Whitewash"),
            ("VGIN:2317268", 1436, b.PORCELAIN),
            ("VGIN:2317268", 3325, b.WARM_ROOF),
            ("VGIN:2317223", 1740, c.BRICK),
            ("VGIN:2317238", 8, b.sources()["VGIN:2317238"][1][8][2]),
        ):
            tri = b.sources()[key][1][face][1]
            self.assertIn(
                tuple(map(c.ue, tri)), {xyz for xyz, _, _ in body(key)[material]}
            )
        key = "VGIN:2317238"
        for i in b.LANCETS:
            a, d, _ = b.sources()[key][1][i][1]
            delta = np.array(d) - a
            axis = np.array([delta[1], -delta[0], 0]) / np.linalg.norm(delta)
            for level in (0.57, 1.14, 1.71):
                p = np.array(a) + delta * 0.45 + [0, 0, level]
                hits = intersections(near(triangles(key), p, 0.1), p, axis)
                self.assertTrue((abs(hits - 0.021) < 0.0001).any(), (i, hits))

    def test_coowners(self):
        self.assertEqual(len(b.sources()), 43)
        self.assertEqual(len(b.TARGETS), 13)
        self.assertEqual(set(b.HIDE), {m for m, _ in b.sources().values()})
        rows = b.placements()
        self.assertEqual(len(rows), len({r["id"] for r in rows}))
        self.assertEqual(set(b.geometry()), {r["mesh"] for r in rows})
        self.assertTrue(all(r["xyz_cm"] == [0, 0, -1000] for r in rows))
        for key, (_, source) in b.sources().items():
            if key in b.TARGETS:
                continue
            if key == b.CHURCH:
                # Confirm that the still-visible child and replacement exhaust
                # the original assembly once, including displays and fitting UVs.
                from collections import defaultdict

                trim = defaultdict(list)
                c.detail(key, source, fittings=trim)
                old = c.geometry()["BlockBuilding_" + key[5:]]
                self.assertEqual(old.keys(), trim.keys() | body(key).keys())
                for mat, faces in old.items():
                    self.assertEqual(
                        Counter(faces), Counter(trim[mat] + body(key).get(mat, []))
                    )
                continue

            def packed(xyz):
                return struct.pack("<9f", *(n for p in xyz for n in p))

            self.assertEqual(
                Counter(
                    (path, packed(map(c.ue, t)), c.DEFAULT, c.PIGMENT)
                    for _, t, path in source
                ),
                Counter(
                    (path, packed(xyz), uv, pigment)
                    for path, group in body(key).items()
                    for xyz, uv, pigment in group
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

    def test_recesses(self):
        self.assertEqual(sum(len(b.panels(k)) for k in b.TARGETS), 726)
        for key in b.TARGETS:
            for p in b.panels(key):
                self.assertGreater(p.depth, 0.024, (key, p))
                self.assertAlmostEqual(math.hypot(*p.n), 1)
            owner = int(key[5:])
            matches = {p.indices[0]: p for p in b.panels(key)}
            for i in b.DISPLAYS.get(owner, {}):
                p = matches[i]
                self.assertIn(p.mat, b.GLASS)
                origin = np.array(p.pt(0.13 * p.w, 1.044, 0))
                hits = intersections(
                    near(triangles(key), origin, 0.71), origin, [*p.n, 0]
                )
                self.assertTrue((abs(hits + 0.57) < 0.0001).any(), (key, i, hits))
                self.assertFalse((abs(hits) < 0.0001).any(), (key, i, hits))

    def test_thresholds(self):
        doors = list(b.entrances())
        self.assertEqual(len(doors), 84)
        for key, p in doors:
            with self.subTest(key=key, index=p.indices[0]):
                for s in (-0.43 * p.w, 0, 0.43 * p.w):
                    dz = ground_offset(key, p, s)
                    self.assertTrue(-0.01 < dz < 0.235, (s, dz))


if __name__ == "__main__":
    unittest.main()
