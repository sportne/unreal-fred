"""Seed a local R11 Blender trial, or verify the original fit against its saved scene."""

import json
import math
import sys
from collections import Counter
from hashlib import sha256
from pathlib import Path

import bpy
from mathutils import Vector

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path[:0] = [str(HERE.parent / "r9"), str(ROOT / "tools/phase4b/residential")]
import blender as kit
from parts9 import additions

OUT = ROOT / "Saved/regional-rollout/R11/fit"
SCENE = OUT / "Amelia.blend"
SWATCHES = OUT / "finishes"
SITES = {"VGIN:2317416": (-99.75, 98.006, 14.8), "VGIN:2317425": (-69.512, 113.634, 13.0)}
BATCH = {k: "SM_Regional02_0175" for k in SITES}


def seed(rows):
    if SCENE.exists() or not bpy.app.background or bpy.data.filepath:
        raise ValueError("Preserve the existing trial. Use verify for an unedited copy.")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    SWATCHES.mkdir(exist_ok=True)
    palette = kit.textures(SWATCHES)
    used = {p["mesh"] for p in rows}
    shapes = {k: kit.mesh(k, v, palette) for k, v in additions().items() if k in used}
    for key, origin in SITES.items():
        col = bpy.data.collections.new(key)
        bpy.context.scene.collection.children.link(col)
        root = bpy.data.objects.new(key, None)
        col.objects.link(root)
        root.location = origin
        root["building_id"] = key
        root["batch"] = BATCH[key]
        root["source"] = "R11 kit trial only. Held pending review."
        for p in rows:
            if p["site"] != key:
                continue
            obj = bpy.data.objects.new(p["id"], shapes[p["mesh"]])
            col.objects.link(obj)
            obj.parent = root
            obj.location = Vector(p["loc"]) - root.location
            obj.rotation_euler.z = math.radians(p["yaw"])
            obj.scale = p["scale"]
            obj["placement_id"] = p["id"]
            obj["solid"] = p["solid"]
            for slot in obj.material_slots:
                if slot.name in p["overrides"]:
                    name = p["overrides"][slot.name]
                    slot.link = "OBJECT"
                    slot.material = kit.material(name, palette)
    kit.refresh()
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            view = area.spaces.active
            view.region_3d.view_location = (-88, 109, 18)
            view.region_3d.view_distance = 39
            view.shading.color_type = "MATERIAL"
    bpy.ops.wm.save_as_mainfile(filepath=str(SCENE), compress=True, relative_remap=True)


def check_uv(p, actual, yaw):
    if "wall_uv" not in p:
        return not actual
    # Blender stores rotations at single precision. The world-space horizontal
    # offset amplifies yaw rounding far from the origin. Check both the source
    # UVs and the actual projection at the independently verified angle.
    tile = kit.TILE[p["overrides"]["cream"].removeprefix("d_")]
    source = kit.wall_uv(p["loc"], p["yaw"], p["scale"], tile)
    placed = kit.wall_uv(p["loc"], yaw, p["scale"], tile)
    return (
        len(actual) == 4
        and math.dist(source, p["wall_uv"]) <= 0.00025
        and math.dist(actual, placed) <= 0.00025
    )


