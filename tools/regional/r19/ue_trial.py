"""Offline commandlet for the isolated R19 study only."""
from pathlib import Path
import json
import os
import re
import struct
import sys
import unreal as u

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
OUT = HERE.parents[2] / "Saved/R19"
sys.path[:0] = [str(HERE), str(HERE.parent / 'r18')]
assert __debug__ and "-run=pythonscript" in u.SystemLibrary.get_command_line().lower().split()
assert Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve() == OUT / 'Study'
os.environ['FRED_CORRIDORS'] = 'probe'
from ue_corridors import source, scene, pkg
E = u.EditorAssetLibrary
mode = os.environ["FRED_R19"]


def extract(dm, idx, slot_id=0, folder=OUT):
    _, mats, ok = dm.get_all_triangle_material_i_ds()
    slots = list(u.GeometryScript_List.convert_index_list_to_array(mats)) if ok else [0]*dm.get_triangle_count()
    raw = bytearray()
    pack = struct.Struct('<I18f').pack
    for face, slot in enumerate(slots):
        if slot != slot_id:
            continue
        good, a,b,c = dm.get_triangle_positions(face)
        _,d,e,f,valid = dm.get_triangle_normals(face)
        assert good and valid
        raw.extend(pack(face, *a.to_tuple(), *b.to_tuple(), *c.to_tuple(),
                        *d.to_tuple(), *e.to_tuple(), *f.to_tuple()))
    assert len(raw) == slots.count(slot_id)*76
    (folder / (idx + '.bin')).write_bytes(raw)


def bank_probe():
    # These shots cover the eastern reach. Its constructed bank lies above
    # the regional ground and has its own towpath and waterline slots.
    folder=OUT/'bank'
    folder.mkdir(exist_ok=True)
    name='SM_R18_Canal_Banks_C320'
    path='/Game/World/Regional/Corridors/'+name
    sm=u.load_asset(path)
    mats=[pkg(s.material_interface) for s in sm.get_editor_property('static_materials')]
    slot=mats.index('/Game/RegionalGround/MI_Ground_C320')
    row=dict(origin=[0,0,0],mesh=path,slot=slot,count=sm.get_num_triangles(0),materials=mats)
    (folder/'actors.json').write_text(json.dumps({name:row}))
    extract(source(sm),name,slot,folder)


def probe():
    actors = scene(lambda k: bool(re.fullmatch(r'R8gTerrain_C(314|320)_.*|SM_WP_C(1|2|315|321)_terrain_block',k)))
    result = {}
    for name, actor in sorted(actors.items()):
        c = actor.static_mesh_component
        sm = c.static_mesh
        pos = c.get_world_location().to_tuple()
        assert c.get_world_scale() == u.Vector(1,1,1) and c.get_world_rotation().is_near_equal(u.Rotator(),.0001)
        center, half = actor.get_actor_bounds(False)
        if abs(center.x+40000)>125000+half.x or abs(center.y)>165000+half.y:
            continue
        if not c.is_visible() or c.get_editor_property('hidden_in_game'):
            continue
        mats = [pkg(m) if m else None for m in c.get_materials()]
        result[name] = dict(origin=pos, center=center.to_tuple(), mesh=pkg(sm), materials=mats,
                            count=sm.get_num_triangles(0))
    (OUT/'actors.json').write_text(json.dumps(result,indent=2))
    u.log('R19 actors '+str(len(result)))
    for name, row in result.items():
        extract(source(u.load_asset(row['mesh'])), name)


