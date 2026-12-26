"""R8g far terrain. R8G_MODE=export, then terrain_backdrop.py offline, then backdrop and checkback."""
from pathlib import Path
import json
import math
import os
import struct
from array import array
import unreal as u

VARIANT, = [v for v in ('R8g', 'R8i') if v.upper() + '_MODE' in os.environ]
ROOT = Path(__file__).resolve().parents[3] / 'Saved/regional-rollout' / VARIANT
LEVEL = '/Game/World/Regional/L_RegionalStream'
MODE = os.environ[VARIANT.upper() + '_MODE']
INSTALL = MODE == 'backdrop'
A = u.get_editor_subsystem(u.EditorActorSubsystem)
W = u.WorldPartitionBlueprintLibrary
N = 200
STEP = 1000
SIDE = 50
PREFIX = 'R8gDistant_'


def export():
    # Both the road and terrain for each tile use its original local axes and origin.
    content = ROOT / 'region/Content'
    pack = struct.Struct('<i9f').pack
    for tile in ('C320', 'C314'):
        folder = content / 'World/C3' / tile / 'Meshes'
        layers = [('terrain_block', ''), ('road_block', 'road')]
        if tile == 'C320':
            layers.extend([('riverbed_block', 'riverbed'), ('water_pass', 'water')])
        for layer, suffix in layers:
            asset, = folder.glob(f'SM_WP_{tile}_{layer}_*.uasset')
            path = '/Game/' + asset.relative_to(content).with_suffix('').as_posix()
            dm, status = u.GeometryScript_AssetUtils.copy_mesh_from_static_mesh(
                u.load_asset(path), u.DynamicMesh(), u.GeometryScriptCopyMeshFromAssetOptions(),
                u.GeometryScriptMeshReadLOD())
            assert status == u.GeometryScriptOutcomePins.SUCCESS
            slots = u.GeometryScript_List.convert_index_list_to_array(dm.get_all_triangle_material_i_ds()[1])
            with (ROOT / (tile+suffix+'.bin')).open('wb') as out:
                for i, slot in enumerate(slots):
                    ok, a, b, c = dm.get_triangle_positions(i)
                    assert ok
                    out.write(pack(slot, *a.to_tuple(), *b.to_tuple(), *c.to_tuple()))
            dm.reset()


def make_model(h, ix, iy, path, material):
    # Vertices shared within a 500 m patch. The ground page samples world XY.
    verts, uv, normals, faces = [], [], [], []
    for x in range(ix, ix+SIDE+1):
        for y in range(iy, iy+SIDE+1):
            def z(a, b):
                return h[min(N,max(0,a))*(N+1)+min(N,max(0,b))]
            verts.append(u.Vector(x*STEP-100000,y*STEP-100000,z(x,y)))
            uv.append(u.Vector2D(x, y))
            dx, dy = z(x-1,y)-z(x+1,y), z(x,y-1)-z(x,y+1)
            normals.append(u.Vector(dx,dy,2*STEP)/math.hypot(dx,dy,2*STEP))
            if x < ix+SIDE and y < iy+SIDE:
                i, j = len(verts)-1, len(verts)+SIDE
                faces.extend([u.IntVector(i,i+1,j), u.IntVector(i+1,j+1,j)])
    buf = u.GeometryScriptSimpleMeshBuffers()
    buf.vertices, buf.uv0, buf.normals, buf.triangles = verts, uv, normals, faces
    dm = u.DynamicMesh()
    dm.enable_material_i_ds()
    dm.append_buffers_to_mesh(buf, 0, False)
    assert dm.get_triangle_count() == 2*SIDE**2
    opt = u.GeometryScriptCreateNewStaticMeshAssetOptions()
    opt.enable_collision = opt.enable_nanite = opt.enable_recompute_normals = False
    opt.enable_recompute_tangents = True
    assert not u.EditorAssetLibrary.does_asset_exist(path)
    sm, outcome = u.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(dm, path, opt)
    assert outcome == u.GeometryScriptOutcomePins.SUCCESS
    sm.set_material(0,material)
    editor = u.get_default_object(u.StaticMeshEditorSubsystem)
    settings = editor.get_lod_build_settings(sm, 0)
    settings.set_editor_property('distance_field_resolution_scale', 0.)
    editor.set_lod_build_settings(sm, 0, settings)
    return sm


