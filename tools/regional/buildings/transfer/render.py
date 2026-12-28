"""Matched M5 frames from the frozen generators, in a fresh background Blender.

Use -P tools/regional/buildings/transfer/render.py -- [--sites 123 456].
Keep every version in each model JSON even when rendering one correction.
Sites with no proposed design get only their actual earlier model.
"""

import argparse
import json
import math
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from residential import render_houses
from storefronts import studio
from transfer import seal
from urban import render_urban, urban_sites

ROOT = urban_sites.ROLL / "Transfer5"


def entrance(data):
    """Door centre, head, approach toe, width, and right vector in site metres."""
    design = data.get("design")
    if not design:
        # Phase 2 places the door in the right half of the opening atlas.
        # The earlier doorway may face a different street from the named front.
        points = {
            tuple(uv): p
            for row in data["previous"]
            for mat, xyz, uvs in data["definitions"][row["mesh"]]
            if mat.startswith("phase2_Atlas") and min(u for u, v in uvs) > 0.5
            for uv, p in zip(uvs, xyz, strict=True)
        }
        if len(points) != 4:
            return None
        left, _, right, _ = (points[k] for k in sorted(points))
        x, y = [(a + b) / 2 for a, b in zip(left[:2], right[:2])]
        axis = studio.norm([right[0] - left[0], right[1] - left[1]])
        head = max(p[2] for p in points.values())
        return [x, y, left[2]], head, [x, y], math.dist(left, right), axis
    if "entry" in design:
        route = data["approaches"]["entry"]
        shop = design["entry"]
        return (
            route["door_plane"],
            shop["head"],
            route["toe"][:2],
            shop["width"],
            (1, 0),
        )
    doors = design["doors"]
    if "approach" in design:
        stair = design["approach"]
        door = next(q for q in doors if q["kind"] == "door")
        toe = [stair["stair_x"], stair["toe_y"]]
        top = door["loc"][2] + door["height"]
        return door["loc"], top, toe, stair["right"] - stair["left"], (1, 0)
    pads = {pad["door"]: pad for pad in design["landings"]}
    focus = data["site"]["surround"].get("focus")
    candidates = [q for q in doors if q["id"] in pads]
    if focus:
        candidates = [q for q in candidates if f"/opening/{focus}/" in q["id"]]
    else:
        candidates = [q for q in candidates if q["side"] == "front"]
    if not candidates:
        raise ValueError("No matching ground door for " + data["site"]["address"])
    door = candidates[0]
    pad = pads[door["id"]]
    angle = math.radians(door["yaw"])
    return (
        door["loc"],
        door["top"],
        pad["toe"],
        pad["extent"],
        (math.cos(angle), math.sin(angle)),
    )


def walk_frame(site, position, direction, targets, aspect):
    """Back up on grade to avoid stretching the near corner with a wide lens."""
    x, y = position
    dx, dy, _ = studio.norm(direction)
    for _ in range(24):
        ground = urban_sites.grade(site, x, y)
        eye = [x, y, ground + studio.EYE]
        view = studio.fit_frame(eye, direction, targets, aspect, 0.87)
        if view["lens"] >= 28:
            return dict(**view, aspect=aspect, ground=ground)
        x, y = x - dx, y - dy
    raise ValueError("Could not frame " + site["address"])


def entry_view(data):
    site = data["site"]
    door = entrance(data)
    if not door:
        # A plain earlier mass may have no opening at all. Label the frame.
        x = site["width"] / 2
        door = [x, 0, 0], 2.4, [x, 0], 1.4, (1, 0)
        label = "front detail, no identified opening"
    else:
        label = "door"
    (x, y, z), top, (tx, ty), width, (a, b) = door
    span = max(1.58, width / 2 + 0.47)
    distance = max(4.25, 2.06 * span, 1.16 * (top - z + 0.8))
    eye = [tx + 1.37 * a + distance * b, ty + 1.37 * b - distance * a]
    targets = []
    for t in (-span, span):
        targets.extend((x + t * a, y + t * b, h) for h in (z, top + 0.8))
        p = [tx + t * a, ty + t * b]
        targets.append((*p, urban_sites.grade(site, *p) - 0.08))
    view = walk_frame(site, eye, [x - eye[0], y - eye[1], 0], targets, 1.2)
    return dict(**view, focus=label)


def camera(data, angle, points):
    if angle == "entry":
        return entry_view(data)
    site = data["site"]
    route = (data.get("design") or {}).get("approach")
    if route and site["stations"] == render_houses.house_sites.STATIONS:
        view = render_houses.camera(data, angle, points)
    else:
        surround = {"left": "corner", "right": "corner", "roof": "front", "focus": ""}
        surround.update(site["surround"])
        framed = dict(data, site=dict(site, surround=surround))
        view = render_urban.camera(framed, angle, points)
    if angle == "roof" or view["lens"] >= 28:
        return view
    targets = [p for p in points if p[2] >= -0.18]
    xs, ys, _ = zip(*points)
    for x in (min(xs), max(xs)):
        for y in (route["toe_y"] if route else min(ys), max(ys)):
            targets.append((x, y, urban_sites.grade(site, x, y) - 0.06))
    return walk_frame(
        site, view["location"][:2], view["direction"], targets, view["aspect"]
    )


class Study:
    camera = staticmethod(camera)
    counts = staticmethod(render_urban.counts)
    street = staticmethod(render_urban.street)

    def __init__(self, family):
        self.family = family

    def sources(self):
        from transfer import context

        return [
            __file__,
            context.__file__,
            *render_urban.sources(),
            *self.family.sources(),
        ]

    def finishes(self, palette, kit):
        from transfer import context

        self.family.finishes(palette, kit)
        context.comparator_finishes(palette)


def batches(args):
    """Keep the two distinct 'ink' paints in separate scenes in one process."""
    stems = args.sites or sorted(
        p.stem for p in args.input.glob("*.json") if p.stem.isdigit()
    )
    if not stems:
        raise ValueError("No model files in " + str(args.input))
    groups = {}
    for stem in stems:
        if not stem.isdigit():
            raise ValueError("Expected a street number")
        data = json.loads((args.input / (stem + ".json")).read_bytes())
        design = data.get("design")
        expected = studio.MODELS if design else ("previous",)
        available = tuple(k for k in studio.MODELS if k in data)
        if available != expected or not set(args.models or ()) <= set(available):
            raise ValueError("Incomplete or unavailable model for " + stem)
        family = render_urban if design and "volumes" in design else render_houses
        groups.setdefault((family, tuple(args.models or available)), []).append(stem)
    for (family, models), sites in groups.items():
        selected = argparse.Namespace(
            **(vars(args) | {"models": models, "sites": sites})
        )
        yield selected, Study(family)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=ROOT / "models")
    parser.add_argument("--folder", default="frames")
    parser.add_argument(
        "--angles", nargs="+", choices=studio.ANGLES, default=studio.ANGLES
    )
    parser.add_argument("--sites", nargs="+")
    parser.add_argument("--models", nargs="+", choices=studio.MODELS)
    parser.add_argument("--width", type=int, default=1280)
    parser.add_argument("--samples", type=int, default=5)
    seal.verify()
    for args, study in batches(parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])):
        studio.render(args, output=ROOT / "render", study=study)
