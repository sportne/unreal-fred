"""One-time Sophia Street correction and repeatable export from the edited Blender file.

From the project root, export the active Art/World/Regional/SophiaNorth.blend:
blender -b --factory-startup --python-exit-code 1 -P tools/phase4b/procedural/sophia.py -- export revision01

This writes a fresh revision01/export under Saved/stream03/buildings. Pass that
folder to streaming/source/update.py's apply() only after verifying that this
building is still the sole change to the original batch. Omit the revision to
use the first export path. Existing outputs are refused.

Original regional02 preview and ue02/export under Saved/phase4b/procedural
are required and read-only. The optional "edit" action only reproduces the
first correction under Saved using the original regional02 plan. Neither
action writes an Art file.
"""

import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
BASE = ROOT / "Saved/phase4b/procedural"
SOURCE = BASE / "regional02/preview/part-0007.blend"
EXPORT = BASE / "ue02/export"
ID = "VGIN:2317466"
WORK = ROOT / "Saved/stream03/buildings"
ART = ROOT / "Art/World/Regional"
BATCH = "SM_Regional02_0201"
# The recipe is for this original preview alone, never a revised source.
SOURCE_HASH = "d98dc904974a67015825e743ae98b22575236100e919a42a8b677a3db31c9b08"
BATCH_HASH = "ad5bef2da9e1d945a78746df3576b4f1b77ac876a92a758aea72e7c8fd41e148"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_target(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with bpy.data.libraries.load(str(path)) as (_, data):
        data.objects = [ID]
        data.materials = ["Clay", "Atlasworkshop"]
    (obj,) = data.objects
    bpy.context.scene.collection.objects.link(obj)
    bpy.context.view_layer.update()
    assert obj["source_id"] == ID and not obj.parent
    return obj


def edit(obj, case):
    """Change only the existing shell's finish, trims and affected apertures."""
    import bmesh

    assert case["front"] == 2 and case["suppress"] == [0]
    assert case["model"] == "shed" and case["pitch"] < 0.03
    me = obj.data
    for name in ("Clay", "Atlasworkshop"):
        me.materials.append(bpy.data.materials[name])
    bm = bmesh.new()
    bm.from_mesh(me)
    uv = bm.loops.layers.uv.active
    pts = [Vector((*p, 0)) - Vector((*obj.location.xy, 0)) for p in case["footprint"]]
    front = pts[2]
    width = (pts[3] - front).length
    along = (pts[3] - front).normalized()
    normal = along.cross(Vector((0, 0, 1)))
    bay = width / 6
    removed = []
    for face in bm.faces:
        name = me.materials[face.material_index].name
        if name == "Membrane":
            continue
        center = face.calc_center_median()
        x = (center - front).dot(along)
        on_front = abs((center - front).dot(normal)) < 0.21 and 0.25 < x < width - 0.25
        # Omit the colored cottage band and tall corner boards.
        z = [v.co.z for v in face.verts]
        if name == "Teal" or (
            name == "Ivory"
            and (
                max(z) - min(z) > 4
                or max(z) < 0
                or (min(z) > 4 and abs(face.calc_area() - 0.13 * 0.033) < 0.00001)
            )
        ):
            removed.append(face)
            continue
        # Infill one bay and redistribute the remaining pair south of the door.
        # The doorway stays in the measured clear strip. Spacing is estimated.
        infill = on_front and abs(x - 1.5 * bay) < 0.81
        if infill and name == "Ivory":
            removed.append(face)
            continue
        if infill and name == "Atlascottage":
            name = "Clay"
            for v in face.verts:
                v.co -= normal * (v.co - front).dot(normal)
        if name == "Blue":
            name = "Clay"
        if on_front and name == "Atlascottage" and abs(x - 3.5 * bay) < 0.6:
            name = "Atlasworkshop"
        face.material_index = me.materials.find(name)
        for loop in face.loops:
            p = loop.vert.co
            u = (p - front).dot(along)
            frontal = abs((p - front).dot(normal)) < 0.21 and 0.25 < u < width - 0.25
            dx = 0
            if frontal and abs(u - 0.5 * bay) < 0.8:
                dx = 0.33 * bay
            if frontal and abs(u - 2.5 * bay) < 0.8:
                dx = -0.33 * bay
            p += along * dx
            if -0.001 < p.z < 3:
                p.z += 0.49 if 0.5 < p.z < 1 else 0.275
            if name == "Clay":
                if frontal or on_front:
                    loop[uv].uv.x = (u + dx) / 1.68
                loop[uv].uv.y = p.z / 1.4
    bmesh.ops.delete(bm, geom=removed, context="FACES")
    bm.to_mesh(me)
    bm.free()
    me.update()
    assert not me.validate()
    obj["finish"] = "Clay"
    obj["style"] = "workshop"
    obj["study"] = "Sophia north. March 2026 pinned observations. See decision.json."
    obj["access"] = "Inferred door kept on edge 2. Threshold 9.817 m NAVD88."
    obj["windows_by_edge"] = [0, 2, 4, 2]
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            view = area.spaces.active.region_3d
            view.view_location = obj.location + Vector((0, 0, 2))
            view.view_distance = 17
            view.view_rotation = (-normal - Vector((0, 0, 0.4))).to_track_quat(
                "-Z", "Y"
            )


def arrays(obj, batch):
    mesh = obj.data
    mesh.calc_loop_triangles()
    scale = np.array([100, -100, 100])
    pivot = (np.array(batch["pivot"]) + [0, 0, 1000]) / scale
    xyz, uvs, slots = [], [], []
    for t in mesh.loop_triangles:
        assert t.area > 1e-9
        points = [
            tuple(obj.matrix_world.to_3x3() @ mesh.vertices[i].co) for i in t.vertices
        ]
        xyz.append((np.array(points) + (np.array(obj.location) - pivot)) * scale)
        uvs.append([tuple(mesh.uv_layers.active.data[i].uv) for i in t.loops])
        slots.append(batch["materials"].index(mesh.materials[t.material_index].name))
    uv = np.array(uvs, "f")
    uv[:, :, 1] = 1 - uv[:, :, 1]
    assert np.isfinite(uv).all() and np.isfinite(xyz).all()
    return np.array(xyz, "f"), uv, np.array(slots, "i")


def keys(data):
    return [a.tobytes() + b.tobytes() + c.tobytes() for a, b, c in zip(*data)]


def export(path, output):
    active_sha = digest(path)
    decision = json.loads((ART / "decision.json").read_text(encoding="utf8"))
    assert (decision["id"], decision["scene"], decision["batch"]) == (
        ID,
        path.name,
        BATCH,
    )
    assert (
        digest(EXPORT / "manifest.json")
        == "bd32ec16d4ae627165f767649ade7fd58dc4a2f75271e5e035f8bbd484ee7ef7"
    )
    manifest = json.loads((EXPORT / "manifest.json").read_text())
    (batch,) = [b for b in manifest["batches"] if ID in b["ids"]]
    assert batch["name"] == BATCH
    src = EXPORT / batch["file"]
    assert digest(src) == BATCH_HASH
    count = batch["count"]
    buf = src.read_bytes()
    original = (
        np.frombuffer(buf, "f", count * 9).reshape(-1, 3, 3),
        np.frombuffer(buf, "f", count * 6, count * 36).reshape(-1, 3, 2),
        np.frombuffer(buf, "i", count, count * 60),
    )
    old = Counter(keys(arrays(load_target(SOURCE), batch)))
    assert sum(old.values()) == 684
    all_keys = keys(original)
    available = Counter(all_keys)
    assert all(available[k] == n for k, n in old.items()), "baseline triangle mismatch"
    keep = np.array([k not in old for k in all_keys])
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False)
    (obj,) = bpy.context.scene.objects
    assert obj["source_id"] == ID and obj["finish"] == "Clay"
    assert obj.type == "MESH" and not obj.modifiers and not obj.parent
    assert obj.matrix_world.determinant() > 0 and not obj.data.shape_keys
    for m in obj.data.materials:
        expected = manifest["materials"][m.name]
        bsdf = m.node_tree.nodes["Principled BSDF"]
        assert list(bsdf.inputs["Base Color"].default_value) == expected["color"]
        assert bsdf.inputs["Roughness"].default_value == expected["roughness"]
        if expected["texture"]:
            (image,) = [n.image for n in m.node_tree.nodes if n.type == "TEX_IMAGE"]
            assert image.packed_file.data == (EXPORT / expected["texture"]).read_bytes()
    new = arrays(obj, batch)
    combined = [np.concatenate((a[keep], b)) for a, b in zip(original, new)]
    order = np.argsort(combined[-1], kind="stable")
    assert set(combined[-1]) == set(range(len(batch["materials"])))
    data = [a[order] for a in combined]
    assert Counter(keys(data)) - Counter(keys(new)) == available - old
    batch["count"] = len(order)
    manifest["batches"] = [batch]
    manifest["overrides"] = {
        ID: {"finish": obj["finish"], "roof_finish": obj["roof_finish"]}
    }
    assert digest(path) == active_sha, "Scene changed during export"
    manifest["source_sha256"] = active_sha
    payload = b"".join(a.tobytes() for a in data)
    assert len(payload) == 64 * len(order)
    output.mkdir(parents=True)
    (output / src.name).write_bytes(payload)
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2))
    transfer = dict(source_sha256=active_sha, manifest_sha256=digest(output / "manifest.json"),
                    binary_sha256=hashlib.sha256(payload).hexdigest())
    (output / "transfer.json").write_text(json.dumps(transfer, indent=2))
    print(ID, len(new[-1]), "triangles,", keep.sum(), "unchanged neighbor triangles")


def main(args):
    if not __debug__:
        raise RuntimeError("Enable assertions for the source and batch checks")
    action, *dest = args
    folder = WORK.joinpath(*dest).resolve()
    assert folder.is_relative_to(WORK.resolve())
    assert (
        bpy.app.background and not bpy.data.filepath and digest(SOURCE) == SOURCE_HASH
    )
    path = folder / "SophiaNorth.blend"
    if action == "edit":
        folder.mkdir(exist_ok=True, parents=True)
        if path.exists():
            raise FileExistsError(path)
        (case,) = [
            i
            for i in json.loads((BASE / "regional02/plan.json").read_text())[
                "buildings"
            ]
            if i["id"] == ID
        ]
        obj = load_target(SOURCE)
        edit(obj, case)
        assert "FINISHED" in bpy.ops.wm.save_as_mainfile(filepath=str(path))
    elif action == "export":
        export(ART / "SophiaNorth.blend", folder / "export")
    else:
        raise ValueError(action)


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1 :])
