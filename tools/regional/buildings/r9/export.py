"""Seed the R9 review scene once. Reopen saved placements for every transfer."""

import argparse
import hashlib
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

import bpy

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path[:0] = [str(HERE), str(ROOT / "tools/phase4b/residential")]
import blender as kit
from assemble import assemble, world
from parts9 import additions

R9 = ROOT / "Saved/regional-rollout/R9"
ART = ROOT / "Art/World/R9"
ELM = ROOT / "Art/World/ElmPilot"
O = R9 / "kit"
PIN = json.loads((ROOT / "Art/World/R3a/baseline.json").read_bytes())
PALETTE = kit.materials(ELM)


def encode(value):
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def load(fn):
    sites = json.loads(fn.read_bytes())
    records = {s["id"]: s for s in sites}
    if len(records) != len(sites):
        raise ValueError("Duplicate building ID")
    return records


def seed(path, selected):
    if path.exists() or not bpy.app.background or bpy.data.filepath or not selected:
        raise ValueError("Seed only a new assembly in an empty background session")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    shapes = {
        k: kit.mesh(k, g, PALETTE)
        for k, g in additions().items()
        if k in PIN["meshes"] or k.startswith("r9_")
    }
    for mesh in shapes.values():
        mesh.use_fake_user = True
    for mat in PIN["textures"]:
        name = mat[:-4]
        if name in kit.TILE and name != "slate":
            kit.material("d_" + name, PALETTE).use_fake_user = True
    for key, site in selected.items():
        items, choices = assemble(site)
        col = bpy.data.collections.new(key)
        bpy.context.scene.collection.children.link(col)
        root = bpy.data.objects.new(key, None)
        col.objects.link(root)
        root["building_id"] = key
        root["batch"] = site["batch"]
        root["source"] = "R9 regional review, provisional exterior"
        root["choices"] = encode(choices).decode()
        root.location = site["loc"]
        root.rotation_euler.z = math.radians(site["yaw"])
        for p in items:
            obj = bpy.data.objects.new(p["id"], shapes[p["mesh"]])
            col.objects.link(obj)
            obj.parent = root
            obj["placement_id"] = p["id"]
            obj["solid"] = p["solid"]
            obj.location = p["loc"]
            obj.rotation_euler.z = math.radians(p["yaw"])
            obj.scale = p["scale"]
            for slot in obj.material_slots:
                if slot.name in p["overrides"]:
                    name = p["overrides"][slot.name]
                    slot.link = "OBJECT"
                    slot.material = kit.material(name, PALETTE)
    kit.refresh()
    path.parent.mkdir(exist_ok=True, parents=True)
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            area.spaces.active.clip_end = 15000
            area.spaces.active.region_3d.view_location = tuple(
                next(iter(selected.values()))["loc"]
            )
            area.spaces.active.region_3d.view_distance = 28
            area.spaces.active.shading.color_type = "MATERIAL"
    bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True, relative_remap=True)


def read_scene(path, selected):
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False)
    objects = bpy.context.scene.objects
    roots = [o for o in objects if o.type == "EMPTY"]
    if sorted(r.get("building_id", "") for r in roots) != sorted(selected):
        raise ValueError("Changed root IDs")
    choices = {}
    for root in roots:
        key = root["building_id"]
        if (
            root["batch"] != selected[key]["batch"]
            or root.parent
            or root.constraints
            or root.animation_data
            or root.hide_render
        ):
            raise ValueError(key)
        choices[key] = json.loads(root["choices"])
    if bpy.data.libraries:
        raise ValueError("Unexpected linked library")
    for m in bpy.data.materials:
        kit.check_material(m, PALETTE[m.name])
    for image in bpy.data.images:
        fp = Path(bpy.path.abspath(image.filepath)).resolve()
        if not image.filepath.startswith("//") or fp.parent != ELM or image.packed_file:
            raise ValueError(image.filepath)
    shapes = {mesh.name: kit.tri(mesh) for mesh in bpy.data.meshes if mesh.users}
    for key, digest in PIN["meshes"].items():
        if sha(encode(shapes[key])) != digest:
            raise ValueError(
                "Changed R3a shape, make a new private mesh instead: " + key
            )
    panels = kit.refresh()
    rows = []
    for obj in objects:
        if obj.type == "EMPTY":
            continue
        if (
            obj.type != "MESH"
            or obj.parent not in roots
            or obj.modifiers
            or obj.constraints
            or obj.hide_render
            or obj.animation_data
            or obj.data.shape_keys
            or obj.mode != "OBJECT"
            or len(obj.data.uv_layers) != 1
        ):
            raise ValueError("Expected static child placement: " + obj.name)
        key = obj.parent["building_id"]
        pid = obj["placement_id"]
        w = obj.matrix_world
        if (
            not pid.startswith(key + "/")
            or min(w.to_scale()) <= 0
            or w.determinant() <= 0
            or w[2][2] <= 0
            or not w.to_3x3().normalized().is_orthogonal_axis_vectors
            or max(abs(w[i][j]) for i, j in ((0, 2), (1, 2), (2, 0), (2, 1))) > 1e-5
        ):
            raise ValueError("Unexpected placement or transform: " + pid)
        paint = {
            a.name: b.name
            for a, b in zip(obj.data.materials, obj.material_slots, strict=True)
            if a.name != b.name
        }
        if any(
            slot.name.startswith("d_") != (obj.name in panels)
            for slot in obj.material_slots
        ):
            raise ValueError(
                "Only unit walls and gables take instance finishes: " + pid
            )
        p = {
            "id": pid,
            "site": key,
            "mesh": obj.data.name,
            "solid": bool(obj["solid"]),
            "loc": list(map(kit.q, w.translation)),
            "yaw": kit.angle(w),
            "scale": list(map(kit.q, w.to_scale())),
            "overrides": paint,
        }
        if obj.name in panels:
            p["wall_uv"] = panels[obj.name]
        rows.append(p)
    return rows, shapes, choices


