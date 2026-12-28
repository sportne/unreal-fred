"""Matched shop comparisons in a fresh, unsaved Blender session.

From the project root, with local model JSON already prepared:
blender -b --factory-startup -t 14 --python-exit-code 1 -P tools/regional/buildings/storefronts/studio.py -- --angles front left right entry roof

Coordinates are metres from the front-left corner, +Y into the site. A
camera belongs to a *site*, never a variant. Keep the other models in the
input even when selecting a single image for a correction check.
"""

import argparse
import json
import math
import sys
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDY = HERE.parents[3] / "Saved/regional-rollout/Storefronts"
OUTPUT = STUDY / "render"
ANGLES = ("front", "left", "right", "entry", "roof")
MODELS = ("previous", "economy", "detailed")
EYE = 1.65


def norm(v):
    length = math.hypot(*v)
    return [p / length for p in v]


def fit_frame(eye, direction, points, aspect, coverage, *, favor_center=False):
    """A shifted 36 mm horizontal gate. No moving the camera off its mark."""
    forward = norm(direction)
    dx, dy, dz = forward
    rx, ry = norm((dy, -dx))
    ux, uy, uz = ry * dz, -rx * dz, rx * dy - ry * dx
    u, v = [], []
    for x, y, z in points:
        a, b, c = x - eye[0], y - eye[1], z - eye[2]
        depth = dx * a + dy * b + dz * c
        if depth < 0.1:
            raise ValueError("Framing point behind camera")
        u.append((a * rx + b * ry) / depth)
        v.append((a * ux + b * uy + c * uz) / depth)
    scale = coverage / max(max(u) - min(u), aspect * (max(v) - min(v)))
    shift = [0.5 * (min(axis) + max(axis)) * scale for axis in (u, v)]
    if favor_center:
        # Keep the camera on the shop door, shifting just enough for the
        # outermost tread of a second entrance to clear the image margin.
        shift[0] = max(
            max(u) * scale - coverage / 2, min(0, min(u) * scale + coverage / 2)
        )
    return {
        "location": list(eye),
        "direction": forward,
        "lens": 36 * scale,
        "shift": shift,
    }


def camera(site, angle, points, grade):
    """Front and roof use the actual union. The walk views focus on shop level."""
    w = site["width"]
    center = w / 2
    curb = site["curb_y"]
    if angle == "roof":
        # Across the backs, looking towards the street. Include the entire
        # inherited single-height control, even where the new roof steps down.
        pts = [p for p in points if p[2] >= -0.1]
        axes = [(min(q), max(q)) for q in zip(*pts, strict=True)]
        distance = max(28, max(b - a for a, b in axes) * 1.75)
        outward = norm([-0.67 if site["passages"] else -0.39, 1, 1.62])
        eye = [
            (a + b) / 2 + q * distance for (a, b), q in zip(axes, outward, strict=True)
        ]
        aspect = 1.13
        view = fit_frame(eye, [-q for q in outward], pts, aspect, 0.88)
    elif angle == "front":
        # Back up to street level and keep the verticals parallel. Exclude
        # the buried base from the crop and include the curb as a scale cue.
        pts = [p for p in points if p[2] >= -0.16]
        top = max(p[2] for p in pts)
        y = -max(10.8, 1.25 * top)
        eye = [center, y, grade(site, center, y) + EYE]
        toes = [(center, curb, grade(site, x, curb - 0.001)) for x in (0, w)]
        aspect = 15 / 16
        view = fit_frame(eye, [0, 1, 0], pts + toes, aspect, 0.87)
    elif angle in ("left", "right"):
        # At the outer edge of the walk, looking past the passage into
        # the shop. Bisect the angular width to include the near corner.
        passage = angle == "left" and site["passages"].get("left")
        x = -(passage or 1.12) if angle == "left" else w + 1.12
        y = curb + 0.42
        eye = [x, y, grade(site, x, y) + EYE]
        a, b = (math.atan2(end - x, -y) for end in (0, w))
        if passage:
            # A slightly wider left view reveals the upper passage windows.
            a = math.atan2(-x, 7.8 - y)
        bearing = (a + b) / 2
        aspect = 1.20
        margin = 4 if passage else 10 if y > -4 else 7
        view = {
            "location": eye,
            "direction": [math.sin(bearing), math.cos(bearing), 0],
            "lens": 18 / math.tan((b - a) / 2 + math.radians(margin)),
            "shift": [0, 0.097 if passage else 0.023 if y > -4 else 0.06],
        }
    elif angle == "entry":
        # Hold the centre of the existing entrance across versions. Frame
        # from the toe of the walk up through the transom and shop entablature.
        x, y = center + 1.23, max(-3.3, curb + 0.25)
        eye = [x, y, grade(site, x, y) + EYE]
        direction = [center - x, 0.49 - y, 0]
        pts = [
            (center + dx, -0.06, z)
            for dx in (-1.45, 1.45)
            for z in (grade(site, center + dx, -0.06), 3.39)
        ]
        # Keep both the R11 central steps and the offset service stoop.
        for a, b, z in points:
            if (abs(a - center) < 1.5 or b < -0.30) and b < 0 and z < 0.3:
                pts.append((a, b, grade(site, a, b)))
        aspect = 1.20
        view = fit_frame(eye, direction, pts, aspect, 0.88, favor_center=True)
    else:
        raise ValueError(angle)
    x, y = view["location"][:2]
    return dict(
        **view, aspect=aspect, ground=grade(site, x, y) if angle != "roof" else None
    )


def digest(value):
    return sha256(
        json.dumps(value, sort_keys=True, allow_nan=False).encode()
    ).hexdigest()


