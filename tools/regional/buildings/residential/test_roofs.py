"""Exercise the actual studies and alternate roof dimensions without Blender."""

import math
import sys
from copy import deepcopy
from pathlib import Path
from unittest import TestCase

sys.path.append(str(Path(__file__).resolve().parents[1]))
import itertools

from residential import build, house_roofs, house_sites, roof_planes
from storefronts import form


def fit(site, cfg, detail="economy"):
    f = form.Assembly(site, cfg, detail)
    house_roofs.add(f, cfg)
    return f


def rectangle(width, depth):
    return {
        "id": "fixture",
        "width": width,
        "envelope": [(0, 0), (width, 0), (width, depth), (0, depth)],
    }


def studies():
    records = build.shared.read(build.HERE / "buildings.json")
    for key, site in house_sites.load_sites().items():
        yield build.profile(site, records[key])


def geometry(f, name):
    row = f.items[f.site["id"] + "/roof/" + name]
    return f.parts[row["mesh"]]


def area(poly):
    return sum(a[0] * b[1] - a[1] * b[0] for a, b in form.edges(poly)) / 2


def covers(poly, x, y):
    return (
        sum(
            (a > y) != (b > y) and x < u + (v - u) * (y - a) / (b - a)
            for (u, a), (v, b) in form.edges(poly)
        )
        % 2
        == 1
    )


def skin(f, x, y):
    """All fitted surfaces above a point, including the return under a dormer lip."""
    for slot, pts, _ in geometry(f, "skin"):
        if not covers([p[:2] for p in pts], x, y):
            continue
        a, b, c = pts[:3]
        u, v, w = (j - i for i, j in zip(a, b))
        p, q, r = (j - i for i, j in zip(a, c))
        yield a[2] + ((w * q - r * v) * (x - a[0]) + (r * u - w * p) * (y - a[1])) / (
            u * q - v * p
        )


