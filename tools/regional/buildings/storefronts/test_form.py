"""Offline regressions for actual shop plans and independent changes to the controls."""

import copy
import json
import math
from collections import Counter
from itertools import pairwise, product
from unittest import TestCase

if __package__:
    from . import build, form, sites
else:
    import build
    import form
    import sites


def samples():
    """Parameter exercises, separate from the curated review choices."""
    plans = sites.load_sites()
    yield (
        plans["VGIN:2317560"],
        {
            "upper": [
                {
                    "centers": [2.05, 5.05],
                    "width": 0.91,
                    "height": 1.48,
                    "sill": 0.64,
                    "shutters": True,
                    "pattern": "six_over_one",
                }
            ],
            "side": {
                "left": [2.4, 6.6],
                "right": [
                    2.4,
                    5.5,
                    {"center": 8.6, "pattern": "six", "width": 0.95, "height": 0.78, "sill": 1.31},
                ],
            },
            "side_trim": True,
            "display": {
                "head": 2.86,
                "base": 0.56,
                "panes": 1,
                "transom": True,
                "span_entry": True,
                "transom_pitch": 0.205,
                "rail": 2.43,
                "backing": 1.03,
                "brick_base": True,
            },
            "entry": {"leaves": 2, "leaf_width": 0.794, "door_height": 2.20, "transom": False},
            "pier": 0.31,
            "fascia_height": 0.26,
            "cornice": {"depth": 0.30, "height": 0.33, "brackets": 0},
        },
    )
    row = {
        "centers": [1.343, 3.002, 4.661, 6.399],
        "width": 0.9,
        "height": 1.72,
        "sill": 0.63,
        "shutters": True,
        "lintel": True,
    }
    yield (
        plans["VGIN:2317293"],
        {
            "upper": [row, dict(row, height=2.04, sill=0.9)],
            "service": {"center": 0.83, "width": 1.04, "height": 2.35},
            "entry": {"center": 4.67, "width": 2.05, "depth": 1.42, "door_height": 2.3},
            "display": {"base": 0.59, "head": 3.1, "panes": 1, "transom": False},
            "pier": 0.23,
            "fascia_height": 0.55,
            "cornice": {"depth": 0.48, "height": 0.62, "brackets": 7},
            "roof": {"parapet": 0.13, "seam_pitch": 0.51},
        },
    )


def parts(model):
    return {r["id"].split("/", 1)[1]: r for r in model["placements"]}


def current_fits():
    records = build.read(sites.HERE / "buildings.json")
    for key, s in sites.load_sites().items():
        recipe, _ = build.profile(s, records[key])
        for detail in ("economy", "detailed"):
            yield s, form.build(s, recipe, detail)


def panel_contains(row, point):
    x, y, z = (v - u for u, v in zip(row["loc"], point))
    a = math.radians(row["yaw"])
    s, c = math.sin(a), math.cos(a)
    if abs(c * y - s * x) > 0.00001:
        return False
    u = (c * x + s * y) / row["scale"][0]
    v = z / row["scale"][2]
    top = {"sf_rise": u, "sf_fall": 1 - u, "wall_unit": 1}[row["mesh"]]
    return -0.00001 <= u <= 1.00001 and -0.00001 <= v <= top + 0.00001


def perimeter(faces):
    edges = Counter()
    for _, points, _ in faces:
        ring = list(map(tuple, points))
        edges.update(pairwise([*ring, ring[0]]))
    return [(a, b) for (a, b), count in edges.items() if count > edges[b, a]]


def transformed_bounds(p, defs):
    """Conservative box around all faces, including parts set to non-solid."""
    if p["mesh"] in defs:
        vertices = [v for _, pts, _ in defs[p["mesh"]] for v in pts]
    else:
        # D kit envelopes, including overhanging casings and hardware.
        bounds = {
            "wall_unit": ((0, 1), (0, 0), (0, 1)),
            "molding": ((0, 1), (0, 1), (0, 1)),
            "fitted_door": ((-0.64, 0.64), (-0.27, 0.21), (-0.066, 2.34)),
            "r9_sash": ((-0.66, 0.66), (-0.11, 0.22), (-0.07, 1.75)),
            "shutter": ((0, 0.42), (-0.077, -0.004), (0, 1.65)),
            "r9_shutter": ((0, 0.39), (-0.067, 0.004), (0, 1.65)),
        }
        vertices = product(*bounds[p["mesh"]])
    points = [form.transform(q, p["loc"], p["yaw"], p["scale"]) for q in vertices]
    return [(min(q), max(q)) for q in zip(*points)]


