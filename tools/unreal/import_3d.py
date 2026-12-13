"""Import the Old Town Hall exterior into a separate copy of Phase 3B.

From the project root, regenerate the Blender 5.2 assembly, maps and transfer:
    blender -b --factory-startup --python-exit-code 1 -P tools/phase3d/build.py

In UE 5.9 stop Play, save edits and use Execute Python Script on
tools/unreal/import_3d.py, then tools/unreal/check_3d.py with the editor visible.
The first import requires L_Caroline922_3B and the published material library.
Later imports reuse L_OldTownHall_3D. To inherit a changed 3B template,
back up any local changes and rebuild from a fresh copy of that level.
Only the generated museum packages and new level are written.
"""
from collections import Counter
import hashlib
import importlib.util
import json
import math
from pathlib import Path

import unreal as u


ROOT = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
SOURCE = ROOT / "Art/OldTownHall/OldTownHall.json"
BASE = "/Game/Fredericksburg/Buildings/OldTownHall"
CAROLINE = "/Game/Fredericksburg/Buildings/Caroline/922_924/Phase3B"
BP = "BP_OldTownHall_3D"
MAP = "/Game/MarketSquare/OldTownHall/L_OldTownHall_3D"
OLD = {"SM_Museum_" + n for n in ("North", "Center", "South", "Stack_North",
       "Stack_South", "Stack_Center_N", "Stack_Center_S")}
OLD.update(("SM_Arcade", "SM_Coping", "SM_Infill", "SM_Recess"))
MAP_KEYS = ("OTH_Brick", "OTH_Flemish", "OTH_Aquia", "OTH_Ashlar", "OTH_SlateField")
TAG = "OldTownHall_Source"
ASSETS = u.EditorAssetLibrary
MEL = u.MaterialEditingLibrary
V, R = u.Vector, u.Rotator


def helpers():
    # Load isolated importer modules so asset paths and ownership tags
    # are scoped to this building. Reuse the same UV0 mesh transfer.
    spec = importlib.util.spec_from_file_location("caroline", ROOT / "tools/unreal/import_3b.py")
    pilot = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(pilot)
    model = pilot.script("import_3a")
    model.TEMPLATE = pilot.MAP
    model.BASE, model.MAP, model.BP, model.TAG = BASE, MAP, BP, TAG
    pilot.BASE = BASE
    return model, pilot


def street(u_m, v_m, z):
    return V(100 * (-2*u_m+v_m)/math.sqrt(5), 100 * (u_m+2*v_m)/math.sqrt(5), 100 * (z-10))


def prepare():
    model, pilot = helpers()
    data = json.loads(SOURCE.read_bytes())
    assert len(data["origin"]) == 3 and all(math.isfinite(x) for x in data["origin"])
    assert set(data["materials"]) >= set(MAP_KEYS)
    assert len(data["sample"]["bay_centers"]) == 8 and len(data["sample"]["door_z"]) == 2
    assert data["sample"]["door_bays"] == [3, 6]
    for key in MAP_KEYS:
        for suffix in ("_C.png", "_N.png"):
            assert SOURCE.with_name("T_" + key + suffix).is_file()
    records = data["meshes"]
    pilot.WALLS = {m["name"] for m in records}
    assert len({n.lower() for n in pilot.WALLS}) == len(records) > 0
    for m in records:
        name = m["name"]
        assert name.startswith("SM_OTH_") and name == model.identifier(name)
        assert set(m["materials"]) <= data["materials"].keys(), name
        assert len(m["faces"]) == len(m["slots"]) > 0
        assert all(0 <= i < len(m["materials"]) for i in m["slots"])
        assert len(m["vertices"]) == len(m["uv0"])
        for key, size in (("vertices", 3), ("uv0", 2)):
            assert all(len(p) == size and all(math.isfinite(a) for a in p) for p in m[key])
        assert all(len(set(t)) == len(t) == 3 and min(t) >= 0 and max(t) < len(m["vertices"])
                   for t in m["faces"])
    items = data["instances"]
    assert len({model.identifier(i["name"]).lower() for i in items}) == len(items) > 0
    assert {i["mesh"] for i in items} == pilot.WALLS
    placements = Counter(i["mesh"] for i in items)
    assert placements["SM_OTH_AquiaArch"] == 8
    assert placements["SM_OTH_RoundHeadSash"] == 6
    assert placements["SM_OTH_PanelDoor"] == 2
    assert placements["SM_OTH_ArcadePull"] == 1
    assert placements["SM_OTH_StreetSash"] == 13
    assert placements["SM_OTH_WingDoor"] == 2
    for name in ("StreetDoor", "NorthEnd", "SouthEnd", "NorthUpperGable",
                 "SouthUpperGable", "Awning", "StreetSteps", "StreetIron"):
        assert placements["SM_OTH_" + name] == 1, name
    for item in items:
        assert len(item["position"]) == 3
        assert all(math.isfinite(a) for a in [*item["position"], item["yaw"]])
    assert all(k == model.identifier(k) and len(v) == 5 and all(math.isfinite(x) for x in v)
               for k, v in data["materials"].items())
    linked = {k: v for k, v in data["materials"].items() if not k.startswith("OTH_")}
    palette, _ = model.library(dict(materials=linked, meshes=[]))
    return model, pilot, data, palette


