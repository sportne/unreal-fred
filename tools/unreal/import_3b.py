"""Build the isolated 3B pilot. Run in the UE editor with edits saved and Play stopped.

The existing 3A map, actor and library stay read-only. UV0 is exported in UE
convention. The color texture's alpha is linear roughness; the normal map is +Y
(DirectX), already prepared for Unreal. No extra brick or collision layers.
"""
import hashlib
import importlib.util
import json
import math
from pathlib import Path

import unreal as u


ROOT = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
SOURCE = ROOT / "Art/Phase3B/Caroline922.json"
BASE = "/Game/Fredericksburg/Buildings/Caroline/922_924/Phase3B"
MASONRY = "/Game/Fredericksburg/Library/Masonry/CarolineBrick"
MAP = "/Game/MarketSquare/Caroline922/L_Caroline922_3B"
BP = "BP_922_Caroline_3B"
WALLS = {"SM_C922_" + part for part in ("AlleyShell", "SquareElevation", "InfillLoading", "InfillUpper")}
REMOVED = "SM_C922_RunningBond"
ASSETS = u.EditorAssetLibrary
TOOLS = u.AssetToolsHelpers.get_asset_tools()
MEL = u.MaterialEditingLibrary
TAG = "BrickField_Source"


def script(name):
    path = ROOT / "tools/unreal" / (name + ".py")
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def prepare():
    """Resolve all unchanged dependencies by exact path and verify source signatures."""
    model = script("import_3a")
    old = json.loads(model.SOURCE.read_bytes())
    data = json.loads(SOURCE.read_bytes())
    model.validate(data)
    palette, meshes = model.library(old)
    original = {r["name"]: r for r in old["meshes"]}
    assert set(original) - {REMOVED} == {r["name"] for r in data["meshes"]}
    assert data["instances"] == [i for i in old["instances"] if i["mesh"] != REMOVED]
    assert all(old["materials"][k] == v for k, v in data["materials"].items() if k != "BrickField")
    for record in data["meshes"]:
        name = record["name"]
        if name in WALLS:
            assert "BrickField" in record["materials"]
            assert len(record["uv0"]) == len(record["vertices"])
            assert all(len(uv) == 2 and all(math.isfinite(v) for v in uv) for uv in record["uv0"])
            continue
        assert record == original[name], name
        if name not in meshes:
            mesh = model.load(name)
            assert mesh and ASSETS.get_metadata_tag(mesh, model.TAG) == model.digest(record), name
            meshes[name] = mesh
            model.SHARED[name] = model.BASE + "/" + name
    # Reuse 3A's component generation and placement in a private module instance.
    model.BASE, model.BP, model.MAP = BASE, BP, MAP
    return model, data, palette, meshes


def existing(name, cls):
    path = MASONRY + "/" + name
    if not ASSETS.does_asset_exist(path):
        return None
    obj = ASSETS.load_asset(path)
    assert isinstance(obj, cls) and obj.get_path_name().split(".")[0] == path, path
    return obj


def save(obj, sig):
    assert obj.get_path_name().startswith(MASONRY + "/")
    ASSETS.set_metadata_tag(obj, TAG, sig)
    assert ASSETS.save_loaded_asset(obj, False)


def texture(normal):
    name = "T_BrickField_N" if normal else "T_BrickField_C"
    src = SOURCE.with_name(name + ".png")
    sig = hashlib.sha256(src.read_bytes()).hexdigest()
    tex = existing(name, u.Texture2D)
    if not tex or ASSETS.get_metadata_tag(tex, TAG) != sig:
        task = u.AssetImportTask()
        task.set_editor_property("filename", str(src))
        task.set_editor_property("destination_path", MASONRY)
        task.set_editor_property("automated", True)
        task.set_editor_property("replace_existing", True)
        task.set_editor_property("save", False)
        TOOLS.import_asset_tasks([task])
        tex, = task.get_objects()
        assert tex == existing(name, u.Texture2D)
        compression = u.TextureCompressionSettings
        tex.set_editor_property("compression_settings", compression.TC_NORMALMAP if normal else compression.TC_DEFAULT)
        tex.set_editor_property("srgb", not normal)
        tex.set_editor_property("flip_green_channel", False)
        tex.set_editor_property("never_stream", False)
        if not normal:
            tex.set_editor_property("compression_no_alpha", False)
        save(tex, sig)
    assert tex.blueprint_get_size_x() == tex.blueprint_get_size_y() == 1024
    return tex