def terrain(rows, inspect=False, folder=OUT):
    editor = u.get_default_object(u.StaticMeshEditorSubsystem)
    assert len({r['mesh'] for r in rows.values()}) == len(rows)
    for name,row in rows.items():
        sm = u.load_asset(row['mesh'])
        assert sm.get_num_triangles(0) == row['count']
        dm = source(sm)
        if inspect:
            extract(dm, name+'-after',row.get('slot',0),folder)
            continue
        build = editor.get_lod_build_settings(sm, 0)
        assert not build.get_editor_property('recompute_normals')
        raw = (folder/(name+'.lit')).read_bytes()
        assert len(raw) == row['changes'] * 40
        visited = {}
        for face,*ns in struct.iter_unpack('<I9f',raw):
            tri,ok = dm.get_triangle_indices(face)
            assert ok
            for k,idx in enumerate(tri.to_tuple()):
                n = ns[3*k:3*k+3]
                if any(n):
                    assert visited.setdefault(idx,n) == n
                    _,ok = dm.update_vertex_normal(idx,True,u.Vector(*n),False,u.Vector(),u.Vector(),False,True)
                    assert ok
        opt = u.GeometryScriptCopyMeshToAssetOptions()
        opt.enable_recompute_normals = False
        opt.enable_recompute_tangents = True
        opt.enable_remove_degenerates = build.get_editor_property('remove_degenerates')
        opt.emit_transaction = False
        _,ok = u.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(dm,sm,opt,u.GeometryScriptMeshWriteLOD())
        assert ok == u.GeometryScriptOutcomePins.SUCCESS
        editor.set_lod_build_settings(sm,0,build)
        assert E.save_loaded_asset(sm,False)
        if folder != OUT:
            extract(source(sm),name+'-after',row['slot'],folder)
        u.log('R19 updated '+name)


def detail_ground(rows, parent=None):
    import ue_detail
    if parent is None:
        parent = ue_detail.apply()
    for path in sorted({r['materials'][0] for r in rows.values()}):
        mi = u.load_asset(path)
        assert pkg(mi.get_editor_property('parent')) == ue_detail.ORIGINAL
        u.MaterialEditingLibrary.set_material_instance_parent(mi,parent)
        u.MaterialEditingLibrary.update_material_instance(mi)
        assert mi.get_editor_property('parent') == parent and E.save_loaded_asset(mi,False)
        u.log('R19 detail '+path)


if mode=='probe':
    probe()
elif mode=='edge_probe':
    for role,slots in [('Banks',{2:'path'}),('Pool',{0:'water',1:'soil'})]:
        package='/Game/World/Regional/Corridors/SM_R18_Canal_'+role+'_C320'
        assert (OUT/'Study/Content'/(package[6:]+'.uasset')).stat().st_nlink==1
        sm=u.load_asset(package)
        u.log('R19 '+str([pkg(s.material_interface) for s in sm.get_editor_property('static_materials')]))
        dm=source(sm)
        for slot,label in slots.items():
            extract(dm,label,slot,OUT/'bank')
elif mode=='bank_probe':
    bank_probe()
elif mode=='bank':
    terrain(json.loads((OUT/'bank/study.json').read_bytes())['meshes'],folder=OUT/'bank')
elif mode=='soft':
    import ue_margins, ue_walls
    rows=json.loads((OUT/'study.json').read_bytes())['meshes']
    ue_walls.soft()
    ue_margins.soft()
    detail_ground(rows,u.load_asset(ue_margins.d.PARENT))
    # The architectural controls were shot with stock terrain. Recreate
    # the regional lighting for this last combined treatment.
    terrain(rows)
elif mode in ('smooth','inspect','detail'):
    rows = json.loads((OUT/'study.json').read_bytes())['meshes']
    if mode == 'detail':
        detail_ground(rows)
    else:
        terrain(rows,mode=='inspect')
elif mode in ('walls','margins','glass','edges','facade','finishes','shore','transitions','masonry','banks_and_paths'):
    groups={'facade':['glass','edges'], 'masonry':['glass','finishes'], 'banks_and_paths':['shore','transitions']}
    for target in groups.get(mode,[mode]):
        __import__('ue_'+target).apply()
else:
    raise ValueError(mode)
u.log('R19 complete '+mode)