def export(path, selected, extras, out, verify):
    rows, shapes, choices = read_scene(path, selected)
    for key, s in extras.items():
        items, choices[key] = assemble(s)
        rows.extend(world(s, p) for p in items)
    if {p["site"] for p in rows} != set(selected) | set(extras) or len(
        {p["id"] for p in rows}
    ) != len(rows):
        raise ValueError("Duplicate placements or missing sites")
    used = {p["mesh"] for p in rows}
    materials = {t[0] for k in used for t in shapes[k]["tri"]} | {
        m for p in rows for m in p["overrides"].values()
    }
    data = {
        "meshes": {k: shapes[k] for k in used},
        "materials": {k: PALETTE[k] for k in materials},
        "scenes": [
            {"id": "block_D", "placements": sorted(rows, key=lambda p: p["id"])}
        ],
    }
    raw = encode(data)
    counts = defaultdict(Counter)
    reuse = defaultdict(set)
    for p in rows:
        k = p["mesh"]
        reuse[k].add(p["site"])
        counts[p["site"]].update(
            {
                "placements": 1,
                "triangles": len(shapes[k]["tri"]),
                "solid": int(p["solid"]),
            }
        )
    report = {
        "sha256": sha(raw),
        "scene_sha256": sha(path.read_bytes()),
        "choices": choices,
        "counts": counts,
        "reuse": {k: len(v) for k, v in reuse.items()},
    }
    for file, content in ((out, raw), (out.with_suffix(".audit.json"), encode(report))):
        if verify:
            if file.read_bytes() != content:
                raise ValueError("Changed export: " + str(file))
        else:
            file.write_bytes(content)
    print(
        out,
        sha(raw),
        len(counts),
        "sites",
        len(rows),
        "placements",
        len(used),
        "meshes",
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("seed", "export", "verify", "trial"))
    parser.add_argument("--sites", type=Path, default=R9 / "sites/sites.json")
    parser.add_argument("--samples-only", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    O.mkdir(parents=True, exist_ok=True)
    for file, digest in PIN["textures"].items():
        if sha((ELM / file).read_bytes()) != digest:
            raise ValueError("Changed material source: " + file)
    trial = args.action == "trial"
    folder = O / "trial" if trial else ART
    path = folder / "R9.blend"
    owners = folder / "sites.json"
    sites = {} if args.samples_only else load(args.sites)
    if args.action in ("seed", "trial"):
        if owners.exists() or path.exists():
            raise FileExistsError("Preserve the editable scene and its registry")
        selected = {k: s for k, s in sites.items() if s["sample"]}
        seed(path, selected)
        owners.write_bytes(encode(list(selected.values())))
    selected = load(owners)
    if sites and {k: s for k, s in sites.items() if s["sample"]} != selected:
        raise ValueError("Changed sample inputs, review in Blender")
    extra = {k: s for k, s in sites.items() if k not in selected}
    stem = "trial" if trial else "samples" if args.samples_only else "transfer"
    export(path, selected, extra, O / (stem + ".json"), args.action == "verify")


if __name__ == "__main__":
    main()
