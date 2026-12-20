"""Seed a new Blender assembly, or transfer a saved working copy without reseeding."""

import argparse
import json
import math
import re
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from finishes import ROOT, TILE, materials, textures
from layout import ONE, layout, wall_uv
from parts import join_shell, library


def q(x):
    return round(x, 6)


def material(k, palette):
    m = bpy.data.materials.get(k)
    if m:
        return m
    d = palette[k]
    m = bpy.data.materials.new(k)
    tree = m.node_tree
    bs = tree.nodes.get("Principled BSDF")
    m.diffuse_color = (
        *(max(0, (c / 255 + 0.055) / 1.055) ** 2.4 for c in d["color"]),
        1,
    )
    bs.inputs["Base Color"].default_value = m.diffuse_color
    bs.inputs["Roughness"].default_value = d["rough"]
    if "texture" in d:
        if k.startswith("d_"):
            # Match Unreal's two per-instance scales and offsets in Blender.
            uv = tree.nodes.new("ShaderNodeUVMap")
            uv.location = (-1370, 140)
            mapping = tree.nodes.new("ShaderNodeVectorMath")
            mapping.operation = "MULTIPLY_ADD"
            mapping.location = (-950, 120)
            tree.links.new(uv.outputs[0], mapping.inputs[0])
            for i, key in enumerate(("uv_scale", "uv_offset"), 1):
                node = tree.nodes.new("ShaderNodeAttribute")
                node.attribute_type = "OBJECT"
                node.attribute_name = key
                node.location = (-1370, 120 - 200 * i)
                tree.links.new(node.outputs["Vector"], mapping.inputs[i])
        for attr in ("texture", "normal"):
            img = tree.nodes.new("ShaderNodeTexImage")
            if k.startswith("d_"):
                tree.links.new(mapping.outputs[0], img.inputs[0])
            img.image = bpy.data.images.load(str(ROOT / d[attr]), check_existing=True)
            img.location = (-680, 20 if attr == "texture" else -340)
            if attr == "texture":
                tree.links.new(img.outputs[0], bs.inputs["Base Color"])
            else:
                img.image.colorspace_settings.name = "Non-Color"
                n = tree.nodes.new("ShaderNodeNormalMap")
                n.location = (-250, -330)
                inv = tree.nodes.new("ShaderNodeVectorMath")
                inv.operation = "MULTIPLY_ADD"
                inv.inputs[1].default_value = (1, -1, 1)
                inv.inputs[2].default_value = (0, 1, 0)
                inv.location = (-450, -330)
                tree.links.new(img.outputs[0], inv.inputs[0])
                tree.links.new(inv.outputs[0], n.inputs[1])
                tree.links.new(n.outputs[0], bs.inputs["Normal"])
    return m


def mesh(key, g, palette):
    b = bpy.data.meshes.new(key)
    vv = []
    ff = []
    uu = []
    mm = []
    names = []
    for m, pts, uv in g:
        ff.append(tuple(range(len(vv), len(vv) + len(pts))))
        vv.extend(pts)
        uu.extend(uv)
        if m not in names:
            names.append(m)
            b.materials.append(material(m, palette))
        mm.append(names.index(m))
    b.from_pydata(vv, [], ff)
    b.polygons.foreach_set("material_index", mm)
    b.uv_layers.new(name="UVMap").data.foreach_set(
        "uv", [v for pair in uu for v in pair]
    )
    if b.validate():
        raise ValueError(key)
    b.update()
    return b


def tri(b):
    uv = b.uv_layers.active.data
    vv = b.vertices
    mm = b.materials
    tt = []
    for f in b.loop_triangles:
        t = [mm[f.material_index].name]
        for i, j in zip(f.vertices, f.loops):
            t.extend(map(q, vv[i].co))
            t.extend(map(q, uv[j].uv))
        tt.append(t)
    if not tt:
        raise ValueError(b.name)
    return {"tri": tt}


