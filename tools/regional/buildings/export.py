"""Read the saved R3a assemblies in Blender. Never create or save a scene."""

import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
ART = ROOT / "Art/World/R3a"
ELM = ROOT / "Art/World/ElmPilot"
OUTPUT = ROOT / "Saved/regional-export/R3a/buildings"
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "tools/phase4b/residential"))
import blender as kit


def encode(value):
    return json.dumps(
        value, separators=(",", ":"), sort_keys=True, allow_nan=False
    ).encode()


def sha(content):
    return hashlib.sha256(content).hexdigest()


def read(file):
    return json.loads((ART / file).read_bytes())


def collect(path, ids, owners, pins, palette, meshes, rows):
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False)
    objects = bpy.context.scene.objects
    roots = [o for o in objects if o.type == "EMPTY"]
    if sorted(o.get("building_id", "") for o in roots) != sorted(ids):
        raise ValueError(f"Unexpected building IDs in {path}")
    for root in roots:
        site = root["building_id"]
        if (
            root["batch"] != owners[site]["batch"]
            or root["method"] != "D"
            or root.constraints
            or root.animation_data
            or root.parent
        ):
            raise ValueError(f"Check batch, method or root transform for {site}")
    if bpy.data.libraries:
        raise ValueError(f"Unexpected linked library in {path}")
    for image in bpy.data.images:
        file = Path(bpy.path.abspath(image.filepath)).resolve()
        if (
            not image.filepath.startswith("//")
            or file.parent != ELM
            or file.name not in pins["textures"]
            or image.packed_file
        ):
            raise ValueError(f"Unexpected image in {path}: {image.filepath}")
    for material in bpy.data.materials:
        kit.check_material(material, palette[material.name])
    for mesh in bpy.data.meshes:
        if mesh.users:
            shape = kit.tri(mesh)
            if sha(encode(shape)) != pins["meshes"].get(mesh.name):
                raise ValueError(f"Changed shared mesh in {path}: {mesh.name}")
            meshes[mesh.name] = shape

    panels = kit.refresh()
    for o in objects:
        if o.type == "EMPTY":
            continue
        if (
            o.type != "MESH"
            or o.parent not in roots
            or o.modifiers
            or o.constraints
            or o.hide_render
            or o.animation_data
            or o.data.shape_keys
            or o.mode != "OBJECT"
        ):
            raise ValueError(f"Expected a static kit placement in {path}: {o.name}")
        key, site, name = o["placement_id"], o.parent["building_id"], o.data.name
        if not key.startswith(site + "/") or key in rows:
            raise ValueError(f"Wrong parent or duplicate placement: {key}")
        w = o.matrix_world
        if (
            w.determinant() <= 0
            or w[2][2] <= 0
            or not w.to_3x3().normalized().is_orthogonal_axis_vectors
            or max(abs(w[i][j]) for i, j in ((0, 2), (1, 2), (2, 0), (2, 1))) > 1e-5
        ):
            raise ValueError(f"Expected upright positive transform: {key}")
        overrides = {
            base.name: slot.name
            for base, slot in zip(o.data.materials, o.material_slots, strict=True)
            if base.name != slot.name
        }
        rows[key] = {
            "site": site,
            "id": key,
            "mesh": name,
            "overrides": overrides,
            "loc": list(map(kit.q, w.translation)),
            "yaw": kit.angle(w),
            "scale": list(map(kit.q, w.to_scale())),
        }
        if o.name in panels:
            rows[key]["wall_uv"] = panels[o.name]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("verify", "export", "publish"))
    command = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :]).command
    index = read("scenes.json")
    owners = read("selected.json")
    pins = read("baseline.json")
    if command == "verify":
        for name, digest in pins["sources"].items():
            if sha((ART / name).read_bytes()) != digest:
                raise ValueError(f"Changed baseline: {name}")
    for name, digest in pins["textures"].items():
        if sha((ELM / name).read_bytes()) != digest:
            raise ValueError(f"Changed ElmPilot map: {name}")
    ids = [site for row in index.values() for site in row["ids"]]
    if sorted(ids) != sorted(owners) or set(ids) != set(read("recipes.json")):
        raise ValueError("Scene ownership, selection and recipe IDs disagree")

    meshes, rows = {}, {}
    palette = kit.materials(ELM)
    for batch, row in index.items():
        path = ART / "scenes" / (batch + ".blend")
        if ROOT / row["scene"] != path:
            raise ValueError(f"Unexpected scene path for {batch}")
        current = sha(path.read_bytes())
        if command == "verify" and row["sha256"] != current:
            raise ValueError(f"Changed scene: {path}")
        row["sha256"] = current
        collect(path, row["ids"], owners, pins, palette, meshes, rows)
    if sha(encode(sorted(rows))) != pins["placement_ids"]:
        raise ValueError("R3a placement IDs changed")

    used = {t[0] for m in meshes.values() for t in m["tri"]}
    used.update(name for row in rows.values() for name in row["overrides"].values())
    transfer = encode(
        {
            "meshes": meshes,
            "materials": {k: palette[k] for k in used},
            "scenes": [
                {"id": "block_D", "placements": [rows[k] for k in sorted(rows)]}
            ],
        }
    )
    digest = sha(transfer)
    print(
        len(index), "scenes,", len(ids), "buildings,", len(rows), "placements,", digest
    )
    if command == "verify":
        if digest != pins["transfer"]:
            raise ValueError("Transfer differs from the relinked baseline")
        print("Baseline verified")
        return

    OUTPUT.mkdir(parents=True, exist_ok=True)
    for name in ("recipes.json", "selected.json", "evidence.json"):
        shutil.copyfile(ART / name, OUTPUT / name)
    (OUTPUT / "scenes.json").write_bytes(encode(index))
    (OUTPUT / "transfer.json").write_bytes(transfer)
    print(OUTPUT)
    if command == "publish":
        sys.path.insert(0, str(HERE))
        from publish import run

        run(OUTPUT)


if __name__ == "__main__":
    main()
