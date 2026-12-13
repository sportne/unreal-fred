"""Build the 3H hardscape and six reusable material assets in Blender 5.2.

Generate the transfer with build.py and the surface maps with pavers.py and
masonry.py. Run blender -b --factory-startup --python-exit-code 1 -P tools/phase3h/blender.py
to replace the generated scene. Keep edits in a separate copy before rebuilding.
The Unreal importer and this editable assembly share the same input transfer.
"""
import hashlib
import json
from math import sqrt
from pathlib import Path

import bpy
from mathutils import Vector
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "Saved/phase3h/site/hardscape.json"
TARGET = ROOT / "Art/MarketSquare/MarketSquare.blend"
REPORT = ROOT / "Saved/phase3h/blender/validation.json"
SURFACES = {
    "MS_Panel": (2.61, 2.61, "Herringbone with a straight clay paver border"),
    "MS_Cobble": (2.79, 2.79, "Irregular gray granite setts in eighteen rows"),
    "MS_Soil": (2.61, 2.61, "Tree well with two brick rims around a 1.90 m mulched opening"),
    "MS_Brick": (2.40, 1.92, "Running bond on risers. Use a 2.40 m square for paving."),
    "MS_Stone": (3.60, 2.48, "Cut stone. Scale the eight rows to match the tread depth."),
    "MS_Walk": (4.00, 4.00, "Concrete walk with two metre panels"),
}
GROUPS = {
    "01  Court": ("SM_MarketPanels", "SM_MarketFloor", "SM_MarketSoil"),
    "02  Seating and stairs": ("SM_MarketTiers", "SM_Stairs_Terrace",
                               "SM_MarketUpperSteps", "SM_MarketLanding"),
    "03  Approaches": ("SM_Square", "SM_ChurchCobbles", "SM_ChurchPassage",
                       "SM_ChurchThreshold", "SM_WilliamBeds", "SM_Stairs_North"),
}


def material(key):
    width, height, note = SURFACES[key]
    mat = bpy.data.materials.new(key)
    mat.asset_mark()
    mat.asset_data.description = f"{note}  ·  {width:.2f} × {height:.2f} m"
    mat.asset_data.tags.new("Market Square")
    mat.asset_data.tags.new("Hardscape")
    mat["tile_width_m"] = width
    mat["tile_height_m"] = height
    mat["source"] = "Original procedural surface. Scale and wear estimated from visual references."
    tree = mat.node_tree
    bs = tree.nodes["Principled BSDF"]
    bs.location = (0, 330)
    tree.nodes["Material Output"].location = (360, 330)

    def texture(code, space, y):
        image = bpy.data.images.load(str(TARGET.parent / "Surfaces" / f"T_{key}_{code}.png"))
        image.colorspace_settings.name = space
        image.alpha_mode = 'CHANNEL_PACKED'
        node = tree.nodes.new("ShaderNodeTexImage")
        node.location = (-1070, y)
        node.image = image
        return node

    color = texture("C", "sRGB", 330)
    color.label = "Base color · roughness in alpha"
    normal = texture("N", "Non-Color", -20)
    flip = tree.nodes.new("ShaderNodeVectorMath")
    flip.location = (-730, -20)
    flip.operation = "MULTIPLY_ADD"
    flip.inputs[1].default_value = (1, -1, 1)
    flip.inputs[2].default_value = (0, 1, 0)
    flip.label = "DirectX to OpenGL"
    relief = tree.nodes.new("ShaderNodeNormalMap")
    relief.location = (-430, -20)
    tree.links.new(color.outputs["Color"], bs.inputs["Base Color"])
    tree.links.new(color.outputs["Alpha"], bs.inputs["Roughness"])
    tree.links.new(normal.outputs["Color"], flip.inputs[0])
    tree.links.new(flip.outputs[0], relief.inputs["Color"])
    tree.links.new(relief.outputs["Normal"], bs.inputs["Normal"])
    # Workbench's texture display uses the active image node.
    tree.nodes.active = color
    pixels = np.empty(1024 * 1024 * 4, dtype=np.float32)
    color.image.pixels.foreach_get(pixels)
    rgba = pixels.reshape(256, 4, 256, 4, 4).mean(axis=(1, 3))
    rgba[:, :, 3] = 1.0
    mat.diffuse_color = rgba.mean(axis=(0, 1))
    preview = mat.preview_ensure()
    preview.image_size = (256, 256)
    preview.image_pixels_float = rgba.ravel()
    return mat


