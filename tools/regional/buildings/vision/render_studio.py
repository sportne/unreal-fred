"""Render matched, temporary comparison views in an empty Blender 5.2 session.

blender -b --factory-startup -t 14 --python-exit-code 1 -P <this file> --
Use --study <folder> to read its render_input.json and write its render/ folder.
Use --test for synthetic fixtures or --check to validate meshes without drawing.
With only a geometry change, --refresh-geometry redraws every view and arm
on affected sites, after checking the complete group. Rerun from scratch for
any changes to materials, lighting, frame settings or studio code.
No editable Blender or Unreal data is opened or saved.
"""

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path
from time import perf_counter

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "manhattan")]
import render as studio
from parts import Part
from layout import transform
from render_model import Draft

BASE = studio.ROLL / "Vision"
COLORS = {"red": "b35643", "white": "f3eee1", "cream": "edd9ac", "gray": "969b9d",
          "blue": "6d91ae", "green": "738b74", "tan": "c2a585", "yellow": "e3be76",
          "dark": "303b43", "neutral": "c9c6b9"}
SIDING = dict(zip(COLORS, ["burgundy", "white", "cream", "taupe", "blue", "sage",
                          "taupe", "sand", "navy", "white"]))


def pair_door(door):
    """Mirror the D door, retaining a single opening and two center handles."""
    out = Part()
    for mat, pts, uv in door:
        xs = [x for x, y, z in pts]
        if min(xs) >= .499 and mat == "trim":
            continue
        for sign in (1, -1):
            points = [(sign * (min(x, .5) - .5), y, z) for x, y, z in pts]
            if sign == -1:
                points.reverse()
            if len(set(points)) >= 3:
                out.face(mat, *points)
    return out


def surfaces(palette):
    """Use project-generated tile maps. Colors are fixed shared swatches."""
    palette["tread"] = dict(color=[203, 191, 174], rough=.91)
    for color, hex_value in COLORS.items():
        paint = dict(color=list(bytes.fromhex(hex_value)), rough=.69)
        palette["paint_" + color] = paint
        for family in ("plain", "stucco", "stone", "siding", "brick", "roof"):
            key = family + "_" + color
            if family in ("plain", "stucco"):
                palette[key] = paint
                continue
            if family == "siding":
                palette[key] = palette[SIDING[color]]
                continue
            source = "slate" if family == "roof" else "brick"
            palette[key] = palette[source]
            if (family, color) in (("brick", "red"), ("roof", "dark")):
                continue
            mat = studio.kit.material(key, palette)
            tree = mat.node_tree
            bs = tree.nodes.get("Principled BSDF")
            tex = bs.inputs["Base Color"].links[0].from_socket
            # Retain relief and course variation under paint.
            level = tree.nodes.new("ShaderNodeRGBToBW")
            tint = tree.nodes.new("ShaderNodeMixRGB")
            tint.blend_type = "MULTIPLY"
            tint.inputs[0].default_value = 1.
            target = [((v / 255 + .055) / 1.055) ** 2.4 for v in paint["color"]]
            gain = 13.5 if source == "slate" else 7.7
            tint.inputs[2].default_value = (*[v * gain for v in target], 1.)
            tree.links.new(tex, level.inputs[0])
            tree.links.new(level.outputs[0], tint.inputs[1])
            tree.links.new(tint.outputs[0], bs.inputs["Base Color"])


def ground(scene):
    """Blend the distant edge of the level plane into the common sky."""
    studio.plane(scene, 0, "apron")
    tree = bpy.data.materials["apron"].node_tree
    camera = tree.nodes.new("ShaderNodeCameraData")
    ramp = tree.nodes.new("ShaderNodeMapRange")
    ramp.inputs[1].default_value = 37
    ramp.inputs[2].default_value = 89
    ramp.interpolation_type = "SMOOTHERSTEP"
    sky = tree.nodes.new("ShaderNodeEmission")
    sky.inputs[0].default_value = (.76, .782, .753, 1)
    mix = tree.nodes.new("ShaderNodeMixShader")
    tree.links.new(camera.outputs["View Distance"], ramp.inputs[0])
    tree.links.new(ramp.outputs[0], mix.inputs[0])
    tree.links.new(tree.nodes.get("Principled BSDF").outputs[0], mix.inputs[1])
    tree.links.new(sky.outputs[0], mix.inputs[2])
    tree.links.new(mix.outputs[0], tree.nodes.get("Material Output").inputs[0])


