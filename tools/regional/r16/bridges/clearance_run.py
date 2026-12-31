"""UE PythonScript, -AllowCommandletRendering -RenderOffscreen -d3d11.

FRED_CLEARANCE=inspect (unsaved trial), apply (original only), then verify
in a fresh process. The backup in Saved/R16/Bridges/Clearance is the one
file required for rollback. Neither verification nor apply needs the bake.
"""
from hashlib import sha256
from math import dist
import os
from pathlib import Path
import sys
import unreal as u

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import clearance as p

E = u.EditorAssetLibrary
TAG = "R16_RailClearance"
LEVEL = "/Game/World/Regional/L_RegionalStream"
GROUND = "/Game/RegionalGround/MI_Ground_C314"


def scene(sm):
    assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level(LEVEL)
    world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    wp = u.WorldPartitionBlueprintLibrary
    rails = {"SM_WP_C308_rail_block": 300000, "SM_WP_C314_rail_block": 100000}
    labels = set(rails) | {p.LABEL}
    descs = [a for a in wp.get_actor_descs() if str(a.label) in labels]
    assert len(descs) == 3 and {str(a.label) for a in descs} == labels
    wp.load_actors([a.guid for a in descs])
    live = u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()
    actors = {a.get_actor_label():a for a in live if a.get_actor_label() in labels}
    for label,a in actors.items():
        c = a.static_mesh_component
        assert c.get_world_scale() == u.Vector(1,1,1) and c.get_world_rotation().is_near_equal(u.Rotator(),.0001)
        assert c.get_world_location() == u.Vector(-100000,rails.get(label,100000),-1000)
        if label in rails:
            assert c.static_mesh.get_path_name().split(".")[0] in p.UNCHANGED
            assert c.static_mesh.get_num_triangles(0) and a.get_actor_enable_collision()
        else:
            assert a.get_package().get_name() == p.ACTOR and not a.get_editor_property("is_spatially_loaded")
            assert c.static_mesh == sm and c.get_material(0) == u.load_asset(GROUND)
            assert not c.get_editor_property("cast_shadow") and c.is_visible() and not c.get_editor_property("hidden_in_game")
            assert c.get_collision_enabled() == u.CollisionEnabled.NO_COLLISION
    assert actors.keys() == labels
    return world,actors


def trace(world,actors):
    # Through and on either side of the former 8.8 m crest. Heights in
    # game cm. Pin the primary line and west edge to their own WP owners.
    for x,y,z,owner in ((-15500,152800,873.348,"C308"),(-16000,154000,890.719,"C308"),
                        (-16400,159800,933.546,"C308"),(-16800,152100,830.815,"C314")):
        hit = u.SystemLibrary.line_trace_single(
            world,u.Vector(x,y,z+250),u.Vector(x,y,z-200),
            u.TraceTypeQuery.ECC_VISIBILITY,False,[],u.DrawDebugTrace.NONE)
        assert hit and hit.to_dict()["hit_actor"] == actors[f"SM_WP_{owner}_rail_block"], (x,y,hit)
        assert abs(hit.to_dict()["impact_point"].z-z) < .1, (x,y,z,hit)


def source(sm):
    opts = u.GeometryScriptCopyMeshFromAssetOptions()
    opts.apply_build_settings = False
    lod = u.GeometryScriptMeshReadLOD()
    lod.lod_type = u.GeometryScriptLODType.SOURCE_MODEL
    dm,status = u.GeometryScript_AssetUtils.copy_mesh_from_static_mesh(sm,u.DynamicMesh(),opts,lod)
    assert status == u.GeometryScriptOutcomePins.SUCCESS and dm.get_triangle_count() == len(p.FACES)
    for i in range(dm.get_triangle_count()):
        ok,*pts = dm.get_triangle_positions(i)
        _,*normals,lit = dm.get_triangle_normals(i)
        *uv,mapped = dm.get_triangle_u_vs(0,i)
        assert ok and lit and mapped
        yield zip(pts,normals,uv)


def render(sm):
    pts,idx,normals,uv,_ = u.ProceduralMeshLibrary.get_section_from_static_mesh(sm,0,0)
    assert len(idx) == 3*len(p.FACES)
    corners = list(zip(pts,normals,uv))
    for i in range(0,len(idx),3):
        yield [corners[j] for j in idx[i:i+3]]


