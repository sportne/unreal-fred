"""R8e. Rebatch two persistent central terrain actors without rebuilding their surfaces.

Run install and verify as separate UE Python commandlets against an independent
R8perf project copy. Keep the original local coordinate system and slot table
on every component. Polygroups are temporary triangle labels in memory.
"""
from collections import Counter, defaultdict
import json
import os
from pathlib import Path

import unreal as u


ROOT = Path(__file__).resolve().parents[3] / "Saved/regional-rollout/R8e"
LEVEL = "/Game/World/Regional/L_RegionalStream"
OUTPUT = "/Game/RegionalBatches/R8e"
MODE = os.environ.get("R8E_MODE")
INSTALL = MODE == "install"
if not INSTALL and os.environ.get("R8E_FULL") == "1":
    ROOT = ROOT / "full"
COUNTS = {"SM_WP_C314_terrain_block": 578781, "SM_WP_C320_terrain_block": 481007}
SLOTS = ["Material_0", "Curb", "Gutter", "SiteBrick", "SiteSlab"]
FLAGS = ("cast_shadow", "cast_dynamic_shadow", "cast_static_shadow", "visible",
         "hidden_in_game", "generate_overlap_events", "use_as_occluder",
         "render_in_main_pass", "render_custom_depth", "affect_distance_field_lighting")
COLLISION = u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
W = u.WorldPartitionBlueprintLibrary
E = u.EditorAssetLibrary


def build_settings(sm):
    # The editor subsystem isn't instantiated in Python commandlets. These LOD
    # functions only need the mesh and the available asset-editor subsystem.
    editor = u.get_default_object(u.StaticMeshEditorSubsystem)
    return editor.get_lod_build_settings(sm, 0)


def read(name):
    return json.loads((ROOT / (name + ".json")).read_bytes())


def write(name, data):
    (ROOT / (name + ".json")).write_text(json.dumps(data, indent=2, sort_keys=True))


def dynamic(sm):
    mesh, outcome = u.GeometryScript_AssetUtils.copy_mesh_from_static_mesh(
        sm, u.DynamicMesh(), u.GeometryScriptCopyMeshFromAssetOptions(),
        u.GeometryScriptMeshReadLOD())
    assert outcome == u.GeometryScriptOutcomePins.SUCCESS
    assert mesh.get_num_uv_sets() == 1 and mesh.get_triangle_count() == sm.get_num_triangles(0)
    return mesh


def materials(mesh):
    _, ids, valid = mesh.get_all_triangle_material_i_ds()
    assert valid
    return Counter(u.GeometryScript_List.convert_index_list_to_array(ids))