class HouseRoofs(TestCase):
    def test_replay_and_actual_outline(self):
        for site, cfg in studies():
            before = deepcopy((site, cfg))
            light, detailed = (fit(site, cfg, tier) for tier in ("economy", "detailed"))
            self.assertEqual(before, (site, cfg))
            self.assertEqual(light.design, detailed.design)
            self.assertEqual(geometry(light, "skin"), geometry(detailed, "skin"))
            for tag, row in light.items.items():
                if row["solid"]:
                    self.assertEqual(row, detailed.items[tag])
            self.assertGreater(
                len(geometry(detailed, "fascia")), len(geometry(light, "fascia"))
            )
            spec = cfg["roof"]
            ring, _, _ = roof_planes.layout(site["envelope"], spec)
            # Only the short projecting lips have an overlap in plan.
            lip = sum(
                0.19 * (site["width"] - 2 * spec[k]["margin"])
                for k in ("dormer", "rear_dormer")
                if k in spec
            )
            patches = geometry(light, "skin")
            self.assertAlmostEqual(
                sum(area(pts) for _, pts, _ in patches), area(ring) + lip
            )
            self.assertAlmostEqual(
                max(p[2] for _, pts, _ in patches for p in pts),
                light.design["roof"]["peak"],
            )
            for slot, pts, uv in patches:
                self.assertGreater(area(pts), 0)
                for (a, b), (p, q) in zip(form.edges(pts), form.edges(uv), strict=True):
                    if light.mat["roof"] == "slate":
                        mapped = math.hypot((q[0] - p[0]) * 2.4, (q[1] - p[1]) * 2)
                        self.assertAlmostEqual(math.dist(a, b), mapped)
            for mesh, faces in detailed.parts.items():
                if mesh.startswith("hr_"):
                    for _, pts, uv in faces:
                        self.assertEqual(len(uv), len(pts))
                        self.assertGreater(abs(area(uv)), 1e-11)

    def test_sash_recess_and_clearance_through_roof(self):
        for site, cfg in studies():
            f = fit(site, cfg)
            for spec in f.design["windows"]:
                row = f.items[spec["id"]]
                origin, yaw = row["loc"], row["yaw"]
                w, h = spec["width"], spec["height"]
                glazing = [
                    p[1]
                    for slot, pts, _ in f.parts[row["mesh"]]
                    for p in pts
                    if slot in ("glass", "reflect")
                ]
                self.assertGreater(min(glazing), 0.14)
                for dx in (-0.47 * w, 0, 0.47 * w):
                    x, y, _ = form.transform((dx, 0.116, 0), origin, yaw)
                    self.assertTrue(
                        all(z <= origin[2] or z >= origin[2] + h for z in skin(f, x, y))
                    )
                tag = row["id"].split("/roof/")[1].split("/opening/")[0]
                if tag in ("dormer", "rear_dormer"):
                    continue  # These use the rectangular wall cut from the shop kit.
                faces = geometry(f, tag + "/wall")
                theta = math.radians(yaw)
                c, s = math.cos(theta), math.sin(theta)
                sections = [
                    [
                        ((x - origin[0]) * c + (y - origin[1]) * s, z - origin[2])
                        for x, y, z in pts
                    ]
                    for _, pts, _ in faces
                ]
                for x, z, closed in (
                    (0, h / 2, False),
                    (-w / 2 + 0.01, 0.03, False),
                    (w / 2 - 0.01, h - 0.03, False),
                    (0, -0.05, True),
                    (0, h + 0.05, True),
                    (w / 2 + 0.04, h / 2, True),
                ):
                    self.assertEqual(
                        any(covers(poly, x, z) for poly in sections), closed, row["id"]
                    )

    def test_change_clipped_end_without_moving_ridge_or_foot(self):
        for width, depth in ((7.4, 8), (12.6, 10.2)):
            for clip in (0.71, 1.45):
                spec = {
                    "kind": "clipped",
                    "overhang": 0.3,
                    "rise": 2.82,
                    "clip_depth": clip,
                    "clip_drop": 1.4,
                }
                f = fit(rectangle(width, depth), {"eave": 2.7, "roof": spec})
                y = depth / 2
                self.assertAlmostEqual(
                    max(skin(f, -0.3 + clip / 2, y)), 2.7 + 2.82 - 0.7
                )
                self.assertAlmostEqual(max(skin(f, width * 0.6, y)), 2.7 + 2.82)
                self.assertAlmostEqual(
                    max(skin(f, width + 0.3 - clip / 2, y)), 2.7 + 2.82 - 0.7
                )
        with self.assertRaisesRegex(ValueError, "Clipped"):
            fit(rectangle(6, 8), {"eave": 2.7, "roof": dict(spec, clip_depth=4)})

    def test_gambrel_with_independent_front_and_rear_bands(self):
        for width in (7.8, 12.4):
            spec = {
                "kind": "gambrel",
                "overhang": 0.32,
                "rise": 4.62,
                "ridge": 4.37,
                "flush": ["rear"],
                "break_run": 1.85,
                "break_rise": 3.17,
                "rear_break_rise": 3.78,
                "kick_run": 0.6,
                "kick_rise": 0.6,
            }
            windows = {
                "centers": [2, width - 2],
                "width": 0.82,
                "height": 1.27,
                "sill": 0.8,
                "pattern": "six_over_one",
            }
            spec["dormer"] = {"margin": 0.56, "setback": 0.28, "windows": windows}
            spec["rear_dormer"] = {
                "margin": 0.92,
                "setback": 0.60,
                "windows": dict(windows, centers=[width / 2]),
            }
            f = fit(rectangle(width, 7.93), {"eave": 2.95, "roof": spec})
            self.assertEqual(
                [s["side"] for s in f.design["windows"]], ["front", "front", "rear"]
            )
            for y in (1.53, 7.93 - 1.85):
                z = [max(skin(f, 2.1, y + d)) for d in (-0.21, 0.0, 0.21)]
                self.assertAlmostEqual(z[0] + z[2], z[1] * 2)
        with self.assertRaisesRegex(ValueError, "Gambrel break"):
            fit(rectangle(width, 7.93), {"eave": 2.95, "roof": dict(spec, break_run=5)})

    def test_side_cheek_does_not_reappear_through_crossing_hip(self):
        for site, cfg in studies():
            if not cfg["roof"].get("dormers"):
                continue
            f = fit(site, cfg)
            for j, (side, *_) in enumerate(cfg["roof"]["dormers"]):
                axis = 1 if side == "front" else 0
                for k in (1, 2):
                    faces = geometry(f, f"dormer/{j}/{k}/wall")
                    spans = sorted(
                        (min(p[axis] for p in points), max(p[axis] for p in points))
                        for _, points, _ in faces
                    )
                    for (_, b), (a, _) in itertools.pairwise(spans):
                        self.assertAlmostEqual(b, a)

    def test_chimney_corners_and_party_edges(self):
        site = rectangle(4.5, 13)
        roof = {
            "kind": "gable",
            "rise": 3.2,
            "ridge": 3.3,
            "overhang": 0.25,
            "party": True,
            "shed_start": 6.5,
            "shed_rise": 0.6,
        }
        f = fit(site, {"roof": roof, "eave": 6})
        self.assertAlmostEqual(max(skin(f, 2, 6.5)), 6 + roof_planes.SEAT + 0.6)
        for _, pts, _ in geometry(f, "fascia"):
            self.assertTrue(all(0 <= x <= 4.5 for x, _, _ in pts))
        roof["chimneys"] = [[4.35, 3.2, 0.56, 0.83, 10.75]]
        with self.assertRaisesRegex(ValueError, "Chimney misses actual roof"):
            fit(site, {"roof": roof, "eave": 6})
