"""Generate the reusable 922 Caroline building and its isolated 2B review level.

Run with Play stopped and edits saved. Only this building and its review
map are managed. The shared library and Phase 2B assets are read-only here.
"""
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import re

import unreal as u


ROOT = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
SOURCE = ROOT / "Art/Caroline922.json"
BASE = "/Game/Fredericksburg/Buildings/Caroline/922_924"
TEMPLATE = "/Game/MarketSquare/Greybox/L_MarketSquare_2B"
MAP = "/Game/MarketSquare/Caroline922/L_Caroline922_Review"
BP = "BP_922_Caroline"
OLD = {"SM_Alley_North", "SM_Caroline_North", "SM_William_Court"}
ASSETS = u.EditorAssetLibrary
TOOLS = u.AssetToolsHelpers.get_asset_tools()
LEVEL = u.get_editor_subsystem(u.LevelEditorSubsystem)
ACTORS = u.get_editor_subsystem(u.EditorActorSubsystem)
EDITOR = u.get_editor_subsystem(u.UnrealEditorSubsystem)
CATALOG = json.loads((ROOT / "data/library.json").read_bytes())
LIBRARY = CATALOG["unreal_root"]
SHARED = {name: f"{LIBRARY}/{category}/{name}" for name, category in CATALOG["meshes"].items()}
LIB_TAG = "Library_Source"
V, R = u.Vector, u.Rotator
TAG = "C922_Source"


