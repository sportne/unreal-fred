"""UE 5.9 commandlet only. See passage.md for install and verification."""
from hashlib import sha256
from pathlib import Path
import os
import shutil
import sys

import unreal as u

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import passage as plan

MODE = os.environ["FRED_R16_PASSAGE_MODE"]
E = u.EditorAssetLibrary
MAIN = "/Game/MarketSquare/L_MarketSquare_Main"
CITY = "/Game/World/Regional/L_RegionalStream"
TAG = "R16_Passage"
TRACE = (
    ("M_Ground", -5621.028, 5577.648, 640.768),
    ("M_Ground", -5560.207, 5679.165, 636.618),
    ("M_Ground", -5705.551, 5468.975, 644.761),
    ("M_Sidewalk", -5707.340, 5469.869, 644.795),
)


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
        ok, *pts = dm.get_triangle_positions(i)
        slot, mapped = dm.get_triangle_material_id(i)
        *uv, valid = dm.get_triangle_u_vs(0, i)
        assert ok and valid and mapped
        rows.append((slot, tuple(p.to_tuple() for p in pts), tuple(t.to_tuple() for t in uv)))
    return dm, rows


def check_level(level):
    assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level(level)
    if level == CITY:
        wp = u.WorldPartitionBlueprintLibrary
        wp.load_actors([d.guid for d in wp.get_actor_descs() if str(d.label) in
                        ("L_William_West", "M_Ground", "M_Sidewalk")])
    live = u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()
    for key, index in [("Ground", 2), ("Sidewalk", 1)]:
        actor, = [a for a in live if a.get_actor_label() == "M_" + key]
        c = actor.static_mesh_component
        assert c.static_mesh == u.load_asset(plan.BASE + key)
        assert c.get_material(index) == u.load_asset(plan.BRICK)
        assert c.is_visible() and not c.get_editor_property("hidden_in_game")
        assert actor.get_actor_enable_collision() and str(c.get_collision_profile_name()) == "BlockAll"
        c.static_mesh.get_num_triangles(0)
    world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    for owner, x, y, z in TRACE:
        hit = u.SystemLibrary.line_trace_single(world, u.Vector(x,y,z+20), u.Vector(x,y,z-20),
                 u.TraceTypeQuery.ECC_VISIBILITY, False, [], u.DrawDebugTrace.NONE)
        assert hit, (level, owner, x, y)
        result = hit.to_dict()
        assert result["hit_actor"].get_actor_label() == owner, (level, x, y, result)
        assert abs(result["impact_point"].z-z) < .01, (level, x, y, result)
    u.log(f"Passage {level} checked both materials and four grade probes")


def backup():
    path = plan.GROUND
    assert path.resolve() == path and path.stat().st_nlink == 1
    assert sha256(path.read_bytes()).hexdigest() == plan.ORIGINAL
    saved = plan.OUT / "before" / path.name
    assert saved.resolve() == saved
    saved.parent.mkdir(exist_ok=True, parents=True)
    if not saved.exists():
        shutil.copy2(path, saved)
    assert sha256(saved.read_bytes()).hexdigest() == plan.ORIGINAL


def run():
    if not __debug__:
        raise RuntimeError("Assertions required")
    assert MODE in ("apply", "verify")
    assert "-run=pythonscript" in u.SystemLibrary.get_command_line().lower().split()
    assert Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve() == plan.ROOT
    ground = u.load_asset(plan.BASE + "Ground")
    walk = u.load_asset(plan.BASE + "Sidewalk")
    dm, rows = read(ground)
    before = plan.signature(rows)
    u.log(f"Passage initial source {before}")
    repair = MODE == "apply" and before == plan.BEFORE
    if repair:
        _, sidewalk = read(walk)
        updates = plan.changes(rows, sidewalk)
        assert plan.signature(updates.get(i,r) for i,r in enumerate(rows)) == plan.AFTER
        backup()
        for i, (slot, _, uv) in updates.items():
            tri = u.GeometryScriptUVTriangle(*(u.Vector2D(*v) for v in uv))
            assert dm.set_mesh_triangle_u_vs(0, i, tri, True)[1]
            assert dm.set_triangle_material_id(i, slot, True)[1]
        opts = u.GeometryScriptCopyMeshToAssetOptions()
        opts.enable_recompute_normals = False
        opts.enable_recompute_tangents = True
        _, status = u.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(
            dm, ground, opts, u.GeometryScriptMeshWriteLOD())
        assert status == u.GeometryScriptOutcomePins.SUCCESS
        E.set_metadata_tag(ground, TAG, plan.AFTER)
        _, rows = read(ground)
    assert E.get_metadata_tag(ground, TAG) == plan.AFTER
    assert plan.signature(rows) == plan.AFTER
    render = plan.signature(read(ground, True)[1])
    assert render == plan.AFTER, render
    assert ground.get_num_sections(0) == 5 and ground.get_material(2) == u.load_asset(plan.BRICK)
    body = ground.get_editor_property("body_setup")
    assert body.get_editor_property("collision_trace_flag") == u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
    if repair:
        assert E.save_loaded_asset(ground, False)
    for level in (MAIN, CITY):
        check_level(level)
    u.log(f"Passage {MODE} complete, saved={repair}, source and render={render}")


if __name__ == "__main__":
    run()