def main():
    assert __debug__ and MODE in ('export', 'backdrop', 'checkback')
    assert Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve() == ROOT/'region'
    if MODE == 'export':
        assert VARIANT == 'R8g'
        return export()
    assert json.loads((ROOT/'verify.json').read_bytes())['actors'] == 120
    assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level(LEVEL)
    desc = {str(d.label):d for d in W.get_actor_descs() if str(d.label).startswith(PREFIX)}
    assert len(desc)==(0 if INSTALL else 30)
    if desc:
        W.load_actors([d.guid for d in desc.values()])
    actors = {a.get_actor_label():a for a in A.get_all_level_actors()}
    report, packages = {}, []
    for tile in ('C320','C314'):
        origin = u.Vector(-100000, -100000 if tile=='C320' else 100000,-1000)
        mat = u.load_asset('/Game/RegionalGround/MI_Ground_'+tile)
        h = array('f',(ROOT/(tile+'.heights')).read_bytes())
        assert mat and len(h)==(N+1)**2
        for x in range(0,N,SIDE):
            for y in range(0,N,SIDE):
                if x==N-SIDE and y==(0 if tile=='C314' else N-SIDE):
                    continue
                label = f'{PREFIX}{tile}_{x}_{y}'
                path = '/Game/RegionalBatches/R8g/'+label
                if INSTALL:
                    sm = make_model(h,x,y,path,mat)
                    a = A.spawn_actor_from_class(u.StaticMeshActor,origin,u.Rotator())
                    a.set_actor_label(label)
                    a.set_editor_property('enable_auto_lod_generation',False)
                    a.set_editor_property('is_spatially_loaded',False)
                    c = a.static_mesh_component
                    c.set_mobility(u.ComponentMobility.STATIC)
                    c.set_static_mesh(sm)
                    c.set_collision_profile_name('NoCollision')
                    c.set_cast_shadow(False)
                    c.set_editor_property('generate_overlap_events',False)
                    packages.extend([sm.get_package(),a.get_package()])
                else:
                    a = actors[label]
                    c = a.static_mesh_component
                    sm = c.static_mesh
                    assert not desc[label].is_spatially_loaded
                    dm, status = u.GeometryScript_AssetUtils.copy_mesh_from_static_mesh(
                        sm, u.DynamicMesh(), u.GeometryScriptCopyMeshFromAssetOptions(),
                        u.GeometryScriptMeshReadLOD())
                    assert status == u.GeometryScriptOutcomePins.SUCCESS
                    points = set()
                    for i in range(dm.get_triangle_count()):
                        ok, v0, v1, v2 = dm.get_triangle_positions(i)
                        assert ok
                        points.update(v.to_tuple() for v in (v0, v1, v2))
                    assert points == {(i*STEP-100000, j*STEP-100000, h[i*(N+1)+j])
                                      for i in range(x,x+SIDE+1) for j in range(y,y+SIDE+1)}, label
                    dm.reset()
                assert not a.get_editor_property('is_spatially_loaded')
                assert c.get_collision_enabled()==u.CollisionEnabled.NO_COLLISION and not c.get_editor_property('cast_shadow')
                assert c.get_world_location()==origin and c.get_material(0)==mat
                assert sm.get_path_name().split('.')[0]==path and sm.get_num_triangles(0)==2*SIDE**2
                settings = u.get_default_object(u.StaticMeshEditorSubsystem).get_lod_build_settings(sm, 0)
                assert settings.get_editor_property('distance_field_resolution_scale') == 0
                report[label]=[a.get_package().get_name(),sm.get_num_vertices(0)]
    assert len(report)==30
    if INSTALL:
        assert u.EditorLoadingAndSavingUtils.save_packages(packages,False)
    else:
        assert report==json.loads((ROOT/'backdrop.json').read_bytes())
    (ROOT/(MODE+'.json')).write_text(json.dumps(report,indent=2))
    u.log(VARIANT+' distant patches '+str(len(report)))


main()