def texture(model, key, normal):
    name = "T_" + key + ("_N" if normal else "_C")
    source = SOURCE.with_name(name + ".png")
    sig = hashlib.sha256(source.read_bytes()).hexdigest()
    tex = model.load(name)
    if not tex or ASSETS.get_metadata_tag(tex, TAG) != sig:
        task = u.AssetImportTask()
        task.set_editor_property("filename", str(source))
        task.set_editor_property("destination_path", BASE)
        task.set_editor_property("automated", True)
        task.set_editor_property("replace_existing", True)
        task.set_editor_property("save", False)
        model.TOOLS.import_asset_tasks([task])
        tex, = task.get_objects()
        assert tex == model.load(name) and isinstance(tex, u.Texture2D)
        compression = u.TextureCompressionSettings
        tex.set_editor_property("compression_settings", compression.TC_NORMALMAP if normal else compression.TC_DEFAULT)
        tex.set_editor_property("srgb", not normal)
        tex.set_editor_property("flip_green_channel", False)
        tex.set_editor_property("never_stream", False)
        if not normal:
            tex.set_editor_property("compression_no_alpha", False)
        model.save(tex, sig)
    assert tex.blueprint_get_size_x() == tex.blueprint_get_size_y() == 1024
    return tex


def masonry(model, key):
    color, normal = texture(model, key, False), texture(model, key, True)
    name, sig = "M_" + key, "uv0-color-a-roughness-dx-v1"
    mat = model.load(name)
    if not mat:
        mat = model.TOOLS.create_asset(name, BASE, u.Material, u.MaterialFactoryNew())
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
        model.save(mat, sig)
    return mat


def finish(model, key, values):
    parent = model.published(model.LIBRARY + "/Materials/M_Surface", u.Material, "surface-v1")
    name, sig = "MI_" + key, model.digest(values)
    mat = model.load(name)
    if not mat:
        mat = model.TOOLS.create_asset(name, BASE, u.MaterialInstanceConstant, u.MaterialInstanceConstantFactoryNew())
    if ASSETS.get_metadata_tag(mat, TAG) != sig:
        MEL.set_material_instance_parent(mat, parent)
        assert MEL.set_material_instance_vector_parameter_value(mat, "Tint", u.LinearColor(*values[:3], 1))
        assert MEL.set_material_instance_scalar_parameter_value(mat, "Rough", values[3])
        assert MEL.set_material_instance_scalar_parameter_value(mat, "Metal", values[4])
        MEL.update_material_instance(mat)
        model.save(mat, sig)
    assert mat.get_editor_property("parent") == parent
    return mat


