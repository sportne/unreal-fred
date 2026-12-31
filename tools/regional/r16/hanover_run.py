"""UE 5.9 commandlet. See hanover.md for modes and rollback."""
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import sys

import unreal as u

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import hanover as p

MODE = os.getenv("FRED_HANOVER", "inspect")
E = u.EditorAssetLibrary
LEVEL = "/Game/World/Regional/L_RegionalStream"


def read(sm, render=False):
    lod = u.GeometryScriptMeshReadLOD()
    lod.lod_type = u.GeometryScriptLODType.RENDER_DATA if render else u.GeometryScriptLODType.SOURCE_MODEL
    opts = u.GeometryScriptCopyMeshFromAssetOptions()
    opts.apply_build_settings = False
    dm, status = u.GeometryScript_AssetUtils.copy_mesh_from_static_mesh(sm, u.DynamicMesh(), opts, lod)
    assert status == u.GeometryScriptOutcomePins.SUCCESS
    assert dm.get_triangle_count() == sm.get_num_triangles(0)
    rows = []
    for i in range(dm.get_triangle_count()):
        slot, valid = dm.get_triangle_material_id(i)
        ok, *points = dm.get_triangle_positions(i)
        _, *normals, has_normals = dm.get_triangle_normals(i)
        assert valid and ok and has_normals
        corners = [v.to_tuple() for v in points]
        for channel in range(3):
            *uv, mapped = dm.get_triangle_u_vs(channel, i)
            assert mapped
            corners = [v + t.to_tuple() for v, t in zip(corners, uv)]
        rows.append((slot, tuple(v+n.to_tuple() for v, n in zip(corners, normals))))
    return dm, rows


def settings(sm):
    editor = u.get_default_object(u.StaticMeshEditorSubsystem)
    body = sm.get_editor_property("body_setup")
    slots = sm.get_editor_property("static_materials")
    assert sm.get_num_lods() == 1 and len(slots) == sm.get_num_sections(0)
    return dict(
        build=editor.get_lod_build_settings(sm, 0).export_text(),
        bounds=sm.get_bounds().export_text(),
        nanite=sm.get_editor_property("nanite_settings").export_text(),
        materials=[(sm.get_material(i).get_path_name(), str(slot.get_editor_property("material_slot_name")))
                   for i, slot in enumerate(slots)],
        simple=editor.get_simple_collision_count(sm), convex=editor.get_convex_collision_count(sm),
        sections=[editor.is_section_collision_enabled(sm, 0, i) for i in range(len(slots))],
        trace=str(body.get_editor_property("collision_trace_flag")),
        double=body.get_editor_property("double_sided_geometry"),
        collision_lod=sm.get_editor_property("lod_for_collision")
    )


def stamp(data):
    return sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


def revise(sm, dm, drop):
    _, selection = dm.convert_index_array_to_mesh_selection(sorted(drop), u.GeometryScriptMeshSelectionType.TRIANGLES)
    _, removed = dm.delete_selected_triangles_from_mesh(selection, True)
    assert removed == len(drop)
    dm.compact_mesh()
    opts = u.GeometryScriptCopyMeshToAssetOptions()
    opts.enable_recompute_normals = False
    opts.enable_recompute_tangents = True
    _, status = u.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(dm, sm, opts, u.GeometryScriptMeshWriteLOD())
    assert status == u.GeometryScriptOutcomePins.SUCCESS


def check(sm, pin, corrected):
    assert E.get_metadata_tag(sm, "CityBlocks") == pin["city"]
    assert (E.get_metadata_tag(sm, p.TAG) or "") == (pin["source"] if corrected else "")
    assert sm.get_num_triangles(0) == pin["count"] - (pin["drop"] if corrected else 0)
    assert sm.get_material(pin["slot"]) == u.load_asset(p.SLAB)
    assert stamp(settings(sm)) == pin["settings"], settings(sm)
    stage = None
    for key in ("source", "render"):
        dm, rows = read(sm, key == "render")
        if not corrected:
            drop = p.selection(pin, rows)
            rows = [r for i, r in enumerate(rows) if i not in drop]
            if key == "source":
                stage = dm, drop
        assert p.signature(rows) == pin[key], (key, sm)
    return stage


def original(cell, backup=False):
    path = p.package(cell)
    assert path.resolve() == path and path.stat().st_nlink == 1
    assert sha256(path.read_bytes()).hexdigest() == p.PINS[cell]["original"], path
    if backup:
        target = p.OUT / "before" / path.name
        assert target.resolve() == target
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists():
            with path.open("rb") as source, target.open("xb") as dest:
                shutil.copyfileobj(source, dest)
        assert sha256(target.read_bytes()).hexdigest() == p.PINS[cell]["original"]