def model_hashes(data, models):
    """A correction to one custom mesh invalidates only models that use it."""
    definitions = data.get("definitions", {})
    hashes = {}
    for name in models:
        rows = data[name]
        if not rows or any(row["site"] != data["site"]["id"] for row in rows):
            raise ValueError("Missing placements or wrong building in " + name)
        used = {row["mesh"] for row in rows}
        hashes[name] = digest(
            [rows, {k: definitions[k] for k in used & definitions.keys()}]
        )
    return hashes


def current_frames(note, spec, hashes):
    """Reuse only verified images at the identical camera, lighting and grade."""
    if not note.is_file():
        return {}
    prior = json.loads(note.read_bytes())
    records = prior.pop("rendered")
    if prior != spec:
        return {}
    keep = {}
    for name, stamp in hashes.items():
        image = note.with_name(f"{note.stem}-{name}.jpg")
        row = records.get(name)
        if (
            row
            and row["input"] == stamp
            and image.is_file()
            and row["image"] == sha256(image.read_bytes()).hexdigest()
        ):
            keep[name] = row
    return keep


def render(args, *, output=OUTPUT, study=None):
    import bpy
    from mathutils import Vector

    if not bpy.app.background or bpy.data.filepath:
        raise RuntimeError("Start a fresh, empty background Blender session")
    sys.dont_write_bytecode = True
    sys.path[:0] = [str(HERE), str(HERE.parent / "manhattan")]
    import render as r
    import sites
    import studio_scene

    dest = (output / args.folder).resolve()
    if not dest.is_relative_to(output) or dest == output:
        raise ValueError("Keep frames in a subdirectory of the local review folder")
    dest.mkdir(parents=True, exist_ok=True)
    r.M = output
    scene, cam, sun = r.setup(args.width, args.samples)
    cam.data.sensor_fit = "HORIZONTAL"
    cam.data.sensor_width = 36
    studio_scene.daylight(scene, sun)
    palette, parts = r.make_kit()
    studio_scene.finishes(palette, r.kit)
    source = [__file__, studio_scene.__file__, r.__file__, r.kit.__file__]
    if study:
        study.finishes(palette, r.kit)
        source.extend(study.sources())
    source += [
        sys.modules[name].__file__ for name in ("sites", "parts9", "parts", "finishes")
    ]
    engine = sha256(b"".join(Path(s).read_bytes() for s in source)).hexdigest()
    for stem in args.sites:
        data = r.load(args.input / (stem + ".json"))
        site = data["site"]
        if site["address"].split()[0] != stem:
            raise ValueError("Wrong address for " + stem)
        definitions = data.get("definitions", {})
        if set(definitions) & parts.keys():
            raise ValueError("Custom mesh collides with stock geometry")
        local = {k: r.kit.mesh(k, g, palette) for k, g in definitions.items()}
        groups = {
            k: r.assemble(scene, data[k], palette, parts | local)
            for k in MODELS
            if k in data
        }
        if not set(args.models) <= groups.keys():
            raise ValueError("Missing requested model in " + stem)
        hashes = model_hashes(data, groups)
        context = (study.street(scene, site) if study else
                   studio_scene.street(scene, site, sites.grade))
        if study:
            study.counts(dest, stem, groups)
        scene.view_layers[0].update()
        pts = [
            tuple(obj.matrix_world @ v.co)
            for group in groups.values()
            for obj in group
            for v in obj.data.vertices
        ]
        if not pts or any(not math.isfinite(v) for p in pts for v in p):
            raise ValueError("Missing or invalid geometry")
        for angle in args.angles:
            view = (study.camera(data, angle, pts) if study else
                    camera(site, angle, pts, sites.grade))
            height = round(args.width / view["aspect"])
            scene.render.resolution_y = height
            cam.location = view["location"]
            cam.rotation_euler = (
                Vector(view["direction"]).to_track_quat("-Z", "Y").to_euler()
            )
            cam.data.lens = view["lens"]
            cam.data.shift_x, cam.data.shift_y = view["shift"]
            root = dest / f"{stem}-{angle}"
            spec = dict(
                **view,
                site=site["id"],
                angle=angle,
                width=args.width,
                height=height,
                samples=args.samples,
                seed=scene.cycles.seed,
                blender=bpy.app.version_string,
                sun=list(sun.rotation_euler),
                context=digest(site),
                renderer=engine,
            )
            note = root.with_suffix(".json")
            records = current_frames(note, spec, hashes)
            for model in args.models:
                if model in records:
                    continue
                for key, group in groups.items():
                    for obj in group:
                        obj.hide_render = key != model
                frame = dest / f"{root.name}-{model}.jpg"
                scene.render.filepath = str(frame)
                bpy.ops.render.render(write_still=True)
                records[model] = {
                    "input": hashes[model],
                    "image": sha256(frame.read_bytes()).hexdigest(),
                }
            spec["rendered"] = records
            note.write_text(json.dumps(spec, indent=2, allow_nan=False))
        for group in [context, *groups.values()]:
            for obj in group:
                bpy.data.objects.remove(obj, do_unlink=True)
        for mesh in local.values():
            bpy.data.meshes.remove(mesh)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=STUDY / "models")
    parser.add_argument("--folder", default="frames")
    parser.add_argument("--angles", nargs="+", choices=ANGLES, default=ANGLES)
    parser.add_argument(
        "--sites", nargs="+", choices=("1216", "415"), default=["1216", "415"]
    )
    parser.add_argument("--models", nargs="+", choices=MODELS, default=MODELS)
    parser.add_argument("--width", type=int, default=1440)
    parser.add_argument("--samples", type=int, default=6)
    render(parser.parse_args(sys.argv[sys.argv.index("--") + 1 :]))
