"""Blender asset publishing and linking. Invoked by build.py, not at import."""
from datetime import datetime
import json
from pathlib import Path
import shutil
import uuid

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
INDEX = json.loads((ROOT / "data/library.json").read_bytes())
LIB = ROOT / INDEX["blend"]
MESHES = INDEX["meshes"]
SEED = ROOT / "Saved/library/seed.blend"
CATALOG = LIB.with_name("blender_assets.cats.txt")


def mark(asset, category, description, ids):
    asset.asset_mark()
    meta = asset.asset_data
    meta.catalog_id = ids[category]
    meta.description = description
    for label in ["Fredericksburg", category]:
        meta.tags.new(label)


def publish(mats, replace=False):
    """Seed a standalone library from the procedural definitions in build.py."""
    if LIB.exists() and not replace:
        raise FileExistsError("Library already published. Edit it directly or use --replace-library to reseed.")
    if LIB.exists():
        dest = SEED.parent / datetime.now().strftime("before-reseed-%Y%m%d-%H%M%S-%f")
        dest.mkdir(parents=True)
        for f in [LIB, CATALOG]:
            if f.is_file():
                shutil.copy2(f, dest)
    SEED.parent.mkdir(parents=True, exist_ok=True)
    LIB.parent.mkdir(parents=True, exist_ok=True)
    original = {n: "SM_C922_" + n.removeprefix("SM_") for n in MESHES}
    material_names = list(mats)
    blocks = set(mats.values()) | {bpy.data.meshes[n] for n in original.values()}
    bpy.data.libraries.write(str(SEED), blocks, compress=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with bpy.data.libraries.load(str(SEED), link=False) as (_, out):
        out.meshes = list(original.values())
        out.materials = material_names.copy()
    scene = bpy.context.scene
    scene.name = "Fredericksburg Architecture"
    scene.unit_settings.system = 'METRIC'
    groups = {}
    ids = {}
    for category in [*sorted(set(MESHES.values())), "Materials"]:
        ids[category] = str(uuid.uuid5(uuid.NAMESPACE_URL, "fredericksburg/architecture/" + category))
        if category != "Materials":
            groups[category] = bpy.data.collections.new(category)
            scene.collection.children.link(groups[category])
    CATALOG.write_text("VERSION 1\n\n" + "".join(f"{guid}:{k}:{k}\n" for k,guid in ids.items()),
                       encoding="utf8", newline="\n")
    for mat in out.materials:
        mark(mat, "Materials", f"{mat.name} · Exterior finish, Fredericksburg", ids)
        # A diffuse chip stays readable for materials without any users yet.
        p = mat.preview_ensure()
        p.image_size = (96,96)
        p.image_pixels_float = [v**(1/2.2) for v in mat.diffuse_color] * (96*96)
    for i, (name, category) in enumerate(MESHES.items()):
        mesh = bpy.data.meshes[original[name]]
        mesh.name = name
        obj = bpy.data.objects.new(name, mesh)
        groups[category].objects.link(obj)
        # Display the eight objects as an elevation. Local mesh pivots remain intact.
        x0,x1 = min(v.co.x for v in mesh.vertices), max(v.co.x for v in mesh.vertices)
        obj.location = ((i % 4 - 1.5)*3.65 - (x0+x1)/2, 0, 3.05 if i<4 else 0)
        mark(obj, category, f"{name[3:]} · Exterior study from 922–924 Caroline Street. Local front faces −Y.", ids)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                space = area.spaces.active
                space.shading.color_type = "MATERIAL"
                space.shading.show_cavity = True
                space.overlay.show_overlays = False
                view = space.region_3d
                view.view_perspective = "ORTHO"
                view.view_rotation = Vector((0,1,-.06)).to_track_quat("-Z","Y")
                view.view_location = (0,0,2.6)
                view.view_distance = 12.5
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(LIB), compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(LIB))
    assert {o.name for o in bpy.data.objects if o.asset_data} == set(MESHES)
    assert {m.name for m in bpy.data.materials if m.asset_data} == set(material_names)
    print("Verified library", LIB, len(MESHES), "objects,", len(material_names), "materials")


def link(material_names):
    if not LIB.exists():
        raise FileNotFoundError("First seed the missing library with build.py -- --publish-library")
    with bpy.data.libraries.load(str(LIB), link=True) as (src, dst):
        assert set(material_names) <= set(src.materials)
        assert set(MESHES) <= set(src.meshes)
        dst.meshes = list(MESHES)
        dst.materials = list(material_names)
    lib = dst.meshes[0].library
    assert all(m.library == lib and not m.is_missing for m in [*dst.meshes, *dst.materials])
    lib.filepath = "//" + LIB.relative_to(ROOT / "Art").as_posix()
    return {m.name:m for m in dst.materials}, {m.name:m for m in dst.meshes}
