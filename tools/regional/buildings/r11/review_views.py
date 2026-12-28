"""Matched street views of the streamed fallback and a checked offline kit draft.

Open the trial Automatic.blend in background Blender. Only saved scratch paths
are supported. Pass a list of IDs and optionally 'corner' after --.
"""

import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[4]
ROLL = ROOT / "Saved/regional-rollout"
EXPORT = ROOT / "Saved/phase4b/procedural/ue02/export"


def read(path):
    return json.loads(path.read_bytes())


def material(key, props):
    m = bpy.data.materials.new("old-" + key)
    tree = m.node_tree
    node = tree.nodes.get("Principled BSDF")
    node.inputs["Base Color"].default_value = props["color"]
    node.inputs["Roughness"].default_value = props["roughness"]
    if props.get("texture"):
        t = tree.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(str(EXPORT / props["texture"]))
        t.image.colorspace_settings.name = "Non-Color"
        tree.links.new(t.outputs[0], node.inputs["Base Color"])
    return m


def mesh(name, xyz, mats):
    data = bpy.data.meshes.new(name)
    data.from_pydata(
        xyz.reshape(-1, 3).tolist(),
        [],
        np.arange(xyz.size // 3).reshape(-1, 3).tolist(),
    )
    for m in mats:
        data.materials.append(m)
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def original(k, batch, palette):
    """Read the specific pre-existing site's original triangles and corner UVs."""
    n = batch["count"]
    owners = ROLL / "R3a/work" / batch["name"][-4:] / "owners.npz"
    with np.load(owners) as f:
        mask = f["near"] == k
    raw = (EXPORT / batch["file"]).read_bytes()
    if k not in batch["ids"] or not mask.any() or len(mask) != n or len(raw) != 64 * n:
        raise ValueError("Batch and ownership mismatch: " + k)
    xyz = np.frombuffer(raw, "<f4", n * 9).reshape(n, 3, 3)[mask]
    xyz = (xyz + batch["pivot"] + [0, 0, 1000]) / [100, -100, 100]
    uv = np.frombuffer(raw, "<f4", n * 6, 36 * n).reshape(n, 3, 2)[mask]
    uv[:, :, 1] = 1 - uv[:, :, 1]
    slots = np.frombuffer(raw, "<i4", n, 60 * n)[mask]
    obj = mesh("old-" + k, xyz, [palette[t] for t in batch["materials"]])
    obj.data.polygons.foreach_set("material_index", np.ascontiguousarray(slots))
    obj.data.uv_layers.new(name="UVMap").data.foreach_set("uv", uv.ravel())
    obj.data.update()
    return obj


def terrain(sites):
    index = read(ROLL / "R3/grade/index.json")
    centers = np.array([np.mean(p["footprint"], axis=0) for p in sites.values()])
    lo = centers.min(0) - 70
    hi = centers.max(0) + 70
    ground = material("terrain", {"color": [0.32, 0.355, 0.29, 1], "roughness": 0.86})
    for tile in ("C1", "C2", "C320"):
        record = index[f"SM_WP_{tile}_terrain_block"]["xyz"]
        t = np.load(ROOT / record["path"])
        keep = ((t[:, :, :2].max(1) >= lo) & (t[:, :, :2].min(1) <= hi)).all(1)
        if keep.any():
            mesh(tile, t[keep], [ground])


def position(scene, cam, sun, plan, edge, objects, angle):
    ring = np.asarray(plan["footprint"])
    u = ring[(edge + 1) % len(ring)] - ring[edge]
    u = u / np.linalg.norm(u)
    v = np.array([-u[1], u[0]])
    center = (ring.min(0) + ring.max(0)) / 2
    h = plan["context"]["seed_top"] - plan["ground"]
    dim = max(np.ptp(ring @ u), np.ptp(ring @ v), h, 9)
    aim = Vector((*center, plan["ground"] + h * 0.46))
    cam.location = (
        aim + Vector((*(0.78 * u - 1.23 * v), 0.35)) * float(dim)
        if angle == "corner"
        else Vector((*(center - 1.3 * dim * v), plan["ground"] + 1.70))
    )
    cam.rotation_euler = (aim - cam.location).to_track_quat("-Z", "Y").to_euler()
    sun.rotation_euler = (
        Vector((*(0.58 * v - 0.36 * u), -1)).to_track_quat("-Z", "Y").to_euler()
    )
    scene.view_layers[0].update()
    verts = np.array(
        [
            tuple(o.matrix_world @ Vector(pt))
            for o in objects
            if o.type == "MESH"
            for pt in o.bound_box
        ]
    )
    if np.linalg.norm((verts.min(0) + verts.max(0))[:2] / 2 - center) > 6:
        raise ValueError("Off-center comparison")
    # A shared camera, framed to the union of both versions.
    for _ in range(16):
        mat = np.array(cam.matrix_world.inverted())
        view = verts @ mat[:3, :3].T + mat[:3, 3]
        uv = view[:, :2] / -view[:, 2:3]
        shift = (uv.max(0) + uv.min(0)) / 2
        if abs(shift).max() < 0.0002:
            break
        cam.location += cam.rotation_euler.to_matrix() @ Vector(
            (*(-np.max(view[:, 2]) * shift), 0)
        )
        scene.view_layers[0].update()
    if abs(shift).max() > 0.001 or view[:, 2].max() >= 0:
        raise ValueError("Cannot frame comparison")
    cam.data.lens = 36 * 0.85 / max(np.ptp(uv[:, 0]), np.ptp(uv[:, 1]) * 1.44)
    return [list(cam.location), list(cam.rotation_euler), cam.data.lens]


def render(folder, ids, angle):
    src = Path(bpy.data.filepath).resolve().parent
    if not src.is_relative_to(ROLL / "R11") or src.name not in (
        "base",
        "revised",
        "selected",
    ):
        raise ValueError("Only use a saved regional draft")
    if not folder.is_relative_to(ROLL / "R11"):
        raise ValueError("Local review output required")
    scene = bpy.context.scene
    inputs = read(src / "inputs.json")
    checked = read(src / "checks.json")
    obs = read(src.parent / "observations.json")
    sites = {k: inputs[k]["plan"] for k in ids}
    if not sites or set(sites) - checked.keys() or len(set(ids)) != len(ids):
        raise ValueError("Check all selected sites before rendering")
    for tag in ("previous", "trial"):
        (folder / tag).mkdir(parents=True, exist_ok=True)
    for k in checked:
        bpy.data.collections[k].hide_render = True
    terrain(sites)
    manifest = read(EXPORT / "manifest.json")
    palette = {k: material(k, d) for k, d in manifest["materials"].items()}
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 3
    scene.cycles.max_bounces = 3
    scene.cycles.use_denoising = True
    scene.render.resolution_percentage = 100
    scene.render.resolution_x = 936
    scene.render.resolution_y = 650
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 95
    scene.world = bpy.data.worlds.new("Day")
    scene.world.color = (0.52, 0.66, 0.83)
    bg = scene.world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.53, 0.69, 0.87, 1)
    bg.inputs["Strength"].default_value = 0.67
    scene.view_settings.look = "AgX - Medium High Contrast"
    bpy.ops.object.light_add(type="SUN")
    sun = bpy.context.object
    sun.data.energy = 3.5
    sun.data.angle = 0.064
    bpy.ops.object.camera_add()
    cam = bpy.context.object
    scene.camera = cam
    cameras = {}
    queue = read(ROLL / "R11/queue/private.json")
    for k, p in sites.items():
        key = k.split(":")[-1] + "-" + angle
        hint = obs.get(k) or {}
        i = hint.get("street_edge")
        trusted = type(i) is int and not hint.get("review", {}).get("issues")
        if angle == "mapped":
            # Use the independent road layout when the aerial wall assignment
            # conflicts with it. Preserve the original camera as evidence.
            trusted = False
        if not trusted:
            i = p["front"]
        rec = queue[k]
        if rec["status"] != "fallback":
            raise ValueError("Protected site")
        old = original(k, manifest["batches"][int(rec["batch"][-4:])], palette)
        col = bpy.data.collections[k]
        col.hide_render = False
        cameras[key] = {
            "edge": i,
            "observed": trusted,
            "fallback_front": rec["regional02"]["front"],
            "trial_front": p["front"],
            "fallback_triangles": len(old.data.polygons),
            "camera": position(scene, cam, sun, p, i, [old, *col.objects], angle),
        }
        for tag in ("previous", "trial"):
            old.hide_render = tag != "previous"
            col.hide_render = tag != "trial"
            scene.render.filepath = str(folder / tag / (key + ".jpg"))
            bpy.ops.render.render(write_still=True)
        col.hide_render = True
        bpy.data.objects.remove(old, do_unlink=True)
    (folder / (angle + ".json")).write_text(json.dumps(cameras))


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1 :]
    render(
        Path(args[0]).resolve(),
        read(Path(args[1])),
        next((a for a in ("corner", "mapped") if a in args[2:]), "front"),
    )
