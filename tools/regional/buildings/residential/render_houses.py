"""Matched residential frames in a fresh Blender session. Reuse the shop studio."""

import argparse
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from residential import house_sites
from storefronts import studio

ROOT = HERE.parents[3] / "Saved/regional-rollout/Residential"
OUTPUT = ROOT / "render"
STEMS = tuple(site["address"].split()[0] for site in house_sites.load_sites().values())


def sources():
    return [__file__, house_sites.__file__]


def camera(data, angle, points):
    site = data["site"]
    w = site["frontage"]
    grade = house_sites.grade
    x0 = w / 2
    route = data["design"]["approach"]
    door = next(d for d in data["design"]["doors"] if d["kind"] == "door")
    center = door["loc"][0]
    toe = route["toe_y"]
    zmin = min(grade(site, x, toe) for x in (0, center, w))
    pts = [p for p in points if p[2] >= zmin - 0.08]
    top = max(p[2] for p in pts)
    aspect = 1.21
    if angle == "roof":
        bounds = [(min(q), max(q)) for q in zip(*pts)]
        span = max(b - a for a, b in bounds)
        # Show the exposed end when a side porch is present.
        sign = -1 if "side" in route else 1
        direction = studio.norm([-0.75 * sign, 1, -1.07])
        eye = [(a + b) / 2 - v * span * 2.3 for (a, b), v in zip(bounds, direction)]
        view = studio.fit_frame(eye, direction, pts, aspect, 0.90)
    elif angle == "entry":
        center = (center + route["stair_x"]) / 2
        delta = 1.12 if center < w * 0.6 else -1.2
        y = min(toe - 2.18, -4.22)
        x = center + delta
        eye = [x, y, grade(site, x, y) + studio.EYE]
        direction = [center - x, -0.65 - y, 0]
        span = min(1.79, w * 0.36)
        targets = [(center + s, 0, z) for s in (-span, span) for z in (0, 3.50)]
        targets += [
            (t, toe, grade(site, t, toe)) for t in (route["left"], route["right"])
        ]
        view = studio.fit_frame(eye, direction, targets, aspect, 0.85)
    else:
        y = min(-max(11.5, top * 1.29, w * 1.34), site["curb_y"] - 3)
        x = x0
        if angle == "front":
            aspect = max(0.77, min(1.22, (w + 2.25) / (top - zmin)))
        else:
            sign = 1 if angle == "right" else -1
            x = x0 + sign * max(w, 8.3)
            y = min(y * 0.75, site["curb_y"] - 1.66)
        eye = [x, y, grade(site, x, y) + studio.EYE]
        direction = [x0 - x, -y, 0]
        # Set the street datum, retaining chimneys while ignoring subterranean foundations.
        targets = [p for p in pts if p[1] > site["walk"][1] - 0.05]
        targets.extend((v, toe, grade(site, v, toe)) for v in (0, w))
        view = studio.fit_frame(eye, direction, targets, aspect, 0.89)
    return dict(
        **view,
        aspect=aspect,
        ground=None if angle == "roof" else grade(site, *view["location"][:2]),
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
    for name, hexcode in {
        "lead_blue": "596573",
        "greige": "b1a899",
        "mahogany": "69433a",
        "ink": "303936",
    }.items():
        palette[name] = {"color": list(bytes.fromhex(hexcode)), "rough": 0.72}
    for key in ("lead_blue", "greige", "mahogany", "ink", "oxblood", "trim", "pine"):
        palette[key + "_shade"] = {
            "color": [round(0.84 * q) for q in palette[key]["color"]],
            "rough": 0.73,
        }


def street(scene, site):
    """Use the same piecewise grade for paths and the adjacent pavement.

    The side approach and corner material are estimates. Leave gaps wherever
    the regional sidewalk mesh stops. No foliage obscures building features.
    """
    from itertools import pairwise

    import numpy as np
    import render as r
    import studio_scene as shared

    curb = site["curb_y"]
    outer, inner = site["walk"]
    gaps = site["walk_gaps"]
    side = site.get("side_curb")
    brick = site["walk_material"] == "SiteBrick"
    xs = {-75, -32, -11, *house_sites.STATIONS, 21, 29, 70}
    xs.update(np.arange(-8, 17, 0.27))
    xs.update(x for gap in gaps for x in gap)
    cuts = [r[0] for r in site["grade_mm"]]
    ys = {-75, -30, curb - 0.001, curb, outer, inner, *cuts, 32, 70}
    ys.update(np.arange(-10, 1, 0.30))
    if side is not None:
        xs.update([side - 0.001, side, *site["side_walk"]])
    if not brick:
        for i in range(-6, 12):
            xs.update([i * 1.57 - 0.004, i * 1.57 + 0.004])
    xs, ys = sorted(xs), sorted(ys)

    def material(x, y, joint):
        if y < curb - 0.001 or (side and x < side - 0.001):
            return "asphalt"
        if side and x < side:
            return "Curb"
        if side and site["side_walk"][0] < x < site["side_walk"][1] and y > inner:
            return "Concrete"
        if side and x <= site["side_walk"][0]:
            return "Curb"
        if y < inner:
            if any(a < x < b for a, b in gaps):
                return "asphalt"
            if y < outer:
                return "Curb"
            if joint and not brick:
                return "Joint"
            return "Walk brick" if brick else "Concrete"
        if brick and y < 0.4:
            return "Walk brick"
        return "turf"

    pts = [[(x, y, house_sites.grade(site, x, y)) for x in xs] for y in ys]
    surfaces = {}
    for i, (y, v) in enumerate(pairwise(ys)):
        for j, (x, u) in enumerate(pairwise(xs)):
            if u - x < 0.00001 or v - y < 0.00001:
                continue
            mat = material((x + u) / 2, (y + v) / 2, u - x < 0.009)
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
    return context + shared.neighbors(scene, site, site["frontage"], brick)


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