def assembly(model, items, meshes):
    """Own editable placements on a single static actor with stable component names."""
    bp, sig = model.load(BP), model.digest(items)
    if not bp:
        factory = u.BlueprintFactory()
        factory.set_editor_property("parent_class", u.Actor)
        bp = model.TOOLS.create_asset(BP, BASE, u.Blueprint, factory)
    if ASSETS.get_metadata_tag(bp, TAG) == sig:
        return bp.generated_class()
    subsystem = u.get_engine_subsystem(u.SubobjectDataSubsystem)
    lib = u.SubobjectDataBlueprintFunctionLibrary

    def gather():
        handles = subsystem.k2_gather_subobject_data_for_blueprint(bp)
        components = [(h, lib.get_data(h)) for h in handles if lib.is_scene_component(lib.get_data(h))]
        root = next(h for h, d in components if lib.is_default_scene_root(d) or lib.is_root_component(d))
        return root, {str(lib.get_variable_name(d)): h for h, d in components}

    def template(handle):
        data = lib.get_data(handle)
        comp = lib.get_object_for_blueprint(data, bp) or lib.get_object(data)
        assert comp and comp.get_path_name().startswith(BASE + "/" + BP + ".")
        return comp

    root, components = gather()
    template(root).set_mobility(u.ComponentMobility.STATIC)
    expected = {"OTH_" + model.identifier(i["name"]): i for i in items}
    # Remove retired generated study components when upgrading the saved
    # Blueprint. Empty mesh slots would otherwise linger after each revision.
    stale = [h for n, h in components.items() if n.startswith("OTH_") and n not in expected]
    if stale:
        assert subsystem.delete_subobjects(root, stale, bp) == len(stale)
        root, components = gather()
    for name in expected:
        if name not in components:
            params = u.AddNewSubobjectParams(parent_handle=root, new_class=u.StaticMeshComponent,
                                             blueprint_context=bp)
            handle, reason = subsystem.add_new_subobject(params)
            assert lib.is_handle_valid(handle), str(reason)
            assert subsystem.rename_subobject(handle, u.Text(name))
            root, components = gather()
    assert expected.keys() <= components.keys()
    for name, handle in components.items():
        if name not in expected:
            continue
        comp = template(handle)
        item = expected[name]
        comp.set_mobility(u.ComponentMobility.STATIC)
        comp.set_static_mesh(meshes[item["mesh"]])
        comp.set_editor_property("relative_location", model.local(*item["position"]))
        comp.set_editor_property("relative_rotation", R(yaw=-item["yaw"]))
        comp.set_collision_profile_name("BlockAll")
    assert u.BlueprintEditorLibrary.compile_blueprint(bp)
    model.save(bp, sig)
    return bp.generated_class()


def place(model, pilot, cls, origin):
    assert model.EDITOR.get_editor_world().get_path_name().split(".")[0] == MAP
    actors = model.ACTORS.get_all_level_actors()
    labels = Counter(a.get_actor_label() for a in actors)
    assert labels["MS_Walker"] == labels[pilot.BP] == 1 and labels[BP] <= 1
    obsolete = [a for a in actors if a.get_actor_label() in OLD]
    assert (not obsolete and labels[BP]) or all(labels[k] == 1 for k in OLD)
    for a in obsolete:
        assert isinstance(a, u.StaticMeshActor)
        assert a.static_mesh_component.static_mesh.get_name() == a.get_actor_label()
    pos, rot = street(*origin), R(yaw=-116.565051)
    actor = next((a for a in actors if a.get_actor_label() == BP), None)
    if not actor:
        actor = model.ACTORS.spawn_actor_from_class(cls, pos, rot)
        actor.set_actor_label(BP)
        actor.set_folder_path("3D")
    assert actor.get_class() == cls
    assert (actor.get_actor_location()-pos).length() < .1
    assert (actor.get_actor_scale3d()-V(1,1,1)).length() < .001
    assert abs((actor.get_actor_rotation().yaw-rot.yaw+180) % 360 - 180) < .01
    assert abs(actor.get_actor_rotation().pitch) + abs(actor.get_actor_rotation().roll) < .01
    for a in obsolete:
        assert model.ACTORS.destroy_actor(a)
    model.ACTORS.select_nothing()
    remaining = Counter(a.get_actor_label() for a in model.ACTORS.get_all_level_actors())
    assert remaining == (labels - Counter(OLD) - Counter([BP])) + Counter([BP])
    model.EDITOR.set_level_viewport_camera_info(street(57.8, 41.75, 16.20), R(yaw=153.434949, pitch=19.45))
    if u.EditorLoadingAndSavingUtils.get_dirty_map_packages():
        assert model.LEVEL.save_current_level()
    return actor


def run():
    model, pilot, data, palette = prepare()
    model.review_level()
    for key, values in data["materials"].items():
        if key not in palette:
            palette[key] = masonry(model, key) if key in MAP_KEYS else finish(model, key, values)
    meshes, changed = {}, []
    for record in data["meshes"]:
        name = record["name"]
        meshes[name], updated = pilot.wall(model, record, palette)
        if updated:
            changed.append(name)
    cls = assembly(model, data["instances"], meshes)
    actor = place(model, pilot, cls, data["origin"])
    # A mesh bounds update may re-dirty the dependent Blueprint, even if
    # the list of components is unchanged. Save only this generated package.
    if changed:
        assert ASSETS.save_loaded_asset(model.load(BP), True)
    parts = [c for c in actor.get_components_by_class(u.StaticMeshComponent) if c.static_mesh]
    assert Counter(c.static_mesh.get_name() for c in parts) == Counter(i["mesh"] for i in data["instances"])
    result = dict(map=MAP, actor=BP, meshes=len(meshes), changed=changed,
                  materials=len(palette), components=len(parts))
    u.log("MS_3D_IMPORT_OK " + json.dumps(result))
    return result


if __name__ == "__main__":
    run()