class ShopForms(TestCase):
    def test_closed_parts_and_complete_roof_support(self):
        for site, model in current_fits():
            panels = [p for p in model["placements"] if "wall_uv" in p]
            for key, faces in model["meshes"].items():
                if key in ("sf_rise", "sf_fall"):  # Single outward wall face like wall_unit.
                    self.assertEqual(len(faces), 1)
                elif key.startswith("sf_roof_"):
                    for p, q in perimeter(faces):
                        for t in (0.05, 0.5, 0.95):
                            sample = [a + t * (b - a) for a, b in zip(p, q)]
                            self.assertTrue(
                                any(panel_contains(r, sample) for r in panels),
                                (site["id"], key, sample),
                            )
                else:
                    self.assertFalse(perimeter(faces), key)

    def test_upper_openings_and_return_depth(self):
        for _, model in current_fits():
            panels = [p for p in model["placements"] if "wall_uv" in p]
            rows = {p["id"]: p for p in model["placements"]}
            for spec in model["design"]["windows"]:
                p = rows[spec["id"]]
                w, h = spec["width"], spec["height"]
                for x, z, covered in (
                    (0, h / 2, False),
                    (-w / 2 + 0.004, 0.1, False),
                    (w / 2 - 0.004, h - 0.10, False),
                    (0, -0.025, True),
                    (0, h + 0.025, True),
                    (-w / 2 - 0.02, h / 2, True),
                    (w / 2 + 0.02, h / 2, True),
                ):
                    pt = form.transform((x, 0, z), p["loc"], p["yaw"])
                    self.assertEqual(any(panel_contains(r, pt) for r in panels), covered, (p["id"], pt))
                if p["mesh"] == "r9_sash":
                    continue  # Existing kit returns are exercised in R11.
                faces = model["meshes"][p["mesh"]]
                for side in (-1, 1):
                    at_edge = [
                        v
                        for mat, pts, _ in faces
                        for v in pts
                        if mat == "trim" and abs(v[0] * p["scale"][0] - w / 2 * side) < 1e-5
                    ]
                    self.assertLessEqual(min(v[1] for v in at_edge), 0)
                    self.assertGreaterEqual(max(v[1] for v in at_edge), 0.19)
                self.assertGreater(
                    min(v[1] for m, pts, _ in faces if m in ("glass", "reflect") for v in pts), 0.14
                )

    def test_clear_walk_to_each_door(self):
        for s, model in current_fits():
            e, aux = (model["design"][k] for k in ("entry", "service"))
            routes = [(e["center"], e["leaf_width"] * e["leaves"], e["depth"] + 0.01)]
            if aux:
                routes.append((aux["center"], aux["width"] * 0.83, -0.001))
            boxes = {p["id"]: transformed_bounds(p, model["meshes"]) for p in model["placements"]}
            for center, width, d in routes:
                corridor = (
                    (center - width / 2 + 0.005, center + width / 2 - 0.005),
                    (s["curb_y"], d),
                    (0.08, 1.98),
                )
                for key, box in boxes.items():
                    if key.endswith("/service/door") and d < 0:
                        continue
                    self.assertFalse(all(a < v and u < b for (a, b), (u, v) in zip(box, corridor)), key)

    def test_soffit_butts_against_front_band(self):
        # Clear glazing by itself missed a dark stripe: an overlapping rail
        # bottom and soffit bottom were both visible from under the entrance.
        for _, model in current_fits():
            rows = parts(model)
            start = rows["shop/soffit"]
            rail = rows.get("shop/band/rail", rows["shop/fascia"])
            self.assertAlmostEqual(start["loc"][1], rail["loc"][1] + rail["scale"][1])
            self.assertAlmostEqual(start["loc"][2], rail["loc"][2])
            self.assertAlmostEqual(start["loc"][0], model["design"]["entry"]["left"])
            self.assertAlmostEqual(
                start["loc"][0] + start["scale"][0], model["design"]["entry"]["right"]
            )
            bed, frieze = rows["crown/bed"], rows["crown/frieze"]
            self.assertAlmostEqual(bed["loc"][2] + bed["scale"][2], frieze["loc"][2], places=5)

    def test_no_second_recess_or_side_windows_in_party_walls(self):
        (a, c), (b, w) = samples()
        c["entry"]["depth"] = 1.54
        with self.assertRaisesRegex(ValueError, "mapped depth"):
            form.build(a, c)
        w["side"] = {"left": [2.1]}
        with self.assertRaisesRegex(ValueError, "party wall"):
            form.build(b, w)

    def test_independent_edits_and_identifier_reuse(self):
        (a, c), (b, w) = samples()
        result = form.build(a, c)
        # Replaying the same entrance family on an unrelated key changes IDs only.
        other = form.build(dict(a, id="independent"), c)
        self.assertEqual(result["meshes"], other["meshes"])
        self.assertEqual(list(parts(result)), list(parts(other)))
        w["entry"].update(leaves=2, leaf_width=0.82, center=4.57, depth=1.27)
        w["finishes"] = {"left": "brick", "right": "limewash", "front": "brick", "rear": "brick"}
        variant = form.build(b, w)
        self.assertEqual(result["meshes"]["sf_leaf"], variant["meshes"]["sf_leaf"])
        self.assertAlmostEqual(parts(variant)["shop/entry/leaf/1"]["loc"][1], 1.365)
        self.assertEqual(parts(variant)["floor/0/right/1/panel"]["overrides"]["cream"], "d_limewash")
        self.assertNotIn("shop/band/transom", parts(variant))
        self.assertIn("shop/entry/transom", parts(variant))
        self.assertIn("shop/band/transom", parts(result))
        self.assertNotIn("shop/entry/transom", parts(result))

    def test_replay(self):
        for site, profile in samples():
            before = copy.deepcopy((site, profile))
            cheap, rich = [form.build(site, profile, d) for d in ("economy", "detailed")]
            self.assertEqual(before, (site, profile))
            self.assertEqual(cheap["design"], rich["design"])
            self.assertLess(len(cheap["placements"]), len(rich["placements"]))
            for model in (cheap, rich):
                json.dumps(model, allow_nan=False)
                rows = parts(model)
                self.assertEqual(len(rows), len(model["placements"]))
                self.assertEqual(
                    set(model["meshes"]),
                    {p["mesh"] for p in rows.values() if p["mesh"].startswith("sf_")},
                )
                self.assertTrue(all(r["site"] == site["id"] for r in rows.values()))
                for tag, row in rows.items():
                    if tag in parts(cheap) and row["solid"]:
                        self.assertEqual(row, parts(cheap)[tag])
            self.assertEqual(cheap, form.build(site, profile))

    def test_landing_steps_and_door_recess(self):
        for site, profile in samples():
            model = form.build(site, profile, "detailed")
            rows = parts(model)
            design = model["design"]
            e = design["entry"]
            self.assertAlmostEqual(
                e["depth"], site["entry"][2] if site["entry"] else profile["entry"]["depth"]
            )
            for i in range(e["leaves"]):
                x, y, z = rows[f"shop/entry/leaf/{i}"]["loc"]
                self.assertAlmostEqual(y, e["depth"] + 0.095)
                self.assertAlmostEqual(z, 0.022)
                self.assertGreater(x, e["left"])
                self.assertLess(x + e["leaf_width"], e["right"])
            for land in design["landings"]:
                lower = next((v for v in design["steps"] if v["id"] == land["id"] + "/step"), None)
                if lower:
                    self.assertEqual(land["front"], lower["back"])
                    self.assertLessEqual(-lower["z"], 0.18)
                foot = lower or land
                for x in (land["left"], land["right"]):
                    self.assertLess(sites.grade(site, x, land["back"]), 0)
                    dz = foot["z"] - sites.grade(site, x, foot["front"])
                    self.assertTrue(0 < dz <= 0.18)
            self.assertEqual(len(design["steps"]), int("service" in profile))