def bake(draft, parts):
    """Bake one disposable mesh with metric UVs, including returns and rakes."""
    result = Part()

    def add(key, pts):
        key = key.removeprefix("d_")
        if key in ("trim", "paint"):
            key = "paint_" + draft.trim
        elif key in ("roof", "slate"):
            key = "roof_" + draft.covering
        a, b, c = map(Vector, pts[:3])
        normal = (b - a).cross(c - a)
        if normal.length_squared < 1e-16:
            raise ValueError(("Degenerate face", key, pts))
        normal.normalize()
        u = Vector((0, 0, 1)).cross(normal)
        if u.length_squared < .0001:
            u = Vector((1, 0, 0))
        u.normalize()
        v = normal.cross(u)
        repeat = (2.4, 1.92)
        if key.startswith("brick"):
            repeat = (2.16, 1.92)
        elif key.startswith("stone_"):
            repeat = (4.4, 3.84)
        elif key.startswith("roof_"):
            repeat = (2.4, 2.0)
        uv = [(u.dot(p) / repeat[0], v.dot(p) / repeat[1]) for p in pts]
        result.append((key, pts, uv))

    for row in draft.items.values():
        for mat, pts, _ in parts[row["mesh"]]:
            add(row["overrides"].get(mat, mat),
                [transform(p, row["loc"], row["yaw"], row["scale"]) for p in pts])
    for mat, pts in draft.faces:
        add(mat, pts)
    return result


def verify_mesh(draft, mesh):
    """Probe actual triangles at each opening, across both reveals and up to the head."""
    tree = BVHTree.FromPolygons([v.co for v in mesh.vertices], [p.vertices[:] for p in mesh.polygons])
    depths, thresholds = [], 0
    for o in draft.openings:
        x, y, z, w, h = (o[k] for k in ("x", "y", "z", "w", "h"))
        hit = tree.ray_cast((x + .287 * w, y - .003, z + h * .648), (0, 1, 0), .23)[0]
        if hit is None or not .068 <= hit.y - y <= .213:
            raise ValueError(("Unrecessed or missing insert", o, hit))
        depths.append(hit.y - y)
        for u, t, dx, dz in ((-.5 * w, .41 * h, -1, 0), (.5 * w, .41 * h, 1, 0),
                             (.235 * w, h, 0, 1)):
            origin = (x + u - dx * .043, y + .042, z + t - dz * .043)
            dist = tree.ray_cast(origin, (dx, 0, dz), .06)[3]
            if dist is None or abs(dist - .043) > .0002:
                raise ValueError(("Jamb or head gap", o, origin, dist))
        if o["type"] in ("door", "double_door") and o["tag"].startswith("front/0/"):
            underside = tree.ray_cast((x + w * .24, y - .13, z - .012), (0, 0, -1), .08)[0]
            if underside is None or abs(underside.z - draft.deck) > .0001:
                raise ValueError("Door threshold does not meet its landing")
            if draft.steps:
                for u in (-.4, 0, .4):
                    floor = tree.ray_cast((x + w * u, y - .42, z), (0, 0, -1), .14)[0]
                    if floor is None or abs(floor.z - draft.deck) > .0001:
                        raise ValueError(("Missing landing", o, floor))
            thresholds += 1
    return dict(openings=len(depths), reveal_rays=3 * len(depths),
                thresholds=thresholds, depth_range_m=[min(depths), max(depths)],
                triangles=len(mesh.loop_triangles))


def frame(scene, camera, objects, angle, width):
    """Fit the union of all arms once. A level lens keeps verticals straight."""
    xyz = []
    for obj in objects:
        vs = np.empty(3 * len(obj.data.vertices), np.float32)
        obj.data.vertices.foreach_get("co", vs)
        xyz.append(vs.reshape(-1, 3))
    xyz = np.concatenate(xyz)
    yaw = math.radians(0 if angle == "front" else 31)
    direction = np.array((math.sin(yaw), -math.cos(yaw), 0))
    along = np.array((math.cos(yaw), math.sin(yaw), 0))
    eye = 1.63 if angle == "front" else xyz[:, 2].max() * .88
    base = np.array((width / 2, 0, eye))
    v = xyz - base
    distance = v @ direction
    xp = v @ along
    lens = 54 if angle == "front" else 42
    aspect = scene.render.resolution_y / scene.render.resolution_x
    d = max(distance.max() + 1., width * .84)
    for _ in range(160):
        scale = lens / (36 * (d - distance))
        x, y = xp * scale, v[:, 2] * scale
        if np.ptp(x) < .902 and np.ptp(y) < .881 * aspect:
            break
        d *= 1.02
    else:
        raise ValueError("Camera fit failed")
    camera.location = (base + d * direction).tolist()
    camera.rotation_euler = Vector(-direction).to_track_quat("-Z", "Y").to_euler()
    camera.data.lens = lens
    camera.data.sensor_fit = "HORIZONTAL"
    camera.data.shift_x = float((x.min() + x.max()) / 2)
    camera.data.shift_y = float((y.min() + y.max()) / 2)
    return dict(location=list(camera.location), rotation=list(camera.rotation_euler), lens=lens,
                shift_x=camera.data.shift_x, shift_y=camera.data.shift_y)