def scene(meshes):
    assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level(LEVEL)
    world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    assert world.get_path_name().split(".")[0] == LEVEL
    wp = u.WorldPartitionBlueprintLibrary
    labels = {"CityBlocks_" + k for k in meshes} | {
        "R8gTerrain_C314_20", "R8gTerrain_C314_28", "SM_WP_C314_terrain_block"
    }
    desc = [d for d in wp.get_actor_descs() if str(d.label) in labels]
    assert len(desc) == len(labels)
    wp.load_actors([d.guid for d in desc])
    live = u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()
    found = {a.get_actor_label(): a for a in live if a.get_actor_label() in labels}
    assert found.keys() == labels
    for cell, sm in meshes.items():
        actor = found["CityBlocks_" + cell]
        components = actor.get_components_by_class(u.StaticMeshComponent)
        c, = [c for c in components if c.static_mesh == sm]
        x, y = p.PINS[cell]["pivot"]
        assert c.get_world_location().to_tuple() == (100*x, -100*y, 0)
        assert c.get_world_scale() == u.Vector(1,1,1) and c.get_world_rotation().is_near_equal(u.Rotator(), .0001)
        assert c.is_visible() and not c.get_editor_property("hidden_in_game")
        assert str(c.get_collision_profile_name()) == "NoCollision" and not c.get_editor_property("override_materials")
        for item in components:
            if isinstance(item, u.InstancedStaticMeshComponent):
                points = (item.get_instance_transform(i, True).translation for i in range(item.get_instance_count()))
            else:
                points = [item.get_world_location()]
            for point in points:
                s, w = p.station(point.x/100, -point.y/100)
                assert not p.inside(s, w), (item, s, w)
    for n in ("20", "28"):
        c = found["R8gTerrain_C314_" + n].static_mesh_component
        assert c.static_mesh.get_name() == "SM_WP_C314_terrain_block_" + n
        assert c.get_material(0) == u.load_asset("/Game/RegionalGround/MI_Ground_C314")
        assert c.is_visible() and not c.get_editor_property("hidden_in_game")
    owner = "SM_WP_C314_terrain_block"
    c = found[owner].static_mesh_component
    assert str(c.get_collision_profile_name()) == "BlockAll" and found[owner].get_actor_enable_collision()
    # Wait for the original collision mesh to finish compiling before tracing.
    assert c.static_mesh.get_num_triangles(0) > 0
    for x, y, z in (
        (-82756.2683, 72815.8135, 1777.7275),
        (-85184.0632, 73717.9843, 2026.3714),
        (-87996.1808, 74762.9697, 2267.6322),
        (-88515.0633, 75089.1384, 2368.2691),
        (-89870.9259, 75459.6267, 2441.7350),
        (-93057.9925, 76643.9435, 2716.6094),
        (-93526.6788, 76818.1077, 2755.2882),
    ):
        hit = u.SystemLibrary.line_trace_single(
            world, u.Vector(x,y,z+500), u.Vector(x,y,z-500),
            u.TraceTypeQuery.ECC_VISIBILITY, False, [], u.DrawDebugTrace.NONE)
        assert hit and hit.to_dict()["hit_actor"].get_actor_label() == owner, (x,y,z)
        assert abs(hit.to_dict()["impact_point"].z-z) < .01, (x,y,z)
    u.log("Hanover checked both surface bindings, fixtures, terrain materials and seven grade probes")


def main():
    if not __debug__:
        raise RuntimeError("Assertions required")
    assert MODE in ("inspect", "apply", "verify")
    args = u.SystemLibrary.get_command_line().lower().split()
    assert "-run=pythonscript" in args and "-allowcommandletrendering" in args and "-nullrhi" not in args
    assert Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve() == p.ROOT
    meshes = {k: u.load_asset(p.path(k)) for k in p.PINS}
    scene(meshes)
    if MODE != "verify":
        for cell in meshes:
            original(cell, backup=MODE == "apply")
        staged = {k: check(sm, p.PINS[k], False) for k, sm in meshes.items()}
        for cell, sm in meshes.items():
            revise(sm, *staged[cell])
            E.set_metadata_tag(sm, p.TAG, p.PINS[cell]["source"])
    for cell, sm in meshes.items():
        check(sm, p.PINS[cell], True)
        u.log(f"Hanover {cell} verified {sm.get_num_triangles(0)} retained faces in source and render")
    if MODE != "verify":
        for cell in meshes:
            original(cell)
        if MODE == "apply":
            for sm in meshes.values():
                assert E.save_loaded_asset(sm, False), sm
    u.log(f"Hanover {MODE} passed")


if __name__ == "__main__":
    main()
