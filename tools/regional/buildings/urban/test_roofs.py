"""Roof checks on the actual study profiles and independent dimension changes."""

import json
import math
import sys
from copy import deepcopy
from pathlib import Path
from unittest import TestCase

sys.path.append(str(Path(__file__).resolve().parents[1]))
from residential.roof_planes import SEAT
from storefronts import form
from urban import urban_roofs


def studies():
    data = json.loads(Path(__file__).with_name("buildings.json").read_bytes())
    for record in data.values():
        for name, roof in record["roofs"].items():
            yield name, roof, record["finishes"]


def compile_roof(roof, detail="economy", finishes=None):
    box = roof["box"]
    f = form.Assembly(
        {"id": "host", "width": box[2] - box[0]}, {"finishes": finishes or {}}, detail
    )
    urban_roofs.add(f, "cover", box, roof["eave"], roof["shape"])
    return f


def faces(f, tag="skin"):
    return f.parts[f.items["host/cover/" + tag]["mesh"]]


def area(poly):
    return sum(a[0] * b[1] - a[1] * b[0] for a, b in form.edges(poly)) / 2


def contains(poly, p):
    x, y = p
    return (
        sum(
            (a > y) != (b > y) and x < u + (v - u) * (y - a) / (b - a)
            for (u, a), (v, b) in form.edges(poly)
        )
        % 2
        == 1
    )


def heights(f, x, y):
    """Vertical ray hits in the assembled skin. Ignore flashing and trim."""
    for _, points, _ in faces(f):
        if not contains([p[:2] for p in points], (x, y)):
            continue
        a, b, c = points[:3]
        dx, dy, dz = (q - p for p, q in zip(a, b))
        ux, uy, uz = (q - p for p, q in zip(a, c))
        yield a[2] + (
            (x - a[0]) * (dz * uy - uz * dy) + (y - a[1]) * (dx * uz - ux * dz)
        ) / (dx * uy - ux * dy)


def projected(spec):
    """Independent plan area including the lips, excluding the lantern cut."""
    x, y, r, b = spec["box"]
    if shape := spec.get("outline"):
        return area(shape)
    d = spec.get("overhang", 0)
    expected = (r - x + 2 * d) * (b - y + 2 * d)
    if "wing" in spec:
        far, near, end, _ = spec["wing"]
        expected += (far - r) * (end - near + 2 * d)
    if "bay" in spec:
        l, u, start, *_ = spec["bay"]
        expected += (u - l) * (y - d - start + 0.18)
    for rec in spec.get("dormers", []):
        count = rec.get("count", 1)
        expected += 0.18 * (
            count * rec.get("width", 0.85) + (count - 1) * rec.get("gap", 0.18) + 0.42
        )
    if "cupola" in spec:
        expected -= spec["cupola"]["width"] ** 2
    return expected