def seed(recipe, directory):
    if not bpy.app.background or bpy.data.filepath:
        raise ValueError("Seed in an empty background session")
    site = json.loads(recipe.read_bytes())
    items = layout(site, TILE)
    parts = library()
    method = site.get("method", "D")
    if method not in ("D", "B"):
        raise ValueError("Unknown method")
    if method == "B":
        shell = [
            p
            for p in items
            if p["mesh"] in {"wall_unit", "gable", "molding", "roof_slate", "barge"}
        ]
        key = "shell_" + re.sub("[^a-zA-Z0-9_]", "_", site["id"])
        parts[key] = join_shell(parts, shell)
        items = [p for p in items if p not in shell]
        items.append(
            {
                "id": site["id"] + "/shell",
                "mesh": key,
                "loc": (0, 0, 0),
                "yaw": 0,
                "scale": ONE,
                "overrides": {},
            }
        )

    directory.relative_to(ROOT / "Saved")
    directory.mkdir(parents=True, exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    palette = textures(directory)
    if method == "D":
        for name in palette:
            if name.startswith("d_"):
                material(name, palette).use_fake_user = True
    col = bpy.data.collections.new(site["id"])
    bpy.context.scene.collection.children.link(col)
    root = bpy.data.objects.new(site["name"], None)
    root["building_id"] = site["id"]
    root["method"] = method
    root["source"] = json.dumps(site["source"])
    col.objects.link(root)
    shared = {
        key: mesh(key, parts[key], palette)
        for key in sorted({p["mesh"] for p in items})
    }
    for p in items:
        obj = bpy.data.objects.new(p["id"], shared[p["mesh"]])
        col.objects.link(obj)
        obj.parent = root
        obj["placement_id"] = p["id"]
        obj.location = p["loc"]
        obj.scale = p["scale"]
        obj.rotation_euler.z = math.radians(p["yaw"])
        if "wall_uv" in p:
            a, b, c, d = p["wall_uv"]
            obj["uv_scale"] = [a, b, 1.0]
            obj["uv_offset"] = [c, d, 0.0]
        for slot in obj.material_slots:
            if slot.name in p["overrides"]:
                name = p["overrides"][slot.name]
                slot.link = "OBJECT"
                slot.material = material(name, palette)
    bpy.ops.wm.save_as_mainfile(
        filepath=str(directory / "house.blend"), compress=True, relative_remap=True
    )
    export(directory / "transfer.json")


def check_material(m, d):
    """Check palette bindings. Shader authoring is outside the transfer format."""
    tree = m.node_tree
    bs = tree.nodes.get("Principled BSDF")
    images = {
        Path(bpy.path.abspath(n.image.filepath)).resolve()
        for n in tree.nodes
        if n.type == "TEX_IMAGE"
    }
    expected = {ROOT / d[k] for k in ("texture", "normal") if k in d}
    rgb = [((c / 255 + 0.055) / 1.055) ** 2.4 for c in d["color"]]
    if (
        not bs
        or images != expected
        or any(not path.is_file() for path in images)
        or abs(bs.inputs["Roughness"].default_value - d["rough"]) > 1e-5
        or math.dist(rgb, bs.inputs["Base Color"].default_value[:3]) > 1e-5
        or len(tree.nodes) != (10 if m.name.startswith("d_") else 6 if images else 2)
    ):
        raise ValueError("Restore palette material or change its assignment: " + m.name)


def refresh():
    """Reapply wall coordinates to Blender material previews after editing placements."""
    bpy.context.view_layer.update()
    result = {}
    for obj in bpy.context.scene.objects:
        if obj.type != "MESH" or obj.data.name not in ("wall_unit", "gable"):
            continue
        if len(obj.material_slots) != 1 or not obj.material_slots[0].name.startswith(
            "d_"
        ):
            raise ValueError("Assign one d_ panel material on " + obj.name)
        tile = TILE[obj.material_slots[0].name[2:]]
        m = obj.matrix_world
        uv = wall_uv(
            list(map(q, m.translation)), angle(m), list(map(q, m.to_scale())), tile
        )
        a, b, c, d = result[obj.name] = list(map(q, uv))
        obj["uv_scale"] = [a, b, 1.0]
        obj["uv_offset"] = [c, d, 0.0]
    return result


def angle(m):
    return round(math.degrees(math.atan2(m[1][0], m[0][0])) % 360, 4) % 360


def export(output):
    """Transfer the authored meshes and placements, never the initial recipe."""
    if not bpy.data.filepath or output.suffix != ".json":
        raise ValueError("Expected a saved scene and a JSON destination")
    output.relative_to(ROOT / "Saved")
    palette = materials(Path(bpy.data.filepath).parent)
    (root,) = [o for o in bpy.context.scene.objects if "building_id" in o]
    site = root["building_id"]
    if root["method"] not in ("B", "D") or root.animation_data or root.constraints:
        raise ValueError("Expected a static residential root")
    panels = refresh()
    meshes = {}
    items = {}
    for obj in bpy.context.scene.objects:
        if obj == root or obj.type in ("CAMERA", "LIGHT"):
            continue
        pid = obj.get("placement_id")
        if (
            not pid
            or not pid.startswith(site + "/")
            or pid in items
            or obj.parent != root
        ):
            raise ValueError("Invalid placement, parent or duplicate ID: " + obj.name)
        if (
            obj.type != "MESH"
            or obj.modifiers
            or obj.data.shape_keys
            or obj.constraints
            or obj.animation_data
            or obj.hide_render
            or obj.mode != "OBJECT"
            or len(obj.data.uv_layers) != 1
        ):
            raise ValueError("Apply changes before transfer: " + pid)
        m = obj.matrix_world
        loc = list(map(q, m.translation))
        yaw = angle(m)
        scale = list(map(q, m.to_scale()))
        if (
            min(scale) <= 0
            or m.determinant() <= 0
            or max(abs(m[i][j]) for i, j in [(0, 2), (1, 2), (2, 0), (2, 1)]) > 1e-5
            or m[2][2] <= 0
            or not m.to_3x3().is_orthogonal_axis_vectors
        ):
            raise ValueError("Only upright, positive placements supported: " + pid)
        key = obj.data.name
        if not re.fullmatch("[a-zA-Z0-9_]+", key):
            raise ValueError("Use a unique alphanumeric mesh name: " + key)
        if key not in meshes:
            meshes[key] = tri(obj.data)
        names = [m.name for m in obj.data.materials]
        if len(set(names)) != len(names) or set(names) != {
            t[0] for t in meshes[key]["tri"]
        }:
            raise ValueError("Remove duplicate or unused slots: " + pid)
        if any(
            slot.name.startswith("d_") != (obj.name in panels)
            for slot in obj.material_slots
        ):
            raise ValueError("Use d_ finishes only on panels: " + pid)
        overrides = {
            base.name: slot.name
            for base, slot in zip(obj.data.materials, obj.material_slots, strict=True)
            if base.name != slot.name
        }
        p = items[pid] = {
            "id": pid,
            "site": site,
            "mesh": key,
            "loc": loc,
            "yaw": yaw,
            "scale": scale,
            "overrides": overrides,
        }
        if obj.name in panels:
            if names != ["cream"] or any(
                abs(t[j + 1]) > 1e-6 or t[j] != t[j + 3] or t[j + 2] != t[j + 4]
                for t in meshes[key]["tri"]
                for j in (1, 6, 11)
            ):
                raise ValueError(
                    "Keep shared panels on the XZ plane with UV=(X,Z): " + pid
                )
            p["wall_uv"] = panels[obj.name]
    if not items:
        raise ValueError("No residential placements")
    used = {t[0] for m in meshes.values() for t in m["tri"]} | {
        m for p in items.values() for m in p["overrides"].values()
    }
    for name in used:
        check_material(bpy.data.materials[name], palette[name])
    scene = {
        "id": "residential_" + root["method"],
        "placements": [items[k] for k in sorted(items)],
    }
    data = {
        "meshes": meshes,
        "materials": {k: palette[k] for k in sorted(used)},
        "scenes": [scene],
    }
    output.write_text(
        json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False),
        encoding="utf8",
    )
    print(output, len(meshes), "meshes", len(items), "placements")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    actions = parser.add_subparsers(required=True)
    create = actions.add_parser("seed")
    create.add_argument("recipe", type=Path)
    create.add_argument("directory", type=Path)
    send = actions.add_parser("export")
    send.add_argument("output", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    if hasattr(args, "recipe"):
        seed(args.recipe, args.directory.resolve())
    else:
        export(args.output.resolve())