def verify(rows):
    bpy.ops.wm.open_mainfile(filepath=str(SCENE), load_ui=False)
    scene = bpy.context.scene
    panels = kit.refresh()
    palette = kit.materials(SWATCHES)
    for m in bpy.data.materials:
        kit.check_material(m, palette[m.name])
    stock = json.loads((ROOT / "Saved/regional-rollout/R9/kit/transfer.json").read_bytes())["meshes"]
    for mesh in bpy.data.meshes:
        if kit.tri(mesh) != stock[mesh.name]:
            raise ValueError("Changed kit part " + mesh.name)
    idx = {p["id"]: p for p in rows}
    objects = [o for o in scene.objects if o.type == "MESH"]
    if len(objects) != len(rows) or len({o["placement_id"] for o in objects}) != len(idx):
        raise ValueError("Missing or duplicate placement")
    report = {k: Counter() for k in SITES}
    for obj in objects:
        p = idx[obj["placement_id"]]
        k = p["site"]
        w = obj.matrix_world
        paint = {
            a.name: b.name for a, b in zip(obj.data.materials, obj.material_slots) if a.name != b.name
        }
        if (
            obj.parent["building_id"] != k
            or obj.parent["batch"] != BATCH[k]
            or obj.data.name != p["mesh"]
            or paint != p["overrides"]
            or obj["solid"] != p["solid"]
            # Parent plus local translations round separately in Blender.
            # At kilometre offsets C320 already differs by up to 0.065 mm.
            or math.dist(w.translation, p["loc"]) > 0.0005
            or math.dist(w.to_scale(), p["scale"]) > 0.00005
            or abs(math.remainder(kit.angle(w) - p["yaw"], 360)) > 0.0001
            or not check_uv(p, panels.get(obj.name, []), kit.angle(w))
        ):
            raise ValueError(p["id"])
        counts = report[k]
        counts["placements"] += 1
        counts["triangles"] += len(stock[p["mesh"]]["tri"])
        counts["panels"] += int(obj.name in panels)
        if p["mesh"] not in ("r9_sash", "r9_display", "fitted_door", "fitted_window"):
            continue
        door = p["mesh"] == "fitted_door"
        counts["doors" if door else "windows"] += 1
        # Probe the actual wall cut from outside and test the view past other wings.
        direction = w.to_3x3().col[1].normalized()
        left, right = [f(v[0] for v in obj.bound_box) for f in (min, max)]
        height = max(v[2] for v in obj.bound_box)
        for t in (0.24, 0.5, 0.76):
            start = w @ Vector((left + (right - left) * t, 0, height * 0.36))
            hit, pos, _, _, other, _ = scene.ray_cast(
                bpy.context.evaluated_depsgraph_get(),
                start - direction * 0.30,
                direction,
                distance=0.65,
            )
            if not hit or other != obj or (pos - start).dot(direction) < 0.06:
                print("Check reveal", obj.name, other, pos)
                counts["reveal_failures"] += 1
            hit, pos, _, _, other, _ = scene.ray_cast(
                bpy.context.evaluated_depsgraph_get(),
                start - direction * 0.01,
                -direction,
                distance=2.49,
            )
            if hit:
                print("Exterior sightline", obj.name, other.name, round((pos - start).length, 3))
                counts["obstructed_rays"] += 1
    failed = {k: counts for k, counts in report.items()
              if counts["doors"] != 1 or counts["obstructed_rays"] or counts["reveal_failures"]}
    if failed:
        (OUT / "blocked.json").write_text(json.dumps(failed, indent=2))
        raise ValueError(("Check entrances, reveals and sightlines", list(failed)))
    print(len(report), "sites checked with", len(bpy.data.meshes), "shared shapes")
    (OUT / "checks.json").write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1 :]
    stages = {"auto", "next", "facade", "eight-base", "eight-assisted",
              "shape-pass1", "shape-pass2", "shape-pass3",
              "fresh-base", "fresh-assisted", "fresh-fitted", "split-revised", "porches-revised",
              "porchtest-base", "porchtest-before", "porchtest-revised",
              "porchretry-before", "porchretry-revised",
              "A-base", "A-before", "A-revised", "Aplus-before", "Aplus-revised"}
    preset = len(args) == 2 and args[1] in {"--" + stage for stage in stages}
    batch = len(args) == 3 and args[1] == "--batch"
    if preset or batch:
        studies = OUT.parent
        if batch:
            OUT = Path(args[2]).resolve()
            rel = OUT.relative_to(studies.resolve())
            if (len(rel.parts) < 3 and rel.parts != ("E", "selected")) or rel.parts[0] not in ("C", "D", "E") or rel.name not in (
                "base", "revised", "selected",
            ):
                raise ValueError(f"Expected a regional trial output folder, got {OUT}")
        else:
            OUT = studies / args[1][2:].replace("-", "/")
        SCENE = OUT / "Automatic.blend"
        SWATCHES = OUT / "finishes"
        queue = json.loads((studies / "queue/private.json").read_bytes())
        inputs = json.loads((OUT / "inputs.json").read_bytes())
        results = json.loads((OUT / "results.json").read_bytes())
        SITES = {
            k: (*queue[k]["center"], inputs[k]["plan"]["ground"])
            for k, r in results.items()
            if r["stage"] == "visual review"
        }
        BATCH = {k: queue[k]["batch"] for k in SITES}
        if not SITES:
            raise ValueError("No reviewable sites in this batch")
    elif args[1:]:
        raise ValueError(args)
    placements = json.loads((OUT / "placements.json").read_bytes())
    if (
        len({p["id"] for p in placements}) != len(placements)
        or {p["site"] for p in placements} != SITES.keys()
        or any(not p["id"].startswith(p["site"] + "/") or min(p["scale"]) <= 0 for p in placements)
    ):
        raise ValueError("Invalid trial placements")
    mode = args[0]
    if mode == "seed":
        seed(placements)
    elif mode != "verify":
        raise ValueError(mode)
    verify(placements)
    if batch and mode == "verify":
        files = ("Automatic.blend", "inputs.json", "results.json", "placements.json", "checks.json")
        receipt = {name: sha256((OUT / name).read_bytes()).hexdigest() for name in files}
        for image in sorted(SWATCHES.glob("*.png")):
            receipt[image.relative_to(OUT).as_posix()] = sha256(image.read_bytes()).hexdigest()
        (OUT / "verified.json").write_text(json.dumps(receipt, indent=2))
