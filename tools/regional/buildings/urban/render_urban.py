"""Street and roof cameras using the same local shop studio for all three models."""

import argparse
import json
import sys
from itertools import pairwise
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from storefronts import studio
from urban import urban_sites

ROOT = urban_sites.ROLL / "Urban"
OUTPUT = ROOT / "render"
STEMS = tuple(site["address"].split()[0] for site in urban_sites.load_sites().values())


def sources():
    return [__file__, urban_sites.__file__]


def camera(data, angle, points):
    """Keep site frames and thresholds fixed. Fit the union of all model tiers."""
    site = data["site"]
    geom = site["surround"]
    grade = urban_sites.grade
    pts = [p for p in points if p[2] > -2.48]
    (lo, hi), (a, b), (zmin, zmax) = [(min(axis), max(axis)) for axis in zip(*pts)]
    h, z = max(zmax - zmin, 5), zmax
    w, d = hi - lo, b - a
    center = (hi + lo) * 0.5
    aspect = 1.34
    if angle == "roof":
        rear = geom["roof"] == "rear"
        sign = -1 if geom["left"] == "side" and d > w or geom["focus"] == "shop" else 1
        forward = studio.norm([-0.811 * sign, -1 if rear else 1, -1.24])
        target = [center, (a + b) * 0.5, (zmin + z) * 0.5]
        eye = [t - p * max(h, w, d) * 2.15 for t, p in zip(target, forward)]
        aspect = 1.29
        view = studio.fit_frame(eye, forward, pts, aspect, 0.89)
    elif angle == "entry":
        needle = "/opening/" + geom["focus"] + "/"
        door = next(q for q in data["design"]["doors"] if needle in q["id"])
        pad = next(q for q in data["design"]["landings"] if q["door"] == door["id"])
        x, y, sill = door["loc"]
        sign = 1 if door["side"] == "front" else -1
        width = pad["extent"] * 0.5 + 0.65
        dx = 1.34 if sign == 1 else 1.87
        tx, ty = pad["toe"]
        loc = [x + dx, ty - sign * max(3.18, 1.61 * width)]
        eye = [*loc, grade(site, *loc) + studio.EYE]
        targets = [
            (x + i * width, y, t) for i in (-1, 1) for t in (sill, door["top"] + 0.84)
        ]
        targets.extend(
            (tx + i * width * 0.8, ty, grade(site, tx + i * width * 0.8, ty) - 0.06)
            for i in (-1, 1)
        )
        view = studio.fit_frame(eye, [x - eye[0], y - eye[1], 0], targets, 1.2, 0.872)
        aspect = 1.2
    else:
        if angle == "front":
            pos = [center, min(-max(1.46 * w, h * 1.33, 11.6), site["curb_y"] - 4)]
            aim = [center, 0]
            aspect = max(1.05, min(1.58, (w + 1.36) / (z + 0.56)))
        elif angle == "left":
            if geom["left"] == "side":
                pos = [lo - max(13, d * 0.67, h * 1.02), -max(0.39 * d, 9)]
                aim = [lo + 0.15 * w, b * 0.41]
                aspect = 1.60
            elif geom["left"] == "passage":
                pos = [lo - 3.78, -0.66 * w]
                aim = [center, 0.04 * b]
                aspect = 1.5
            else:
                pos = [lo - 0.75 * w, -max(h * 1.27, w * 1.01)]
                aim = [center, b * 0.18]
        elif geom["right"] == "rear":
            pos = [hi + max(d * 0.94, h * 1.25), b + d * 0.47]
            aim = [hi - 0.2 * w, b * 0.58]
            aspect = 1.64
        elif geom["right"] == "return":
            pos = [hi + 0.94 * d, -0.58 * d]
            aim = [center, 0.46 * b]
            aspect = 1.65
        elif geom["right"] == "court":
            pos = [hi - 2.6, -max(16, h)]
            aim = [center, b * 0.105]
            aspect = 1.47
        elif angle == "right":
            pos = [hi + 0.54 * w, -max(14, h, 0.52 * w)]
            aim = [center, b * 0.14]
            aspect = 1.57
        else:
            raise ValueError(angle)
        eye = [*pos, grade(site, *pos) + studio.EYE]
        targets = [p for p in pts if p[2] >= -0.18]
        for x in (lo, center, hi):
            for y in (a, 0.5 * b, b):
                targets.append((x, y, grade(site, x, y) - 0.06))
        view = studio.fit_frame(
            eye, [aim[0] - pos[0], aim[1] - pos[1], 0], targets, aspect, 0.875
        )
    return dict(
        **view, aspect=aspect, ground=None if angle == "roof" else grade(site, *eye[:2])
    )