def material():
    color, normal = texture(False), texture(True)
    name, sig = "M_BrickField", "uv0-color-a-roughness-dx-v1"
    mat = existing(name, u.Material)
    if not mat:
        mat = TOOLS.create_asset(name, MASONRY, u.Material, u.MaterialFactoryNew())
    if ASSETS.get_metadata_tag(mat, TAG) != sig:
        MEL.delete_all_material_expressions(mat)
        st, mp = u.MaterialSamplerType, u.MaterialProperty
        for tex, y, sampler, target in (
            (color, -320, st.SAMPLERTYPE_COLOR, mp.MP_BASE_COLOR),
            (normal, 80, st.SAMPLERTYPE_NORMAL, mp.MP_NORMAL),
        ):
            sample = MEL.create_material_expression(mat, u.MaterialExpressionTextureSample, -440, y)
            sample.set_editor_property("texture", tex)
            sample.set_editor_property("sampler_type", sampler)
            assert MEL.connect_material_property(sample, "RGB", target)
            if tex == color:
                assert MEL.connect_material_property(sample, "A", mp.MP_ROUGHNESS)
        MEL.recompile_material(mat)
        save(mat, sig)
    return mat


def wall(model, record, palette):
    name = record["name"]
    assert name in WALLS
    sig = model.digest(record)
    asset = model.load(name)
    used = sorted(set(record["slots"]))
    mats = [palette[record["materials"][i]] for i in used]
    changed = not asset or ASSETS.get_metadata_tag(asset, model.TAG) != sig
    if changed:
        buf = u.GeometryScriptSimpleMeshBuffers()
        buf.vertices = [model.local(*v) for v in record["vertices"]]
        buf.uv0 = [u.Vector2D(*uv) for uv in record["uv0"]]
        if "normals" in record:
            buf.normals = [u.Vector(x, -y, z) for x, y, z in record["normals"]]
        buf.triangles = [u.IntVector(*tri) for tri in record["faces"]]
        mesh = u.DynamicMesh()
        mesh.append_buffers_to_mesh(buf)
        assert mesh.get_triangle_count() == len(record["faces"])
        mesh.enable_material_i_ds()
        remap = {slot: i for i, slot in enumerate(used)}
        for i, slot in enumerate(record["slots"]):
            if remap[slot]:
                assert mesh.set_triangle_material_id(i, remap[slot], True)[1]
        if "normals" not in record:
            mesh.set_per_face_normals()
        if asset:
            opts = u.GeometryScriptCopyMeshToAssetOptions()
            if "normals" in record:
                opts.enable_recompute_normals = False
            opts.enable_recompute_tangents = True
            opts.replace_materials = True
            opts.new_materials = mats
            _, result = u.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(
                mesh, asset, opts, u.GeometryScriptMeshWriteLOD())
        else:
            opts = u.GeometryScriptCreateNewStaticMeshAssetOptions()
            if "normals" in record:
                opts.enable_recompute_normals = False
            opts.enable_recompute_tangents = True
            opts.enable_collision = True
            opts.collision_mode = u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
            asset, result = u.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(
                mesh, BASE + "/" + name, opts)
        assert result == u.GeometryScriptOutcomePins.SUCCESS, name
        for i, mat in enumerate(mats):
            if i >= len(asset.get_editor_property("static_materials")):
                asset.add_material(mat)
            asset.set_material(i, mat)
    # A 40 m wall spans 16 repeats. Half-float UVs lose mortar-scale detail here.
    editor = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
    settings = editor.get_lod_build_settings(asset, 0)
    if not settings.get_editor_property("use_full_precision_u_vs"):
        settings.set_editor_property("use_full_precision_u_vs", True)
        editor.set_lod_build_settings(asset, 0, settings)
        changed = True
    if changed:
        model.save(asset, sig)
    assert asset.get_num_triangles(0) == len(record["faces"])
    assert asset.get_num_sections(0) == len(mats)
    assert all(asset.get_material(i) == mat for i, mat in enumerate(mats))
    return asset, changed


def run():
    model, data, palette, meshes = prepare()
    model.review_level()
    palette["BrickField"] = material()
    changed = []
    for record in data["meshes"]:
        name = record["name"]
        if name in WALLS:
            meshes[name], updated = wall(model, record, palette)
            if updated:
                changed.append(name)
    cls = model.blueprint(data["instances"], meshes)
    # A mesh rebuild can mark its owning Blueprint dirty without changing the
    # component list. Save only our managed actor if that happened.
    bp = model.load(BP)
    if any(pkg.get_name() == BASE + "/" + BP for pkg in u.EditorLoadingAndSavingUtils.get_dirty_content_packages()):
        assert ASSETS.save_loaded_asset(bp, False)
    model.place(cls, data["instances"])
    result = dict(map=MAP, actor=BP, meshes=len(meshes), changed=changed, components=len(data["instances"]))
    u.log("MS_3B_IMPORT_OK " + json.dumps(result))
    return result


if __name__ == "__main__":
    run()