def build(data, digest):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    scene.name = "Market Square · Hardscape"
    scene.unit_settings.system = "METRIC"
    scene["transfer_sha256"] = digest
    scene["coordinates"] = "East, north and NAVD 88 height in metres from the project grid"
    scene["source"] = "3G surface geometry. USGS 3DEP 2022 public domain and VGIN 2026 CC0."
    mats = {key: material(key) for key in data["materials"]}
    records = {row["name"]: row for row in data["meshes"]}
    for name, objects in GROUPS.items():
        group = bpy.data.collections.new(name)
        scene.collection.children.link(group)
        for label in objects:
            row = records.pop(label)
            mesh = bpy.data.meshes.new(label)
            mesh.from_pydata(row["vertices"], [], row["faces"])
            mesh.update()
            assert not mesh.validate(), label
            coords = mesh.uv_layers.new(name="UVMap")
            for loop in mesh.loops:
                u, v = row["uv0"][loop.vertex_index]
                coords.uv[loop.index].vector = (u, 1 - v)
            for key in row["materials"]:
                mesh.materials.append(mats[key])
            assert len(row["slots"]) == len(mesh.polygons)
            for face, slot in zip(mesh.polygons, row["slots"]):
                face.material_index = slot
            obj = bpy.data.objects.new(label, mesh)
            obj["unreal_collision"] = row["collision"]
            group.objects.link(obj)
    assert not records
    # Look uphill from the open end, with the church to the left.
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            view = area.spaces.active
            region = view.region_3d
            region.view_rotation = Vector((-2, -1, -3.6)).to_track_quat('-Z', 'Y')
            region.view_location = ((-2 * 69 + 38) / sqrt(5), (-69 - 2 * 38) / sqrt(5), 16)
            region.view_distance = 46
            view.shading.type = "SOLID"
            view.shading.color_type = "TEXTURE"
            view.overlay.show_overlays = False
    bpy.ops.wm.save_as_mainfile(filepath=str(TARGET), relative_remap=True)


def verify(data, digest):
    bpy.ops.wm.open_mainfile(filepath=str(TARGET))
    scene = bpy.context.scene
    assert scene["transfer_sha256"] == digest
    assert len(scene.objects) == len(data["meshes"])
    assert len(bpy.data.materials) == len(SURFACES)
    paths = []
    for key in SURFACES:
        mat = bpy.data.materials[key]
        assert mat.asset_data and tuple(mat.preview.image_size) == (256, 256)
        tree = mat.node_tree
        assert len(tree.links) == 6 and tree.nodes.active.image.name == f"T_{key}_C.png"
        for code, space in (("C", "sRGB"), ("N", "Non-Color")):
            image = bpy.data.images[f"T_{key}_{code}.png"]
            assert image.filepath.startswith("//") and not image.packed_file
            assert image.alpha_mode == 'CHANNEL_PACKED' and image.colorspace_settings.name == space
            assert Path(bpy.path.abspath(image.filepath)).is_file() and tuple(image.size) == (1024, 1024)
            paths.append(image.filepath)
    position_error = uv_error = 0.
    count = 0
    sections = 0
    for row in data["meshes"]:
        obj = scene.objects[row["name"]]
        mesh = obj.data
        assert obj.matrix_world.is_identity and obj["unreal_collision"] == row["collision"]
        assert [m.name for m in mesh.materials] == row["materials"]
        indices = [face.material_index for face in mesh.polygons]
        assert indices == row["slots"]
        sections += len(mesh.materials)
        if row["name"] == "SM_MarketPanels":
            panels = {m.name: indices.count(i) for i,m in enumerate(mesh.materials)}
            assert panels == {"MS_Panel": 966, "MS_Soil": 448}
        assert [list(p.vertices) for p in mesh.polygons] == row["faces"]
        count += len(mesh.polygons)
        vertices = np.array([list(v.co) for v in mesh.vertices])
        position_error = max(position_error, np.abs(vertices - row["vertices"]).max())
        coords = np.array([list(p.vector) for p in mesh.uv_layers.active.uv])
        coords[:, 1] = 1 - coords[:, 1]
        wanted = np.array(row["uv0"])[np.ravel(row["faces"])]
        uv_error = max(uv_error, np.abs(coords - wanted).max())
    assert position_error < 1e-5 and uv_error < 1e-6
    assert sections == 14
    result = dict(blender=bpy.app.version_string, transfer_sha256=digest, meshes=len(scene.objects),
                  sections=sections, panel_triangles_by_material=panels,
                  triangles=count, material_assets=list(SURFACES), relative_images=paths,
                  max_vertex_delta_m=float(position_error), max_uv_delta=float(uv_error))
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(result, indent=2))
    print(result)


if __name__ == "__main__":
    payload = SOURCE.read_bytes()
    transfer = json.loads(payload)
    signature = hashlib.sha256(payload).hexdigest()
    build(transfer, signature)
    verify(transfer, signature)
