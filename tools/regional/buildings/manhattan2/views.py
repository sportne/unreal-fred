"""Matched offline Blender views of both pilots, plus source-inspired design studies.

From the project root, use Blender -b --factory-startup -t 14 --python-exit-code 1
-P tools/regional/buildings/manhattan2/views.py -- test front angle roof entry
"""

import argparse
import json
import sys
from hashlib import sha256
from itertools import chain
from math import cos, radians, sin
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "manhattan"))
import render as r

OUT = r.ROLL / "Manhattan2"
r.M = OUT


def overhead(scene, cam, sun, data, groups):
    """Look from the other side of the frontage and expose dormers and rear wings."""
    door = next(p for p in data["old"] if p["mesh"] == "fitted_door")
    scene.view_layers[0].update()
    angle = radians(door["yaw"])
    right = np.array([cos(angle), sin(angle), 0])
    front = np.array([sin(angle), -cos(angle), 0])
    up = np.array([0, 0, 1])
    basis = np.array([right, front, up])
    points = np.array(
        [
            o.matrix_world @ Vector(p)
            for group in groups.values()
            for o in group
            for p in o.bound_box
        ]
    )
    # An oblique opposite the street perspective exposes most upper surfaces.
    extent = points @ basis.T
    target = ((extent.max(0) + extent.min(0)) / 2) @ basis
    direction = Vector(front * 0.81 - right * 0.55 + up * 0.9).normalized()
    cam.rotation_euler = (-direction).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = 46
    cam.data.shift_y = 0
    sun.rotation_euler = (
        Vector(-front * 0.85 + right * 0.46 - up).to_track_quat("-Z", "Y").to_euler()
    )
    dist = max(np.ptp(extent, axis=0)) * 1.01
    for _ in range(55):
        cam.location = Vector(target) + direction * dist
        scene.view_layers[0].update()
        world_to_clip = (
            cam.calc_matrix_camera(
                bpy.context.evaluated_depsgraph_get(),
                x=scene.render.resolution_x,
                y=scene.render.resolution_y,
            )
            @ cam.matrix_world.inverted()
        )
        clip = (
            np.column_stack((points, np.ones(len(points)))) @ np.array(world_to_clip).T
        )
        if clip[:, 3].min() > 0:
            uv = clip[:, :2] / clip[:, 3, None]
            mid = (uv.max(0) + uv.min(0)) / 2
            if abs(mid).max() > 0.02:
                scale = dist * 18 / cam.data.lens
                target += np.array(cam.matrix_world.to_3x3()) @ np.array(
                    [mid[0] * scale, mid[1] * scale * 0.76, 0]
                )
                continue
            if abs(uv).max() < 0.926:
                break
        dist *= 1.055
    else:
        raise ValueError("Missing roof framing for " + data["id"])
    return {
        "location": list(cam.location),
        "rotation": list(cam.rotation_euler),
        "lens": cam.data.lens,
        "shift_y": 0,
        "door": door["loc"],
    }


def make(args):
    if not bpy.app.background or bpy.data.filepath:
        raise RuntimeError("Run in a fresh background Blender session")
    scene, cam, sun = r.setup(args.width, args.samples)
    palette, parts = r.make_kit()
    dest = OUT / args.folder / args.group
    dest.mkdir(parents=True, exist_ok=True)
    cases = sorted((OUT / args.group).glob("*.json"))
    if args.sites:
        cases = [p for p in cases if p.stem in args.sites]
    if not cases:
        raise ValueError("No drafts selected")
    for path in cases:
        data = r.load(path)
        roles = ["old", "new"]
        stamp = sha256(
            json.dumps([data[k] for k in roles], sort_keys=True).encode()
        ).hexdigest()
        # Reuse the control when only the proposed model has changed. Match
        # camera, terrain context, lighting and render settings independently.
        side = {
            k: sha256(
                json.dumps(
                    [data["kind"], data["plan"], data[k]], sort_keys=True
                ).encode()
            ).hexdigest()
            for k in roles
        }
        groups = {k: r.assemble(scene, data[k], palette, parts) for k in roles}
        site = r.surface(
            scene,
            data,
            next(p["loc"] for p in data["old"] if p["mesh"] == "fitted_door"),
        )
        for angle in args.angles:
            root = f"{path.stem}-{angle}"
            # The 14 common-host store designs need a shared viewpoint even
            # when two of them have projecting awnings.
            framing = {"old": groups["old"]} if args.group == "range" else groups
            spec = (
                overhead(scene, cam, sun, data, groups)
                if angle == "roof"
                else r.frame(scene, cam, sun, data, framing, angle)
            )
            spec.update(
                sun=list(sun.rotation_euler),
                samples=args.samples,
                width=args.width,
                renderer=sha256(Path(r.__file__).read_bytes()).hexdigest(),
            )
            note = dest / (root + ".json")
            draw = ["new"] if args.new_only else roles
            prior = r.load(note) if note.exists() else {}
            recorded = prior.pop("rendered", {})
            prior.pop("draft", None)
            if prior != spec:
                recorded = {}
            pending = [
                k
                for k in draw
                if recorded.get(k) != side[k]
                or not (dest / f"{root}-{k}.jpg").is_file()
            ]
            if pending:
                note.unlink(missing_ok=True)
            for k in pending:
                for other, objs in groups.items():
                    for obj in objs:
                        obj.hide_render = k != other
                scene.render.filepath = str(dest / f"{root}-{k}.jpg")
                bpy.ops.render.render(write_still=True)
                recorded[k] = side[k]
            note.write_text(
                json.dumps(
                    dict(**spec, draft=stamp, rendered=recorded), allow_nan=False
                )
            )
        for obj in chain(site, *groups.values()):
            m = obj.data
            bpy.data.objects.remove(obj, do_unlink=True)
            if not m.users and m.name not in parts:
                bpy.data.meshes.remove(m)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("group", choices=["test", "range", "sources"])
    ap.add_argument("angles", nargs="+", choices=["front", "angle", "roof", "entry"])
    ap.add_argument("--sites", nargs="+")
    ap.add_argument("--folder", default="frames")
    ap.add_argument("--new-only", action="store_true")
    ap.add_argument("--samples", type=int, default=5)
    ap.add_argument("--width", type=int, default=1200)
    make(ap.parse_args(sys.argv[sys.argv.index("--") + 1 :]))