class UrbanRoofs(TestCase):
    def test_study_skins_and_replay(self):
        for name, roof, finishes in studies():
            with self.subTest(name=name):
                original = deepcopy((roof, finishes))
                low, high = (
                    compile_roof(roof, tier, finishes)
                    for tier in ("economy", "detailed")
                )
                self.assertEqual((roof, finishes), original)
                self.assertEqual(low.design, high.design)
                self.assertEqual(faces(low), faces(high))
                for key, part in low.items.items():
                    if part["solid"]:
                        other = high.items[key]
                        if "/opening/" in key:
                            # The shared sash adds glazing stops at the same cut.
                            self.assertEqual(part, dict(other, mesh=part["mesh"]))
                        else:
                            self.assertEqual(part, other)
                (spec,) = high.design["roofs"]
                self.assertAlmostEqual(
                    sum(area(pts) for _, pts, _ in faces(high)), projected(spec)
                )
                self.assertAlmostEqual(
                    max(p[2] for _, pts, _ in faces(high) for p in pts), spec["peak"]
                )
                for _, points, uv in faces(high):
                    self.assertGreater(area(points), 0)
                    if (
                        high.mat["roof"] == "slate"
                        and spec.get("finishes", {}).get("roof", "slate") == "slate"
                    ):
                        for (a, b), (p, q) in zip(
                            form.edges(points), form.edges(uv), strict=True
                        ):
                            self.assertAlmostEqual(
                                math.dist(a, b),
                                math.hypot(2.4 * (p[0] - q[0]), 2 * (p[1] - q[1])),
                            )
                for model in (low, high):
                    for mesh, shapes in model.parts.items():
                        if mesh.startswith("ur_"):
                            for _, points, uv in shapes:
                                self.assertEqual(len(points), len(uv))
                                self.assertGreater(abs(area(uv)), 1e-11, mesh)

    def test_casing_clearance_and_window_cuts(self):
        for name, roof, finishes in studies():
            f = compile_roof(roof, "detailed", finishes)
            for window in f.design["windows"]:
                w, h = window["width"], window["height"]
                origin, yaw = window["loc"], window["yaw"]
                wall = window["id"].split("host/cover/")[1].split("/row/")[0]
                c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
                polygons = [
                    [
                        ((x - origin[0]) * c + (y - origin[1]) * s, z - origin[2])
                        for x, y, z in pts
                    ]
                    for _, pts, _ in faces(f, wall + "/wall")
                ]
                for x, z, filled in [
                    (0, h / 2, False),
                    (-w / 2 + 0.02, 0.02, False),
                    (w / 2 - 0.02, h - 0.02, False),
                    (w / 2 + 0.04, h / 2, True),
                    (0, -0.05, True),
                    (0, h + 0.05, True),
                ]:
                    self.assertEqual(
                        any(contains(poly, (x, z)) for poly in polygons),
                        filled,
                        window["id"],
                    )
                for u in (-0.46 * w, 0, 0.46 * w):
                    x, y, _ = form.transform((u, 0.13, 0), origin, yaw)
                    self.assertTrue(
                        all(
                            z <= window["z"] or z >= window["top"]
                            for z in heights(f, x, y)
                        ),
                        name,
                    )

    def test_matching_valleys_in_both_orientations(self):
        plate = 6.0
        for extension in (5.5, 14.75):
            side = compile_roof(
                {
                    "box": [0, 0, 12, 24],
                    "eave": plate,
                    "shape": {
                        "kind": "gable",
                        "rise": 3 + SEAT,
                        "overhang": 0.2,
                        "wing": [12 + extension, 6, 18, 12],
                    },
                }
            )
            rear = compile_roof(
                {
                    "box": [0, 0, 12, 12 + extension],
                    "eave": plate,
                    "shape": {
                        "kind": "gable",
                        "rise": 3 + SEAT,
                        "overhang": 0.2,
                        "axis": "x",
                        "ridge": 6,
                        "rear_start": 12.2,
                        "rear_ridge": 6,
                    },
                }
            )
            for model, middle, sign in ((side, (9, 9), 1), (rear, (3, 9), -1)):
                # Beyond the junction only the original slope should remain.
                opposite = (2, 12) if model is side else (6, 2)
                (z,) = heights(model, *opposite)
                self.assertAlmostEqual(z, plate + SEAT + 3 * 2.2 / 6.2)
                for dx, dy in ((0, -0.01), (0.01, 0), (0, 0), (-0.01, 0), (0, 0.01)):
                    x, y = middle[0] + dx, middle[1] + dy
                    (z,) = heights(model, x, y)
                    self.assertAlmostEqual(
                        z, plate + SEAT + 3 * (3.2 + max(-sign * dx, sign * dy)) / 6.2
                    )
                self.assertAlmostEqual(
                    sum(area(poly) for _, poly, _ in faces(model)),
                    projected(model.design["roofs"][0]),
                )

    def test_cupola_stays_on_nave_above_real_hole(self):
        for width, sides, extension in ((2.1, 4, 25), (2.85, 8, 31)):
            spec = {
                "kind": "gable",
                "rise": 3.4,
                "overhang": 0.23,
                "ridge": 6.7,
                "wing": [extension, 7, 18, 12.8],
                "seam_pitch": 0.46,
                "cupola": {
                    "width": width,
                    "sides": sides,
                    "height": 5.6,
                    "setback": 2.8,
                    "cross": True,
                },
                "oculus": {"center": 1.42, "radius": 0.45},
            }
            f = compile_roof(
                {"box": [0, -1, 13, 22], "eave": 8.4, "shape": spec}, "detailed"
            )
            lantern = f.items["host/cover/cupola/lantern"]
            self.assertAlmostEqual(lantern["loc"][0], 6.7)
            self.assertAlmostEqual(lantern["loc"][1], 1.8)
            self.assertAlmostEqual(lantern["loc"][2], 11.8)
            self.assertFalse(list(heights(f, 6.7, 1.8)))
            self.assertTrue(list(heights(f, 6.7 + width / 2 + 0.04, 1.8)))
            for slot, pts, _ in faces(f, "cupola/seat"):
                if slot != "iron":
                    continue
                for x, y, z in pts[:2]:
                    offset = abs(x - 6.7)
                    reach = 6.7 + 0.23 if x < 6.7 else 13 - 6.7 + 0.23
                    self.assertAlmostEqual(z, 11.8 - offset * (3.4 - SEAT) / reach)
            for key, part in f.items.items():
                if "/seam/" in key or "/ridge/" in key:
                    for t in (0, 0.5, 1):
                        x, y, _ = form.transform(
                            (t, 0, 0), part["loc"], part["yaw"], part["scale"]
                        )
                        self.assertGreaterEqual(
                            max(abs(x - 6.7), abs(y - 1.8)), width / 2 - 1e-6
                        )
            wall = [
                [(p[0], p[2]) for p in pts] for _, pts, _ in faces(f, "edge/0/wall")
            ]
            self.assertFalse(any(contains(poly, (6.7, 9.82)) for poly in wall))
            self.assertTrue(any(contains(poly, (7.19, 9.82)) for poly in wall))
            (glass,) = [
                pts for slot, pts, _ in faces(f, "edge/0/oculus") if slot == "glass"
            ]
            self.assertTrue(all(y > -0.9 for _, y, _ in glass))

    def test_plant_deck_replaces_one_pitch_only(self):
        for count, bounds in [(6, [9, 2, 11, 18]), (2, [7, 6, 11, 8])]:
            spec = {
                "kind": "gable",
                "rise": 4.2,
                "plant_deck": {"box": bounds, "z": 7.23, "count": count},
            }
            roof = {"box": [0, 0, 12, 21], "eave": 7, "shape": spec}
            f = compile_roof(roof, "detailed")
            self.assertEqual(sum(k.endswith("/housing") for k in f.items), count)
            self.assertEqual(sum(k.endswith("/grille") for k in f.items), count)
            locations = [
                item["loc"] for key, item in f.items.items() if key.endswith("/housing")
            ]
            for x, y, z in locations:
                (deck,) = heights(f, x + 0.04, y + 0.04)
                self.assertAlmostEqual(deck, 7.23)
                self.assertAlmostEqual(z, deck + 0.12)
            x, y, _, _ = bounds
            self.assertGreater(max(heights(f, x - 0.01, y + 0.13)), 7.23)
            self.assertEqual(len(faces(f, "plant/lining")), 8)
            self.assertAlmostEqual(
                sum(area(poly) for _, poly, _ in faces(f)),
                projected(f.design["roofs"][0]),
            )
        for bounds in ([4, 2, 9, 15], [10, 2, 13, 17]):
            spec["plant_deck"]["box"] = bounds
            with self.assertRaises(ValueError):
                compile_roof(roof)

    def test_custom_loft_grid_and_inset_cross(self):
        spec = {
            "kind": "gable",
            "rise": 3.25,
            "loft": [
                {
                    "side": "rear",
                    "sill": 0.25,
                    "centers": [7],
                    "width": 1.51,
                    "height": 1.45,
                    "pattern": "glass",
                    "panes": 5,
                    "rows": 4,
                }
            ],
            "oculus": {
                "center": 1.52,
                "radius": 0.492,
                "cross": True,
                "glazing": "iron",
            },
            "cupola": {
                "width": 3.28,
                "height": 5.92,
                "setback": 2.545,
                "sides": 4,
                "cross": True,
            },
            "finishes": {"spire": "weathered", "louver": "zinc"},
        }
        recipe = {"box": [0, 0, 14, 24], "eave": 9.05, "shape": spec}
        for detail in ("economy", "detailed"):
            f = compile_roof(recipe, detail)
            (opening,) = f.design["windows"]
            self.assertEqual(
                (opening["kind"], opening["panes"], opening["rows"]), ("glass", 5, 4)
            )
            key = "host/cover/edge/0/oculus"
            cross = f.items[key + "/cross"]
            self.assertEqual(f.items[key]["overrides"]["glass"], "iron")
            pts = [
                form.transform(p, cross["loc"], 0, cross["scale"])
                for _, poly, _ in f.parts[cross["mesh"]]
                for p in poly
            ]
            self.assertAlmostEqual(max(y for _, y, _ in pts), 0.14)
            self.assertGreater(min(y for _, y, _ in pts), 0)
            self.assertTrue(
                all(math.hypot(x - 7, z - 10.57) < 0.492 - 0.026 for x, _, z in pts)
            )
            lantern = faces(f, "cupola/lantern")
            cap = [p[2] for slot, poly, _ in lantern if slot == "iron" for p in poly]
            self.assertAlmostEqual((max(cap) - min(cap)) * 5.92, 3.28 * 0.66)
            self.assertAlmostEqual((1 - max(cap)) * 5.92, 3.28 * 0.25)
            vents = [pts for slot, pts, _ in lantern if slot == "dark"]
            self.assertEqual(len(vents), 4)
            self.assertTrue(all(len(pts) >= 9 for pts in vents))
            blades = [
                math.dist(*poly[:2]) for slot, poly, _ in lantern if slot == "zinc"
            ]
            self.assertLess(min(blades), max(blades) * 0.9)

    def test_flush_parapet_and_local_finish(self):
        f = form.Assembly({"id": "host", "width": 9}, {}, "detailed")
        urban_roofs.add(
            f,
            "cover",
            [0, 0, 9, 12],
            7,
            {
                "kind": "flat",
                "flush": ["front"],
                "cornice": {"sides": ["front", "left", "right"]},
                "finishes": {"roof": "membrane"},
            },
        )
        urban_roofs.add(
            f,
            "back",
            [0, 12, 9, 20],
            8,
            {"kind": "gable", "rise": 2.6, "flush": ["front"]},
        )
        self.assertNotIn("host/cover/parapet/0", f.items)
        self.assertEqual(f.items["host/cover/skin"]["overrides"]["iron"], "membrane")
        self.assertEqual(f.items["host/back/skin"]["overrides"]["iron"], "iron")
        for tag in ("coping", "cornice"):
            self.assertGreaterEqual(
                min(y for _, pts, _ in faces(f, tag) for _, y, _ in pts), 0
            )

    def test_reject_unsupported_geometry(self):
        for profile in [
            {
                "kind": "flat",
                "outline": [[0, 0], [12, 0], [12, 5], [5, 5], [5, 14], [0, 14]],
                "equipment": [[8, 9, 1, 1, 1]],
            },
            {
                "kind": "gable",
                "rise": 2.5,
                "cupola": {"width": 3, "height": 5, "setback": 0.5},
            },
            {"kind": "gable", "rise": 2.5, "wing": [16, 5, 11, 4]},
            {
                "kind": "gable",
                "rise": 2.5,
                "loft": [
                    {
                        "side": "front",
                        "centers": [1, 3],
                        "width": 1,
                        "height": 1.4,
                        "sill": 0.25,
                    }
                ],
            },
            {
                "kind": "gable",
                "rise": 3.5,
                "loft": [
                    {
                        "side": "front",
                        "centers": [5, 6.13],
                        "width": 1,
                        "height": 1.4,
                        "sill": 0.25,
                    }
                ],
            },
            {"kind": "gable", "axis": "x", "rise": 2.5, "bay": [3, 7, -1, 9, 0.5]},
        ]:
            with self.subTest(profile=profile), self.assertRaises(ValueError):
                compile_roof({"box": [0, 0, 12, 14], "eave": 6, "shape": profile})