def render(args):
    if not bpy.app.background or bpy.data.filepath:
        raise ValueError("Use an empty, background Blender session")
    base = args.study.resolve()
    dest = base / "render"
    studio.M = dest
    if args.test:
        from render_test import fixtures
        cases = fixtures()
        dest = dest / "test"
    else:
        cases = studio.load(base / "render_input.json")
    if args.check:
        dest = dest / "check"
    dest.mkdir(parents=True, exist_ok=True)
    scene, camera, sun = studio.setup(args.width, args.samples)
    scene.render.resolution_y = round(args.width * .75)
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.compression = 34
    scene.render.use_persistent_data = True
    sun.rotation_euler = Vector((-.68, .89, -1.13)).to_track_quat("-Z", "Y").to_euler()
    sun.data.angle = .115
    palette, _ = studio.make_kit()
    surfaces(palette)
    parts = studio.additions()
    parts["pair_door"] = pair_door(parts["fitted_door"])
    ground(scene)
    run = dict(blender=bpy.app.version_string, samples=args.samples, size=[args.width, scene.render.resolution_y],
               sun=list(sun.rotation_euler), synthetic=args.test, cases={})
    previous = {}
    if args.refresh_geometry:
        previous = studio.load(dest / "report.json")
        if any(previous[k] != run[k] for k in run if k != "cases"):
            raise ValueError("Render settings changed. Redraw the whole study.")
    for key, case in cases.items():
        study = run["cases"][key] = dict(arms={}, cameras={})
        objects = {}
        for arm, obs in case["arms"].items():
            print("Assembling", key, arm, flush=True)
            t0 = perf_counter()
            draft = Draft(case["width"], {} if obs is None else obs).build()
            g = bake(draft, parts)
            report = draft.report()
            report["mesh_hash"] = hashlib.sha256(json.dumps(g).encode()).hexdigest()
            mesh = studio.kit.mesh("Study", g, palette)
            obj = objects[arm] = bpy.data.objects.new("Building", mesh)
            scene.collection.objects.link(obj)
            report["checks"] = verify_mesh(draft, mesh)
            report["build_seconds"] = perf_counter() - t0
            report["render_seconds"] = {}
            study["arms"][arm] = report
        old = previous.get("cases", {}).get(key, {})
        prior = old.get("arms", {})
        reuse = (prior.keys() == study["arms"].keys() and all(
            v["mesh_hash"] == prior[arm]["mesh_hash"] and all(
                angle in prior[arm]["render_seconds"] and (dest / f"{key}_{arm}_{angle}.png").is_file()
                for angle in ("front", "angle"))
            for arm, v in study["arms"].items()))
        for angle in ("front", "angle"):
            study["cameras"][angle] = frame(scene, camera, objects.values(), angle, case["width"])
            if args.check:
                continue
            if reuse and study["cameras"][angle] == old["cameras"][angle]:
                for arm, entry in study["arms"].items():
                    entry["render_seconds"][angle] = prior[arm]["render_seconds"][angle]
                continue
            for arm in objects:
                for other, obj in objects.items():
                    obj.hide_render = arm != other
                scene.render.filepath = str(dest / f"{key}_{arm}_{angle}.png")
                start = perf_counter()
                bpy.ops.render.render(write_still=True)
                study["arms"][arm]["render_seconds"][angle] = perf_counter() - start
        for obj in objects.values():
            m = obj.data
            bpy.data.objects.remove(obj, do_unlink=True)
            bpy.data.meshes.remove(m)
        if not args.refresh_geometry:
            (dest / "report.json").write_text(json.dumps(run, indent=2, allow_nan=False))
    if args.refresh_geometry:
        (dest / "report.json").write_text(json.dumps(run, indent=2, allow_nan=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--study", type=Path, default=BASE,
                        help="Study folder containing render_input.json")
    parser.add_argument("--test", action="store_true")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--refresh-geometry", action="store_true")
    parser.add_argument("--samples", type=int, default=6)
    parser.add_argument("--width", type=int, default=1280)
    render(parser.parse_args(sys.argv[sys.argv.index("--") + 1:]))