def counts(dest, stem, groups):
    sizes = {}
    for name, group in groups.items():
        unique = {obj.data.name: obj.data for obj in group}
        sizes[name] = {
            "objects": len(group),
            "meshes": len(unique),
            "triangles": sum(len(o.data.loop_triangles) for o in group),
            "unique_triangles": sum(len(m.loop_triangles) for m in unique.values()),
        }
    (dest / (stem + "-counts.json")).write_text(json.dumps(sizes, indent=2))


def finishes(palette, kit):
    """Study-only colors, metric brick and skim-coated cast foundations."""
    import studio_scene as scene

    urban_sites.comparator_finishes(palette)
    for name, hexcode in {
        "ink": "202729",
        "mullion": "acaa98",
        "warm_white": "f3efe4",
        "espresso": "4b3934",
        "umber": "745344",
        "rut": "352721",
        "weathered": "538373",
        "barn_red": "994e43",
        "barn_fascia": "71392e",
        "lead": "45505e",
        "teak": "6a4332",
        "warm_wood": "916652",
        "fired": "82462e",
        "cast": "c7bfb1",
        "step_edge": "987c6b",
        "brownstone": "8a5a49",
        "clouded": "a0b3c0",
        "honey": "c9954b",
        "mulberry": "773950",
        "blue_green": "35595c",
        "deep_blue": "284570",
        "violet": "34435a",
    }.items():
        palette[name] = {"color": list(bytes.fromhex(hexcode)), "rough": 0.65}
    for prefix in ("", "d_"):
        for name, col, weight in (
            ("old_brick", (0.217, 0.083, 0.04), 0.5),
            ("toast_brick", (0.32, 0.218, 0.165), 0.36),
        ):
            key = prefix + name
            palette[key] = palette[prefix + "brick"].copy()
            scene.tint(kit.material(key, palette), col, weight)
    palette["d_cast"] = palette["cast"].copy()
    scene.matte("d_cast", (0.54, 0.493, 0.415), 0.115)
    scene.matte("cast", (0.5, 0.46, 0.394), 0.115)
    for name in (
        "weathered",
        "lead",
        "barn_red",
        "teak",
        "warm_wood",
        "espresso",
        "rut",
        "umber",
    ):
        mat = kit.material(name, palette)
        tree = mat.node_tree
        bs = tree.nodes["Principled BSDF"]
        tex = tree.nodes.new("ShaderNodeTexCoord")
        noise = tree.nodes.new("ShaderNodeTexNoise")
        tree.links.new(tex.outputs["Object"], noise.inputs["Vector"])
        noise.inputs["Scale"].default_value = 2.15
        noise.inputs["Detail"].default_value = 4.0
        ramp = tree.nodes.new("ShaderNodeValToRGB")
        for i, factor in enumerate((0.78, 1.19)):
            ramp.color_ramp.elements[i].color = (
                *[v * factor for v in mat.diffuse_color[:3]],
                1,
            )
        tree.links.new(noise.outputs["Fac"], ramp.inputs[0])
        tree.links.new(ramp.outputs[0], bs.inputs["Base Color"])
    for name in ("violet", "deep_blue", "blue_green", "mulberry", "honey", "clouded"):
        material = kit.material(name, palette)
        shader = material.node_tree.nodes["Principled BSDF"]
        shader.inputs["Roughness"].default_value = 0.21
        shader.inputs["Emission Color"].default_value = material.diffuse_color
        shader.inputs["Emission Strength"].default_value = 0.14