def digest(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


def local(x, y, z):
    return V(100*x, -100*y, 100*z)


def identifier(name):
    return re.sub("[^A-Za-z0-9_]", "_", name)


def validate(data):
    keys = data["materials"]
    assert len({identifier(k).lower() for k in keys}) == len(keys) > 0
    for key, values in keys.items():
        assert len(values) == 5 and all(math.isfinite(v) for v in values), key
    names = {m["name"] for m in data["meshes"]}
    legacy = {"SM_C922_" + n[3:] for n in SHARED}
    if names & legacy:
        raise ValueError("Export Caroline922 with linked library meshes before importing")
    assert len({n.lower() for n in names}) == len(data["meshes"]) > 0
    for m in data["meshes"]:
        n = m["name"]
        assert (n in SHARED or n.startswith("SM_C922_")) and identifier(n) == n, n
        assert set(m["materials"]) <= keys.keys(), n
        assert len(m["faces"]) == len(m["slots"]) > 0, n
        assert all(0 <= i < len(m["materials"]) for i in m["slots"]), n
        assert all(len(p) == 3 and all(math.isfinite(a) for a in p) for p in m["vertices"]), n
        assert all(len(set(t)) == len(t) == 3 and min(t) >= 0 and max(t) < len(m["vertices"])
                   for t in m["faces"]), n
    items = data["instances"]
    assert len({identifier(i["name"]).lower() for i in items}) == len(items) > 0
    for item in items:
        assert item["mesh"] in names and len(item["position"]) == 3
        assert all(math.isfinite(a) for a in [*item["position"], item["yaw"]])


def load(name):
    path = BASE + "/" + name
    if not ASSETS.does_asset_exist(path):
        return None
    obj = ASSETS.load_asset(path)
    assert obj and obj.get_path_name().split(".")[0] == path, f"Refusing redirected asset {path}"
    return obj


def save(asset, sig):
    assert asset.get_path_name().startswith(BASE + "/"), asset
    ASSETS.set_metadata_tag(asset, TAG, sig)
    assert ASSETS.save_loaded_asset(asset, False), asset.get_name()


def mesh_path(name):
    return SHARED.get(name, BASE + "/" + name)


def published(path, cls, signature):
    """Resolve only the canonical asset. Never write to a shared package."""
    obj = ASSETS.load_asset(path) if ASSETS.does_asset_exist(path) else None
    if not isinstance(obj, cls) or obj.get_path_name().split(".")[0] != path:
        raise RuntimeError(f"Missing or redirected library asset {path}")
    if ASSETS.get_metadata_tag(obj, LIB_TAG) != signature:
        raise RuntimeError(f"Source differs from the published library version of {path}. "
                           "Review the change separately before importing this building.")
    return obj


def library(data):
    """Check every library dependency before any building assets are written."""
    folder = LIBRARY + "/Materials/"
    master = published(folder + "M_Surface", u.Material, "surface-v1")
    palette = {}
    for key, params in data["materials"].items():
        mat = published(folder + "MI_" + identifier(key), u.MaterialInstanceConstant, digest(params))
        assert mat.get_editor_property("parent") == master, key
        palette[key] = mat
    meshes = {m["name"]: published(SHARED[m["name"]], u.StaticMesh, digest(m))
              for m in data["meshes"] if m["name"] in SHARED}
    return palette, meshes


def static_mesh(record, palette):
    name = record["name"]
    assert name.startswith("SM_C922_") and name not in SHARED, name
    sig = digest(record)
    asset = load(name)
    changed = not asset or ASSETS.get_metadata_tag(asset, TAG) != sig
    # Compact unused source slots and preserve the remaining material order.
    used = sorted(set(record["slots"]))
    mats = [palette[record["materials"][i]] for i in used]
    if changed:
        buf = u.GeometryScriptSimpleMeshBuffers()
        buf.vertices = [local(*v) for v in record["vertices"]]
        buf.uv0 = [u.Vector2D(x + .37*z, y + .53*z) for x,y,z in record["vertices"]]
        # GeometryCore's winding convention compensates for the reflected Y axis.
        buf.triangles = [u.IntVector(*tri) for tri in record["faces"]]
        mesh = u.DynamicMesh()
        mesh.append_buffers_to_mesh(buf)
        assert mesh.get_triangle_count() == len(record["faces"]), name
        if len(mats) > 1:
            mesh.enable_material_i_ds()
            remap = {old: new for new, old in enumerate(used)}
            slots = [remap[i] for i in record["slots"]]
            if hasattr(mesh, "set_all_triangle_material_i_ds"):
                mesh.set_all_triangle_material_i_ds(u.GeometryScript_List.convert_array_to_index_list(slots))
            else:
                for i, slot in enumerate(slots):
                    if slot:
                        assert mesh.set_triangle_material_id(i, slot, True)[1], name
        mesh.set_per_face_normals()
        if asset:
            opts = u.GeometryScriptCopyMeshToAssetOptions()
            opts.enable_recompute_normals = False
            opts.replace_materials = True
            opts.new_materials = mats
            _, result = u.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(
                mesh, asset, opts, u.GeometryScriptMeshWriteLOD())
        else:
            opts = u.GeometryScriptCreateNewStaticMeshAssetOptions()
            opts.enable_recompute_normals = False
            opts.enable_collision = True
            opts.collision_mode = u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
            asset, result = u.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(
                mesh, BASE + "/" + name, opts)
        assert result == u.GeometryScriptOutcomePins.SUCCESS, name
        for i, mat in enumerate(mats):
            if i >= len(asset.get_editor_property("static_materials")):
                asset.add_material(mat)
            asset.set_material(i, mat)
        save(asset, sig)
    assert asset.get_num_triangles(0) == len(record["faces"]), name
    assert asset.get_num_sections(0) == len(mats), (name, asset.get_num_sections(0), len(mats))
    assert all(asset.get_material(i) == mat for i, mat in enumerate(mats)), name
    return asset, changed


def blueprint(items, meshes):
    bp = load(BP)
    if not bp:
        factory = u.BlueprintFactory()
        factory.set_editor_property("parent_class", u.Actor)
        bp = TOOLS.create_asset(BP, BASE, u.Blueprint, factory)
    sig = digest(items)
    if ASSETS.get_metadata_tag(bp, TAG) == sig:
        return bp.generated_class()
    subsystem = u.get_engine_subsystem(u.SubobjectDataSubsystem)
    lib = u.SubobjectDataBlueprintFunctionLibrary

    def gather():
        handles = subsystem.k2_gather_subobject_data_for_blueprint(bp)
        components = [(h, lib.get_data(h)) for h in handles if lib.is_scene_component(lib.get_data(h))]
        root = next(h for h, data in components if lib.is_default_scene_root(data) or lib.is_root_component(data))
        return root, {str(lib.get_variable_name(d)): h for h, d in components}

    def template(handle):
        data = lib.get_data(handle)
        # Default roots can be exposed only as templates. Never fall back to
        # editing an inherited or instanced component outside this Blueprint.
        component = lib.get_object_for_blueprint(data, bp) or lib.get_object(data)
        assert component and component.get_path_name().startswith(BASE + "/" + BP + "."), component
        return component

    root, existing = gather()
    template(root).set_mobility(u.ComponentMobility.STATIC)
    expected = {"C922_" + identifier(item["name"]): item for item in items}
    for name in expected:
        if name not in existing:
            params = u.AddNewSubobjectParams(parent_handle=root, new_class=u.StaticMeshComponent,
                                             blueprint_context=bp)
            handle, reason = subsystem.add_new_subobject(params)
            assert lib.is_handle_valid(handle), str(reason)
            assert subsystem.rename_subobject(handle, u.Text(name)), name
            # Structural changes can regenerate component templates.
            root, existing = gather()
    for name, handle in existing.items():
        if not name.startswith("C922_"):
            continue
        component = template(handle)
        assert isinstance(component, u.StaticMeshComponent), name
        if name not in expected:
            # Preserve obsolete generated components without leaving old geometry.
            component.set_static_mesh(None)
            continue
        item = expected[name]
        component.set_mobility(u.ComponentMobility.STATIC)
        component.set_static_mesh(meshes[item["mesh"]])
        component.set_editor_property("relative_location", local(*item["position"]))
        component.set_editor_property("relative_rotation", R(yaw=-item["yaw"]))
        component.set_collision_profile_name("BlockAll")
    assert expected.keys() <= existing.keys()
    assert u.BlueprintEditorLibrary.compile_blueprint(bp), BP
    save(bp, sig)
    return bp.generated_class()


def review_level():
    if LEVEL.is_in_play_in_editor() or EDITOR.get_game_world():
        raise RuntimeError("Stop PIE before importing Caroline 922")
    io = u.EditorLoadingAndSavingUtils
    dirty = [p.get_name() for p in [*io.get_dirty_map_packages(), *io.get_dirty_content_packages()]]
    if dirty:
        raise RuntimeError("Save current changes before importing: " + str(dirty))
    if EDITOR.get_editor_world().get_path_name().split(".")[0] != MAP:
        if ASSETS.does_asset_exist(MAP):
            assert LEVEL.load_level(MAP), MAP
        else:
            assert LEVEL.new_level_from_template(MAP, TEMPLATE), MAP
    assert EDITOR.get_editor_world().get_path_name().split(".")[0] == MAP


def place(cls, items):
    assert EDITOR.get_editor_world().get_path_name().split(".")[0] == MAP
    actors = ACTORS.get_all_level_actors()
    labels = Counter(a.get_actor_label() for a in actors)
    assert labels["MS_Walker"] == 1 and labels[BP] <= 1, "Unexpected review actors"
    obsolete = [a for a in actors if a.get_actor_label() in OLD]
    assert (not obsolete and labels[BP]) or all(labels[k] == 1 for k in OLD), OLD
    for a in obsolete:
        assert isinstance(a, u.StaticMeshActor)
        assert a.static_mesh_component.static_mesh.get_name() == a.get_actor_label()
    x, y = 9.21, 37.54
    pos = V(100*(-2*x+y)/math.sqrt(5), 100*(x+2*y)/math.sqrt(5), 100*(12.08-10))
    rot = R(yaw=-116.565051)
    actor = next((a for a in actors if a.get_actor_label() == BP), None)
    if not actor:
        actor = ACTORS.spawn_actor_from_class(cls, pos, rot)
        actor.set_actor_label(BP)
        actor.set_folder_path("3A")
    assert actor.get_class() == cls
    # Preserve the saved level on a no-op import. Flag manual placement edits.
    assert (actor.get_actor_scale3d()-V(1,1,1)).length() < .001
    assert abs(actor.get_actor_rotation().pitch) + abs(actor.get_actor_rotation().roll) < .01
    assert (actor.get_actor_location()-pos).length() < .1
    assert abs((actor.get_actor_rotation().yaw-rot.yaw+180) % 360 - 180) < .01
    parts = actor.get_components_by_class(u.StaticMeshComponent)
    placed = [(p.static_mesh.get_path_name().split(".")[0], p.get_editor_property("relative_location"),
               p.get_editor_property("relative_rotation").yaw) for p in parts if p.static_mesh]
    assert len(placed) == len(items), (len(placed), len(items))
    for item in items:
        target = local(*item["position"])
        match = next((i for i, (name, offset, yaw) in enumerate(placed)
                      if name == mesh_path(item["mesh"]) and (offset-target).length() < .1 and
                      abs((yaw+item["yaw"]+180) % 360 - 180) < .01), None)
        assert match is not None, item["name"]
        placed.pop(match)
    for a in obsolete:
        assert ACTORS.destroy_actor(a)
    ACTORS.select_nothing()
    remaining = Counter(a.get_actor_label() for a in ACTORS.get_all_level_actors())
    assert remaining == (labels - Counter(OLD) - Counter([BP])) + Counter([BP])
    EDITOR.set_level_viewport_camera_info(V(2465.041, 3478.875, 428.000), R(yaw=-176.0321, pitch=5.3041))
    if u.EditorLoadingAndSavingUtils.get_dirty_map_packages():
        assert LEVEL.save_current_level(), MAP


def run():
    data = json.loads(SOURCE.read_bytes())
    validate(data)
    review_level()
    palette, meshes = library(data)
    shared_count = len(meshes)
    updated = []
    for record in data["meshes"]:
        if record["name"] in SHARED:
            continue
        asset, changed = static_mesh(record, palette)
        meshes[record["name"]] = asset
        if changed:
            updated.append(record["name"])
    cls = blueprint(data["instances"], meshes)
    place(cls, data["instances"])
    result = dict(map=MAP, actor=BP, meshes=len(meshes), materials=len(palette),
                  shared_meshes=shared_count, updated=len(updated), components=len(data["instances"]),
                  triangles=sum(len(m["faces"]) for m in data["meshes"]))
    u.log("MS_3A_IMPORT_OK " + json.dumps(result))
    return result


if __name__ == "__main__":
    run()
