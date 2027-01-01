"""Exercise the saved Chatham Blender export in ENZ at transfer precision."""

import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "blocks"))
from expansion import hvchatham, hvpublic
from hanover.building_check import intersections, near, np
from r17.chatham.manor import ORIGIN, A, B, c, en


def positions(mesh):
    faces = np.asarray([q for group in mesh.values() for q, _, _ in group], "<f4")
    return faces * [0.01, -0.01, 0.01]


class Chatham(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        mesh, cls.panels = hvchatham.manor()
        cls.visual = positions(mesh)
        cls.slate = positions({c.SLATE: mesh[c.SLATE]})
        cls.solid = positions(hvchatham.collision())
        print(
            f"{len(cls.visual)} visible, {len(cls.solid)} solid, {len(cls.panels)} openings"
        )

    def test_site(self):
        self.assertEqual(hvchatham.BLOCKS, {"HV": (2317827, 2324641)})
        for mesh in (self.visual, self.solid):
            self.assertTrue(np.isfinite(mesh).all())
            a, b, c = mesh.transpose(1, 0, 2)
            self.assertGreater(
                min(np.linalg.norm(np.cross(b - a, c - a), axis=1)), 1e-5
            )
            unique = {tuple(sorted(tuple(p) for p in tri)) for tri in mesh}
            self.assertEqual(len(unique), len(mesh))

    def test_reveals(self):
        self.assertEqual(len(self.panels), 77)
        self.assertEqual(sum(p.mat == "HouseDoor" for p in self.panels), 5)
        for p in self.panels:
            with self.subTest(p.indices):
                origin = np.asarray(p.pt(0, p.h * 0.411, p.depth - 0.048))
                group = near(self.visual, origin, 2.9)
                tangent = (-p.n[1], p.n[0], 0)
                jamb = intersections(group, origin, tangent)
                for side in (-1, 1):
                    self.assertAlmostEqual(
                        min(side * x for x in jamb if side * x > 0),
                        p.w / 2,
                        delta=0.001,
                    )
                head = intersections(group, origin, [0, 0, 1])
                # The timber header overlaps the return by fourteen millimetres.
                self.assertLess(min(abs(x - p.h * 0.589) for x in head), 0.001)
                axis = (*p.n, 0)
                eye = np.asarray(p.pt(0.10 * p.w, p.h * 0.411, p.depth))
                hits = intersections(group, eye, axis)
                first = max(x for x in hits if x < 0.1)
                self.assertLess(first, -0.115)
                self.assertGreater(first, -p.depth - 0.001)
                wall = intersections(self.solid, eye, axis)
                self.assertLess(np.min(np.abs(wall)), 0.001)

    def test_stairs(self):
        for p in self.panels:
            if p.mat != "HouseDoor":
                continue
            depth = {"River": 3.2, "Garden": 2.4, "Hyphen": 2.355}[p.indices[0]]
            for s in (-0.425, 0, 0.425):
                with self.subTest(p.indices, s=s):
                    point = np.array(p.pt(s, 0, p.depth + depth + 0.052))
                    grade = hvpublic.surface(point[:2])[0]
                    if p.indices[0] != "Hyphen":
                        grade += 0.02
                    top = grade
                    for d in np.arange(depth - 0.07, 0.003, -0.041):
                        q = np.array(p.pt(s, 0, p.depth + d))

                        def surface(mesh, q=q):
                            hits = intersections(mesh, q, [0, 0, 1])
                            return q[2] + max(z for z in hits if z < 0.19)

                        height = surface(self.solid)
                        self.assertLess(abs(top - height), 0.26)
                        self.assertLess(abs(surface(self.visual) - height), 0.028)
                        top = height
                    self.assertAlmostEqual(top, p.origin[2] - 0.019, delta=0.002)

    def test_exposed_backs(self):
        # Horizontal rays from inside each component must exit through a
        # correctly wound face on each side, including the garden elevation.
        def sides(mesh, point, axis, radius):
            origin = np.asarray(point)
            subset = near(mesh, origin, 1.1)
            a, b, d = subset.transpose(1, 0, 2)
            normals = np.cross(b - a, d - a)
            for sign in (-1, 1):
                direction = np.asarray(axis) * sign
                hits = intersections(subset[normals @ direction > 0], origin, direction)
                self.assertTrue(
                    np.any(abs(hits - radius) < 0.001), (point, direction, radius)
                )

        for sign in (-1, 1):
            for x, cap, depth in ((10.426, 43.154, 0.818), (21.934, 38.984, 0.55)):
                for mesh in (self.visual, self.solid):
                    sides(mesh, en(sign * x, 3.84, cap - 1.33), (B, A, 0), depth)
                for z, half in (
                    (-0.126, depth + 0.042),
                    (-0.031, depth + 0.075),
                    (0.4, 0.014),
                ):
                    sides(self.visual, en(sign * x, 3.84, cap + z), (B, A, 0), half)
            for p in self.panels:
                if p.mat != "HouseDoor" or p.indices[0] != "Hyphen":
                    continue
                for d, z, half in (
                    (0.879, 0.32, 0.024),
                    (2.227, -0.5, 0.024),
                    (0.42, 0.861, 0.027),
                    (1.60, 0.431, 0.027),
                ):
                    q = p.pt(sign * 0.842, z, p.depth + d)
                    for mesh in (self.visual, self.solid):
                        sides(mesh, q, (-p.n[1], p.n[0], 0), half)

    def test_outer_treads(self):
        for p in self.panels:
            if p.mat != "HouseDoor":
                continue
            label = p.indices[0]
            w, d = {
                "River": (3.474, 3.2),
                "Garden": (2.834, 2.4),
                "Hyphen": (0.887, 2.355),
            }[label]
            rises = []
            for t in np.linspace(-0.95, 0.95, 35):
                run = d if label == "Hyphen" else d * np.sqrt(1 - t * t)
                approach = p.pt(w * t, 0, p.depth + run + 0.05)
                floor = hvpublic.surface(approach[:2])[0] + (
                    0.02 if label != "Hyphen" else 0
                )
                toe = np.asarray(p.pt(w * t, 0, p.depth + run - 0.14))
                for mesh in (self.visual, self.solid):
                    hits = intersections(near(mesh, toe, 1.4), toe, [0, 0, 1])
                    rises.append(toe[2] + max(z for z in hits if z < -0.4) - floor)
            print(f"{p.indices} first rise {min(rises):.3f}–{max(rises):.3f} m")
            self.assertGreater(min(rises), 0.04)
            self.assertLess(max(rises), 0.24)

    def test_roofs(self):
        # Ridge and four separate stacks. Check both faces at each join.
        for x, z in (
            (0, 40.72),
            (13.5, 36.366),
            (18.4, 36.75),
            (21.98, 38.984),  # Offset from the cap's lightning rod.
            (10.48, 43.154),
        ):
            for sign in (-1, 1):
                for mesh in (self.visual, self.solid):
                    hits = intersections(
                        mesh, np.asarray(en(sign * x, 3.846)), [0, 0, 1]
                    )
                    self.assertAlmostEqual(max(hits), z, delta=0.055)
        for x in (10.9, 16.15):
            for s in (-1, 1):
                for delta in (-0.005, 0.005):
                    for y in (1.1, 3.0, 6.7):
                        hits = intersections(
                            self.visual, np.asarray(en(s * x + delta, y)), [0, 0, 1]
                        )
                        self.assertGreater(max(hits), 34.45)

    def test_survey(self):
        # Include stacks and the abrupt height change at both gables. Compare
        # to slate only, since class 6 does not distinguish roof and chimney.
        cloud = HERE.parents[3] / "Saved/phase4c/work/ept_d8_7.npy"
        if not cloud.exists():
            self.skipTest("Requires the near scenery 3DEP sample")
        samples = np.load(cloud, mmap_mode="r")
        x, y, _, category, flight = samples.T
        points = samples[
            (flight == 3)
            & (category == 6)
            & (x > 308)
            & (x < 372)
            & (y > 505)
            & (y < 576)
        ]
        u, v = ((points[:, :2] - ORIGIN) @ [[A, B], [-B, A]]).T
        for width, count, limit in ((10.8, 55, 0.07), (27.65, 139, 0.12)):
            offsets = []
            for (x, y, z, *_), s, t in zip(points, u, v, strict=True):
                if abs(s) < width and 0 < t < 7.68:
                    heights = intersections(self.slate, np.array([x, y, 0]), [0, 0, 1])
                    if len(heights):
                        offsets.append(abs(z - max(heights)))
            self.assertEqual(len(offsets), count)
            print(
                f"{count} roof returns, median {np.median(offsets):.3f} m, max {max(offsets):.3f} m"
            )
            self.assertLess(np.median(offsets), limit)


if __name__ == "__main__":
    unittest.main()
