"""Offline regression checks for Blocks01. Run python -B tools/regional/blocks/building_check.py."""

import json
import math
import struct
import unittest
from collections import Counter

import buildings as b


def sample_face(tri, origin, axis):
    """Depth in metres at a point on a panel. Works with arbitrary triangle orientation."""
    # Intersect along the line through the sample and test the three edge signs.
    n = b.normal(tri)
    dot = lambda p, q: sum(i * j for i, j in zip(p, q))
    den = dot(n, axis)
    if abs(den) < 1.0e-8:
        return None
    d = dot(n, b.sub(tri[0], origin)) / den
    pos = tuple(x + d * y for x, y in zip(origin, axis))
    if all(
        dot(n, b.cross(b.sub(q, p), b.sub(pos, p))) >= -1.0e-8
        for p, q in zip(tri, tri[1:] + tri[:1])
    ):
        return d
    return None


def sample_mesh(key, panel, x, h):
    origin = panel.pt(x, h, 0)
    axis = (*panel.n, 0)
    hits = []
    for mat, faces in b.geometry()["BlockBuilding_" + str(key)].items():
        for xyz, _, _ in faces:
            tri = tuple((x * 0.01, -y * 0.01, z * 0.01) for x, y, z in xyz)
            d = sample_face(tri, origin, axis)
            if d is not None and -0.75 < d < 0.3:
                hits.append((d, mat))
    return max(hits, default=(None, None))


class Blocks(unittest.TestCase):
    def test_republished_rows(self):
        rows = json.loads(b.INDEX.read_bytes())["rows"]
        b.verify_rows(rows)
        for name in b.HIDE:
            row = rows[name]
            for field, changed in (
                ("digest", "0" * 64),
                ("triangles", row["triangles"] + 1),
                ("ids", list(reversed(row["ids"]))),
                ("pivot", [0, 0, 0]),
                ("materials", list(reversed(row["materials"]))),
            ):
                with (
                    self.subTest(name=name, field=field),
                    self.assertRaisesRegex(ValueError, "Review building face"),
                ):
                    b.verify_rows({**rows, name: {**row, field: changed}})

    def test_continuous_paint(self):
        # C1 can split a wall into many triangles at each cut. Avoid a change
        # of finish on the diagonal across a broad, continuous panel.
        for key, pairs in {
            "2317350": ((6, 18), (1484, 1485), (1614, 1615), (3509, 3510)),
            "2317360": ((1, 430), (591, 594), (1548, 1552)),
            "2317424": ((551, 556), (1207, 1208), (3317, 3318), (4321, 4322)),
        }.items():
            owner = "VGIN:" + key
            colors = b.finishes(owner, b.sources()[owner][1])
            for a, c in pairs:
                self.assertEqual(colors[a], colors[c], (owner, a, c))

    def test_originals(self):
        # sources() re-creates the exact binary payload for all three hidden actors.
        rows = b.placements()
        self.assertEqual(20, len(rows))
        self.assertEqual(set(b.HIDE), {name for name, _ in b.sources().values()})
        self.assertEqual(13, len(b.TARGETS))
        self.assertEqual({row["mesh"] for row in rows}, set(b.geometry()))
        self.assertTrue(all(row["xyz_cm"] == [0, 0, -1000] for row in rows))
        self.assertEqual(len({row["id"] for row in rows}), len(rows))
        revised = set()
        for key, (_, src) in b.sources().items():
            mesh = b.geometry()["BlockBuilding_" + key[5:]]
            expected = Counter(
                (path, struct.pack("<9f", *(q for v in tri for q in b.ue(v))))
                for _, tri, path in src
            )
            actual = Counter(
                (path, struct.pack("<9f", *(q for v in tri for q in v)))
                for path, faces in mesh.items()
                for tri, uv, _ in faces
            )
            if expected != actual:
                revised.add(key)
        self.assertEqual(revised, set(b.TARGETS) - {"VGIN:2317383"})

    def test_materials_and_shapes(self):
        inherited = []
        for key, mesh in b.geometry().items():
            seen = set()
            for mat, faces in mesh.items():
                self.assertTrue(
                    (b.ROOT / "Content" / (mat[6:] + ".uasset")).is_file(), mat
                )
                for i, (xyz, uv, colors) in enumerate(faces):
                    self.assertEqual((3, 3, 3), (len(xyz), len(uv), len(colors)))
                    self.assertTrue(
                        all(math.isfinite(k) for p in xyz + uv + colors for k in p)
                    )
                    self.assertNotIn(xyz, seen)
                    seen.add(xyz)
                    if math.hypot(*b.normal(xyz)) < 1.0e-6:
                        self.assertNotIn(i, (0, len(faces) - 1))
                        inherited.append(key)
        self.assertEqual(inherited, ["BlockBuilding_2317268"])

    def test_reveals(self):
        count = 0
        for key, (_, src) in b.sources().items():
            if key in b.TARGETS:
                panels = list(b.panels(src))
                for p in panels:
                    count += 1
                    self.assertGreater(p.depth, 0.024)
                    self.assertAlmostEqual(math.hypot(*p.n), 1.0)
                number = int(key[5:])
                cases = set(b.DISPLAYS.get(number, {}))
                self.assertLessEqual(
                    cases, {p.indices[0] for p in panels if p.mat in b.GLASS}
                )
                self.assertLessEqual(b.OPEN.get(number, set()), cases)
        self.assertEqual(604, count)
        self.assertEqual(92, len(list(b.entrances())))

    def test_display_and_service_openings(self):
        faces = b.sources()["VGIN:2317350"][1]
        selected = next(p for p in b.panels(faces) if p.indices[0] == 32)
        depth, mat = sample_mesh(2317350, selected, 0.3, 1.328)
        self.assertAlmostEqual(depth, -0.57)
        self.assertTrue(mat.endswith("_RetailDark"))
        depth, mat = sample_mesh(2317350, selected, 0.3, 2.404)
        self.assertAlmostEqual(depth, 0.0)
        self.assertTrue(mat.endswith("_RetailGlass"))
        for index, x, z in (
            (1091, -1.0, 10.16),
            (1481, 0.434, 9.516),
            (3505, 0.36, 10.124),
        ):
            p = b.plane(faces, index)
            depth, mat = sample_mesh(2317350, p, x, z - p.origin[2])
            self.assertAlmostEqual(depth, -0.16)

    def test_new_sash_depths(self):
        # Samples avoid rails and muntins. An uncut wall would read near zero.
        for p in (b.east(-11.2, 30.93, 16.56), b.east(-15.2, 66.95, 20.64)):
            depth, mat = sample_mesh(2317350, p, 0.167, 0.337)
            self.assertAlmostEqual(depth, -0.21)
            self.assertTrue(mat.endswith("_RetailDark"))
        for v in (-88.52, -84.55):
            depth, mat = sample_mesh(2317424, b.east(-10.35, v, 20.24), 0.167, 0.337)
            self.assertAlmostEqual(depth, -0.136)
            self.assertTrue(mat.endswith("_RetailDark"))
        p = b.plane(b.sources()["VGIN:2317350"][1], 3027)
        depth, mat = sample_mesh(2317350, p, 0.665 + 0.132, 16.19 - p.origin[2])
        self.assertAlmostEqual(depth, -0.16)
        self.assertTrue(mat.endswith("_RetailDark"))


if __name__ == "__main__":
    unittest.main()