def street(scene, site):
    """Common context for earlier and new forms, including open undercrofts."""
    import numpy as np
    import render as r
    import studio_scene as shared

    grade = urban_sites.grade
    curb = site["curb_y"]
    outer, inner = site["walk"]
    gaps = site["walk_gaps"]
    side = site.get("side_curb")
    brick = site["walk_material"] == "SiteBrick"
    surround = site["surround"]
    side_brick = surround.get("side_finish") == "brick"
    materials = {"paving": "Concrete", "brick": "Walk brick", "grass": "turf"}
    xs = {-94, -32, -11, *site["stations"], 36, 84}
    xs.update(x for gap in gaps for x in gap)
    ys = {
        -96,
        -36,
        curb - 0.001,
        curb,
        outer,
        inner,
        *[row[0] for row in site["grade_mm"]],
        54,
        95,
    }
    if side is not None:
        xs.update([side - 0.001, side, *site["side_walk"]])
    for key in materials:
        for l, b, r1, t in surround.get(key, []):
            xs.update([l, r1])
            ys.update([b, t])
    for i in range(-8, 30):
        xs.update([i * 1.57 - 0.005, i * 1.57 + 0.005])
        ys.update([i * 1.61 - 0.005, i * 1.61 + 0.005])
    xs, ys = sorted(xs), sorted(ys)

    def material(x, y, jx, jy):
        if y < curb - 0.001 or (side and x < side - 0.001):
            return "asphalt"
        if side and x < side:
            return "Curb"
        if side and x <= site["side_walk"][0]:
            return "Curb"
        if y < inner:
            if any(a < x < b for a, b in gaps):
                return "asphalt"
            if y < outer:
                return "Curb"
            return "Walk brick" if brick else "Joint" if jx else "Concrete"
        if side and x < site["side_walk"][1] and not side_brick:
            return "Joint" if jy else "Concrete"
        for key, mat in materials.items():
            if any(l < x < r and b < y < t for l, b, r, t in surround.get(key, [])):
                return mat
        return "asphalt" if surround["ground"] == "lot" else "turf"

    pts = [[(x, y, grade(site, x, y)) for x in xs] for y in ys]
    surfaces = {}
    for i, (y, v) in enumerate(pairwise(ys)):
        for j, (x, u) in enumerate(pairwise(xs)):
            if u - x < 0.00001 or v - y < 0.00001:
                continue
            mat = material((x + u) / 2, (y + v) / 2, u - x < 0.011, v - y < 0.011)
            a, b = pts[i][j : j + 2]
            c, d = pts[i + 1][j : j + 2]
            surfaces.setdefault(mat, []).extend(((a, b, d), (d, c, a)))
    context = []
    for mat, tri in surfaces.items():
        obj = r.mesh(scene, mat + " patch", tri, mat)
        if mat == "Walk brick":
            uv = np.ascontiguousarray(
                np.asarray(tri)[:, :, :2] / (2.16, 2.4), dtype=np.float32
            )
            obj.data.uv_layers.new(name="UVMap").data.foreach_set("uv", uv.ravel())
        context.append(obj)
    return context + shared.neighbors(scene, site, site["frontage"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=ROOT / "models")
    parser.add_argument("--folder", default="frames")
    parser.add_argument(
        "--angles", nargs="+", choices=studio.ANGLES, default=studio.ANGLES
    )
    parser.add_argument("--sites", nargs="+", choices=STEMS, default=STEMS)
    parser.add_argument(
        "--models", nargs="+", choices=studio.MODELS, default=studio.MODELS
    )
    parser.add_argument("--width", type=int, default=1440)
    parser.add_argument("--samples", type=int, default=6)
    studio.render(
        parser.parse_args(sys.argv[sys.argv.index("--") + 1 :]),
        output=OUTPUT,
        study=sys.modules[__name__],
    )