def read(rows,signature,tolerance):
    z,n,faces = {},{},[]
    for row in rows:
        tri = []
        for pt,normal,uv in row:
            i,j = k = round(uv.x),round(uv.y)
            assert uv.to_tuple() == k and (pt.x,pt.y) == (i*1000-100000,j*1000-100000)
            assert z.setdefault(k,pt.z) == pt.z
            assert n.setdefault(k,normal.to_tuple()) == normal.to_tuple()
            tri.append(k)
        faces.append(tuple(tri))
    assert p.signature(z) == signature, p.signature(z)
    # Permit index reordering and choice of first vertex. Do not reverse
    # the orientation of any triangle, including the untouched perimeter.
    def ordered(t):
        return min(t,t[1:]+t[:1],t[2:]+t[:2])
    assert sorted(map(ordered,faces)) == sorted(map(ordered,p.FACES))
    for (i,j),v in n.items():
        if 150 < i < 200 and 150 < j < 200:
            assert dist(v,p.normal(z,i,j)) < tolerance, (i,j,v,p.normal(z,i,j))
    return z,n


def check(sm,expected):
    assert sm.get_num_lods() == sm.get_num_sections(0) == 1 and sm.get_num_triangles(0) == len(p.FACES)
    assert sm.get_material(0) == u.load_asset(GROUND)
    editor = u.get_default_object(u.StaticMeshEditorSubsystem)
    settings = editor.get_lod_build_settings(sm,0)
    assert settings.get_editor_property("distance_field_resolution_scale") == 0
    assert settings.get_editor_property("remove_degenerates")
    assert (E.get_metadata_tag(sm,TAG) or "") == (p.BEFORE if expected == p.AFTER else "")
    _,packed = read(render(sm),expected,.016)
    data = read(source(sm),expected,1e-5)
    return data,settings.export_text(),packed


def revise(sm,z,n):
    # Same buffers as rollout/ue_terrain_backdrop.py. Keep original normals
    # except where a central-difference stencil samples a lowered point.
    p.correct(z,n)
    ids = {key:k for k,key in enumerate(p.GRID)}
    buf = u.GeometryScriptSimpleMeshBuffers()
    buf.vertices = [u.Vector(i*1000-100000,j*1000-100000,z[i,j]) for i,j in p.GRID]
    buf.normals = [u.Vector(*n[k]) for k in p.GRID]
    buf.uv0 = [u.Vector2D(*k) for k in p.GRID]
    buf.triangles = [u.IntVector(ids[a],ids[b],ids[c]) for a,b,c in p.FACES]
    dm = u.DynamicMesh()
    dm.enable_material_i_ds()
    dm.append_buffers_to_mesh(buf,0,False)
    opts = u.GeometryScriptCopyMeshToAssetOptions()
    opts.enable_recompute_normals = False
    opts.enable_recompute_tangents = True
    opts.enable_remove_degenerates = True
    _,status = u.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(dm,sm,opts,u.GeometryScriptMeshWriteLOD())
    assert status == u.GeometryScriptOutcomePins.SUCCESS
    E.set_metadata_tag(sm,TAG,p.BEFORE)


def main():
    mode = os.getenv("FRED_CLEARANCE","verify")
    assert mode in ("inspect","apply","verify")
    args = u.SystemLibrary.get_command_line().lower().split()
    assert "-run=pythonscript" in args and "-allowcommandletrendering" in args and "-nullrhi" not in args
    assert Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve() == p.ROOT
    for path,digest in p.UNCHANGED.items():
        assert sha256(p.package(path).read_bytes()).hexdigest() == digest, path
    path = p.package(p.PATH)
    if mode == "verify":
        assert sha256(path.read_bytes()).hexdigest() == p.INSTALLED
    sm = u.load_asset(p.PATH)
    world,actors = scene(sm)
    if mode != "verify":
        assert sha256(path.read_bytes()).hexdigest() == p.ORIGINAL
        data,settings,packed = check(sm,p.BEFORE)
        prior = data[1].copy()
        revise(sm,*data)
    (_,normals),installed,rendered = check(sm,p.AFTER)
    trace(world,actors)
    if mode != "verify":
        assert settings == installed,(settings,installed)
        for i,j in p.GRID:
            if not p.HEIGHTS.keys().isdisjoint(((i-1,j),(i+1,j),(i,j-1),(i,j+1))):
                continue
            assert dist(prior[i,j],normals[i,j]) < 1e-6 and packed[i,j] == rendered[i,j], (i,j)
    if mode == "apply":
        assert p.OUT.resolve() == p.OUT
        p.OUT.mkdir(parents=True,exist_ok=True)
        backup = p.OUT / path.name
        if not backup.exists():
            with backup.open("xb") as f:
                f.write(path.read_bytes())
        assert sha256(backup.read_bytes()).hexdigest() == sha256(path.read_bytes()).hexdigest() == p.ORIGINAL
        assert E.save_loaded_asset(sm,False)
    u.log(f"R16 Clearance {mode} passed; 21 elevations, 5000 faces, 4 rail probes. {sha256(path.read_bytes()).hexdigest()}")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Assertions required")
    main()