def split(sm):
    # Never clip triangles, weld across attribute seams, or reproject UVs.
    mesh = dynamic(sm)
    cells = defaultdict(list)
    for i in range(mesh.get_triangle_count()):
        valid, a, b, c = mesh.get_triangle_positions(i)
        assert valid
        col = int((a.x + b.x + c.x + 300000) // 75000)
        row = int((a.y + b.y + c.y + 300000) // 75000)
        assert 0 <= col < 8 and 0 <= row < 8
        cells[row * 8 + col].append(i)
    # The original tiles omit four bins occupied by the central pilot.
    absent = {6, 7, 14, 15} if "C314" in sm.get_name() else {54, 55, 62, 63}
    assert set(range(64)) - cells.keys() == absent
    groups = u.GeometryScriptGroupLayer()
    mesh.enable_polygroups()
    for key, indices in cells.items():
        _, selection = mesh.convert_index_array_to_mesh_selection(
            indices, u.GeometryScriptMeshSelectionType.TRIANGLES)
        _, assigned = mesh.set_polygroup_for_mesh_selection(groups, selection, key, False, True)
        assert assigned == key
    _, pieces, ids = mesh.split_mesh_by_polygroups(groups, None)
    batches = dict(zip(ids, pieces))
    assert batches.keys() == cells.keys()
    assert all(m.get_triangle_count() == len(cells[k]) for k, m in batches.items())
    assert sum((materials(m) for m in pieces), Counter()) == materials(mesh)
    return batches


def make_mesh(piece, original, path):
    assert not E.does_asset_exist(path)
    options = u.GeometryScriptCreateNewStaticMeshAssetOptions()
    options.enable_recompute_normals = False
    options.enable_recompute_tangents = False
    options.enable_nanite = False
    options.enable_collision = True
    options.collision_mode = COLLISION
    sm, status = u.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(
        piece, path, options)
    assert status == u.GeometryScriptOutcomePins.SUCCESS
    sm.set_editor_property("static_materials", list(original.get_editor_property("static_materials")))
    sm.get_editor_property("body_setup").set_editor_property("double_sided_geometry", True)
    # Geometry Script defaults to half UVs. The paving uses high repeats, where
    # halfs lose up to half a repeat. Carry over every source LOD build flag.
    assert u.get_editor_subsystem(u.AssetEditorSubsystem)
    settings = build_settings(original)
    assert settings.get_editor_property("use_full_precision_u_vs")
    u.get_default_object(u.StaticMeshEditorSubsystem).set_lod_build_settings(sm, 0, settings)
    assert sm.get_num_triangles(0) == piece.get_triangle_count()
    return sm


def attach(actor):
    parent = actor.root_component
    sub = u.get_engine_subsystem(u.SubobjectDataSubsystem)
    root = sub.k2_gather_subobject_data_for_instance(actor)[0]
    handle, error = sub.add_new_subobject(u.AddNewSubobjectParams(
        parent_handle=root, new_class=u.StaticMeshComponent))
    assert not str(error), str(error)
    helper = u.SubobjectDataBlueprintFunctionLibrary
    child = helper.get_associated_object(helper.get_data(handle))
    if child.get_attach_parent() != parent:
        snap = u.AttachmentRule.SNAP_TO_TARGET
        child.attach_to_component(parent, "None", snap, snap, snap, False)
    child.set_mobility(u.ComponentMobility.STATIC)
    child.set_collision_profile_name("BlockAll")
    child.set_editor_property("generate_overlap_events", False)
    return child


def check(c, parent):
    assert c == parent or c.get_attach_parent() == parent
    assert c.get_world_location() == parent.get_world_location()
    assert c.get_world_rotation().is_near_equal(u.Rotator(), .0001)
    assert c.get_world_scale() == u.Vector(1, 1, 1)
    assert c.get_editor_property("mobility") == u.ComponentMobility.STATIC
    assert str(c.get_collision_profile_name()) == "BlockAll"
    assert c.get_collision_enabled() == u.CollisionEnabled.QUERY_AND_PHYSICS
    assert [str(s) for s in c.get_material_slot_names()] == SLOTS
    assert c.get_num_materials() == len(SLOTS)
    sm = c.static_mesh
    assert sm.get_num_lods() == 1 and not sm.get_editor_property("nanite_settings").enabled
    body = sm.get_editor_property("body_setup")
    assert body.get_editor_property("collision_trace_flag") == COLLISION
    assert body.get_editor_property("double_sided_geometry")
    return dict(flags={k: c.get_editor_property(k) for k in FLAGS},
                materials=[c.get_material(i).get_path_name() for i in range(len(SLOTS))],
                slots=[s.material_interface.get_path_name() for s in sm.get_editor_property("static_materials")],
                overrides=[m.get_path_name() for m in c.get_editor_property("override_materials")])


def main():
    assert __debug__ and MODE in ("install", "verify")
    assert Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve() == ROOT / "region"
    assert read("stage")["source"] == ("R8e" if ROOT.name == "full" else "R8perf")
    assert read("stage")["independent"]
    assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level(LEVEL)
    descs = {str(d.label): d for d in W.get_actor_descs() if str(d.label) in COUNTS}
    assert len(descs) == 2
    W.load_actors([d.guid for d in descs.values()])
    actors = {a.get_actor_label(): a for a in u.get_editor_subsystem(
        u.EditorActorSubsystem).get_all_level_actors() if a.get_actor_label() in COUNTS}
    assert len(actors) == 2
    packages, owners, results = [], [], {}
    baseline = {} if INSTALL else read("source")
    totals = Counter()
    for label, actor in sorted(actors.items()):
        assert not descs[label].is_spatially_loaded and actor.get_actor_enable_collision()
        owners.append(actor.get_package().get_name())
        parent = actor.root_component
        if INSTALL:
            assert len(actor.get_components_by_class(u.StaticMeshComponent)) == 1
            original = parent.static_mesh
            assert original.get_num_triangles(0) == COUNTS[label]
            overrides = list(parent.get_editor_property("override_materials"))
            baseline[label] = dict(settings=check(parent, parent), mesh=original.get_path_name(),
                                   vertices=original.get_num_vertices(0),
                                   origin=list(parent.get_world_location().to_tuple()))
            actor.modify()
            parent.modify()
            pieces = split(original)
            for key, piece in sorted(pieces.items()):
                path = f"{OUTPUT}/{label}_{key:02d}"
                sm = make_mesh(piece, original, path)
                component = attach(actor) if key else parent
                component.set_static_mesh(sm)
                component.set_editor_property("override_materials", overrides)
                assert check(component, parent) == baseline[label]["settings"]
                packages.append(sm.get_package())
                if key % 8 == 0:
                    u.log(f"R8e {label} cell {key}")
            packages.append(actor.get_package())
            del pieces
        parts = actor.get_components_by_class(u.StaticMeshComponent)
        assert len(parts) == 60
        assert list(parent.get_world_location().to_tuple()) == baseline[label]["origin"]
        expected = build_settings(u.load_asset(baseline[label]["mesh"]))
        assert expected.get_editor_property("use_full_precision_u_vs")
        values = {}
        for c in parts:
            assert check(c, parent) == baseline[label]["settings"]
            sm = c.static_mesh
            assert build_settings(sm).export_text() == expected.export_text()
            n = sm.get_num_triangles(0)
            values[sm.get_path_name()] = [n, sm.get_num_vertices(0)]
            if not INSTALL:
                totals.update(materials(dynamic(sm)))
        assert len(values) == 60 and sum(v[0] for v in values.values()) == COUNTS[label]
        results[label] = values
    if INSTALL:
        assert u.EditorLoadingAndSavingUtils.save_packages(packages, False)
        write("source", baseline)
        write("batches", results)
    else:
        # An in-place precision fix can change which coincident wedges
        # the engine consolidates. Its triangle membership must stay fixed.
        before = read("batches")
        for label, row in results.items():
            assert row.keys() == before[label].keys()
            assert all(n == before[label][path][0] for path, (n, _) in row.items())
        assert totals == {0: 286942, 1: 424359, 2: 141265, 3: 260, 4: 206962}
        write("verified_batches", results)
    report = dict(owners=owners, components=sum(map(len, results.values())),
                  triangles=sum(COUNTS.values()), slots=dict(totals),
                  source_vertices=sum(v["vertices"] for v in baseline.values()),
                  vertices=sum(v[1] for row in results.values() for v in row.values()))
    write(MODE, report)
    u.log("R8e " + str(report))


if __name__ == "__main__":
    main()
