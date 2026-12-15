"""William Street pilot, UE 5.9. Instrumented initial build only. Use ue_reimport.py after installation.
Inputs and evidence are under Saved/phase4c/c1. Main is always read-only.
"""
from pathlib import Path
from types import SimpleNamespace
from time import perf_counter
import hashlib
import importlib.util
import json
import math
import re
import runpy
import sys
import uuid
import unreal as u


spec = importlib.util.spec_from_file_location('wp_core', Path(__file__).with_name('ue_trial.py'))
core = importlib.util.module_from_spec(spec)
spec.loader.exec_module(core)
ROOT, MAIN, ED, A, IO = core.ROOT, core.MAIN, core.EDITOR, core.ACTORS, core.IO
L = u.get_editor_subsystem(u.LevelEditorSubsystem)
E = u.EditorAssetLibrary
V, pos = core.V, core.pos
P = ROOT / 'Saved/phase4c/c1'
OUT = P / 'ue'
PROTECT = P.parent / 'supervision/C1before.json'
BASE = '/Game/World/WilliamPilot'
MAP = BASE + '/L_WilliamPilot'
DISK = ROOT / 'Content/World/WilliamPilot'
ART = ROOT/'Art/World/WilliamPilot'
SESSION = '_fred_william'
MARK = 'WP_C1'
BUILDER = 'WP1'
core.OUT = OUT


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def save(name, obj):
    (OUT / (name + '.json')).write_text(json.dumps(obj, indent=2), encoding='utf8')


def package():
    return ED.get_editor_world().get_path_name().split('.')[0]


def contents():
    return {p.relative_to(DISK).as_posix(): sha(p) for p in DISK.rglob('*') if p.is_file()}


def audit(stage, dirty=False):
    assert not ED.get_game_world() and not L.is_in_play_in_editor()
    assert sha(PROTECT) == '6884d8ed7b0deba37d4d070305aa3827bd4d5a90f01e1974abf4a8a9228408a5'
    files = read(PROTECT)
    bad = [k for k, v in files.items() if not (ROOT / k).is_file() or sha(ROOT / k) != v]
    extra = [p.as_posix() for d in ('Art','Config','Content') for p in (ROOT / d).rglob('*')
             if p.is_file() and not p.is_relative_to(DISK) and not p.is_relative_to(ART)
             and p.relative_to(ROOT).as_posix() not in files]
    art = {p.relative_to(ART).as_posix():sha(p) for p in ART.rglob('*') if p.is_file()}
    pending = [a.get_path_name() for a in (*IO.get_dirty_map_packages(), *IO.get_dirty_content_packages())]
    row = dict(step=stage, world=package(), protected=len(files), changed=bad, extra=extra, pending=pending,
               art=art, engine=u.SystemLibrary.get_engine_version(), files=contents(), script=sha(Path(__file__)))
    with (OUT / 'audit.jsonl').open('a') as f:
        f.write(json.dumps(row) + '\n')
    assert len(files)==748 and not bad and not extra, (bad, extra)
    assert not pending or (dirty and pending == [package()] and package() != MAIN
                           and (package()==MAP or package().startswith('/Temp/Untitled'))), pending


def actors():
    all_actors = A.get_all_level_actors()
    result = {a.get_actor_label():a for a in all_actors}
    assert len(result)==len(all_actors)
    return result


def component(a):
    c = a.static_mesh_component
    return dict(visible=c.is_visible(), hidden=c.get_editor_property('hidden_in_game'),
                collision=a.get_actor_enable_collision(), profile=str(c.get_collision_profile_name()),
                materials=[m.get_path_name() if m else None for m in c.get_materials()])


def check_main(new=False):
    live = actors()
    main = read(OUT/'main.json')
    comps = read(OUT/'main_components.json')
    removed = {r['label'] for r in main if r['folder']=='2B/context'} | {'SM_Apron','SM_WalkLimit'}
    assert len(removed)==57
    expected = {r['label'] for r in main} - (removed if new else set())
    assert expected == {k for k,a in live.items() if not a.actor_has_tag(MARK) and not a.actor_has_tag('WP_PilotLimit')}, expected ^ live.keys()
    assert len([a for a in live.values() if isinstance(a,u.SkyLight)])==1
    assert len([a for a in live.values() if isinstance(a,u.DirectionalLight)])==1
    assert len([a for a in live.values() if isinstance(a,u.LevelSequenceActor)])==2
    for row in main:
        k = row['label']
        if k not in expected:
            continue
        a = live[k]
        assert a.get_class().get_name()==row['cls'] and a.get_actor_enable_collision()==row['collide'], k
        assert math.dist(a.get_actor_location().to_tuple(), row['location']) < .01, k
        if k in comps:
            assert a.static_mesh_component.static_mesh.get_path_name() == row['mesh'], k
            assert component(a) == comps[k] and None not in comps[k]['materials'], k
    return removed


def sequences():
    live = actors()
    data = {}
    for key,n in [('Day',4),('Weather',2)]:
        a = live['MS_'+key]
        seq = a.get_sequence()
        assert seq.get_path_name().split('.')[0]==BASE+'/Sky/LS_MS_WP'+key
        assert a.get_editor_property('playback_settings').auto_play
        targets = {}
        for b in seq.get_bindings():
            bound, = seq.locate_bound_objects(b, ED.get_editor_world())
            assert bound.get_path_name().startswith(MAP+'.')
            targets[str(b.get_name())] = bound.get_path_name()
        assert len(targets)==n
        data[key] = dict(sequence=seq.get_path_name(), bindings=targets)
    return data


def start(dry):
    assert package()==MAIN and not hasattr(sys,SESSION)
    assert not contents() and not E.does_asset_exist(MAP)
    assert not DISK.is_symlink() and DISK.resolve()==DISK
    if not dry:
        check_publish(transfer('current'))
    check_main()
    camera = ED.get_level_viewport_camera_info()
    if dry:
        assert IO.new_map_from_template(MAIN,False)
        assert package().startswith('/Temp/Untitled')
    else:
        assert L.new_level_from_template(MAP,MAIN)
        assert package()==MAP
    s = SimpleNamespace(world=package(), dry=dry, original_camera=camera, actors={}, assets={}, mats={},
                        hashes={}, stages=[], history={}, palette={}, meshes={}, records={})
    setattr(sys,SESSION,s)
    if dry:
        s.owner = u.DynamicMesh(name='C0Trial_' + uuid.uuid4().hex)
    print('WP template',s.world,len(actors()))


def prepare(s):
    removed = check_main()
    live = actors()
    assert not s.stages
    for name in sorted(removed):
        assert A.destroy_actor(live[name])
    if not s.dry:
        for key in ('Day','Weather'):
            assert A.destroy_actor(live['MS_'+key])
        sky = runpy.run_path(str(ROOT / 'tools/unreal/import_sky.py'))
        mpc = u.load_asset(sky['BASE']+'/MPC_MS_Sky')
        for key in ('Day','Weather'):
            assert not E.does_asset_exist(BASE+'/Sky/LS_MS_WP'+key)
        sky['cycle'](mpc,live['MS_Sun'],live['MS_Sky'],BASE+'/Sky','WP')
        sky['weather'](mpc,live['MS_Sun'],BASE+'/Sky','WP')
        save('bindings',sequences())
    A.select_nothing()
    check_main(True)
    save('removed',sorted(removed))
    if not s.dry:
        boundaries(True)


def transfer(stage,explicit_source=None):
    source = P/'blender'/('publish/current.json' if stage=='current' else 'export/'+stage+'.json')
    if explicit_source is not None:
        source = explicit_source
    doc = read(source)
    meshes, items = core.validate(doc)
    assert set(items)==set(meshes) and set(items).isdisjoint(actors().keys()-{k for k,a in actors().items() if a.actor_has_tag(MARK)})
    for k,m in meshes.items():
        assert re.fullmatch(r'SM_WP_[a-zA-Z0-9_]+',k) and len(m['materials'])==1
        assert items[k]['position']==[0,0,0] and items[k]['yaw']==0 and items[k]['mesh']==k
    colors = doc['materials']
    assert all(re.fullmatch(r'M_WP_[a-zA-Z0-9_]+',k) for k in colors)
    # Preserve only the last, independent collision box from the original WalkLimit.
    limit, = [m for m in read(ROOT/'Art/MarketSquare-2B.json')['meshes'] if m['name']=='SM_WalkLimit']
    assert len(limit['faces'])==60
    key = 'SM_WP_PocketGuard'
    colors['M_WP_Guard'] = [.25,.25,.25,1.,0.]
    meshes[key] = dict(name=key,kind='barrier',materials=['M_WP_Guard'],vertices=limit['vertices'],
                       faces=limit['faces'][-12:],slots=[0]*12,visible=False,collision=True)
    items[key] = dict(id=key,mesh=key,name=key,position=[0,0,0],yaw=0)
    return SimpleNamespace(items=items,meshes=meshes,palette=colors,source=sha(source),
                           ids=core.signatures(doc),missing=doc['missing'])


def verify(s, geometry=True):
    if not getattr(s,'portable',False):
        check_main(True)
    if not s.dry:
        sequences()
        boundaries(False)
    assert set(s.actors)==set(s.meshes)
    assert set(s.actors)=={a.get_actor_label() for a in u.GameplayStatics.get_all_actors_of_class(
        ED.get_editor_world(),u.Actor) if a.actor_has_tag(MARK)}
    errors = {}
    for k,m in s.meshes.items():
        a = s.actors[k]
        c = a.static_mesh_component
        sm = c.static_mesh
        assert a.get_actor_label()==k and a.actor_has_tag(MARK) and a.actor_has_tag(k)
        assert a.get_actor_location()==pos(0,0,0) and a.get_actor_rotation()==u.Rotator()
        assert a.get_actor_scale3d()==V(1,1,1) and sm==s.assets[k]
        assert c.is_visible()==m['visible'] and c.get_editor_property('hidden_in_game')!=m['visible']
        assert a.get_actor_enable_collision()==m['collision']
        assert str(c.get_collision_profile_name())==('BlockAll' if m['collision'] else 'NoCollision')
        if m['collision']:
            body = sm.get_editor_property('body_setup')
            assert body.get_editor_property('collision_trace_flag')==core.COMPLEX
            assert body.get_editor_property('double_sided_geometry')
        assert sm.get_num_triangles(0)==len(m['faces']) and sm.get_num_sections(0)==1
        mat = s.mats[m['materials'][0]]
        assert sm.get_material(0)==mat and list(c.get_materials())==[mat]
        if geometry:
            witness = s
            if s.dry and s.stages[-1]!='current' and m['kind']=='terrain':
                # The frozen dry transfer has seven negative-area slivers, escalated to geography.
                # Compare vertices and slot order on this diagnostic batch. Final winding is mandatory.
                witness = SimpleNamespace(assets=s.assets,meshes={k:dict(m,kind='dry_diagnostic')})
            errors[k] = core.readback(witness,k)
    lib = u.MaterialEditingLibrary
    for name,mat in s.mats.items():
        assert mat.get_editor_property('parent')==s.master
        col = lib.get_material_instance_vector_parameter_value(mat,'Color')
        values = [col.r,col.g,col.b,lib.get_material_instance_scalar_parameter_value(mat,'Rough'),
                  lib.get_material_instance_scalar_parameter_value(mat,'Metal')]
        assert math.dist(values,s.palette[name])<.00001,name
    return errors


def restore(s):
    assert s.world==package() and (s.dry or package()==MAP)
    if s.stages:
        verify(s,False)
    assert L.load_level(MAIN,u.LevelEditorUnsavedChangesPolicy.DISCARD if s.dry else u.LevelEditorUnsavedChangesPolicy.FAIL)
    delattr(sys,SESSION)
    if s.original_camera:
        ED.set_level_viewport_camera_info(*s.original_camera)
    check_main()
    print('WP restored',package())

def make_sm(s,k,m,mat,sig):
    if s.dry:
        sm,_ = core.mesh(s,m,[mat])
    else:
        path = BASE+'/Meshes/'+k+'_'+sig[:16]
        assert not E.does_asset_exist(path)
        local = [V(100*x,-100*y,100*z) for x,y,z in m['vertices']]
        buf = u.GeometryScriptSimpleMeshBuffers()
        buf.vertices = [local[j] for face in m['faces'] for j in face]
        buf.triangles = [u.IntVector(i,i+1,i+2) for i in range(0,3*len(m['faces']),3)]
        buf.uv0 = [u.Vector2D(0,0),u.Vector2D(1,0),u.Vector2D(0,1)]*len(m['faces'])
        dyn = u.DynamicMesh()
        dyn.append_buffers_to_mesh(buf)
        dyn.set_per_face_normals()
        assert dyn.get_triangle_count()==len(m['faces'])
        opts = u.GeometryScriptCreateNewStaticMeshAssetOptions()
        opts.enable_collision = m['collision']
        opts.collision_mode = core.COMPLEX
        opts.enable_recompute_normals = False
        opts.enable_recompute_tangents = True
        sm,status = u.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(dyn,path,opts)
        assert status==u.GeometryScriptOutcomePins.SUCCESS and sm.get_path_name().split('.')[0]==path
        sm.set_material(0,mat)
    if m['collision']:
        sm.get_editor_property('body_setup').set_editor_property('double_sided_geometry',True)
    if not s.dry:
        store_asset(sm,sig)
    return sm


def update(s,stage):
    start = perf_counter()
    if s.stages:
        verify(s)
    source = {'rollback':'base','repeat':'current'}.get(stage,stage)
    data = transfer(source)
    if s.stages:
        assert data.items==s.records and set(data.ids)==set(s.ids)
        changed = sorted(k for k in data.ids if data.ids[k]!=s.ids[k])
        assert changed==(['VGIN:2317361'] if stage in ('changed','rollback') else [])
        if not changed:
            assert data.source==s.source
    else:
        assert stage=='current' or s.dry and stage=='base'
        check_main(True)
        changed = []
    if s.dry and source!='current':
        assert sha(P/'blender/export/base.json')=='d510153a546f870510e3511879ac8bb0bee9b27fffe8889bc384651e26885b48'
    else:
        check_publish(data)
    added, built, rebound, edits = [], [], [], []
    for key,color in data.palette.items():
        if s.palette.get(key)==color:
            continue
        mat = core.material(s,key,color) if s.dry else make_mat(s,key,color)
        s.mats[key] = mat
        edits.append(key)
    for k,m in data.meshes.items():
        name = m['materials'][0]
        sig = core.digest([BUILDER,m,data.palette[name]])
        if s.hashes.get(k)==sig:
            continue
        if sig not in s.history:
            s.history[sig] = make_sm(s,k,m,s.mats[name],sig)
            built.append(k)
        s.assets[k] = s.history[sig]
        s.hashes[k] = sig
        if k not in s.actors:
            a = A.spawn_actor_from_class(u.StaticMeshActor,pos(0,0,0),u.Rotator(),s.dry)
            assert a and a.get_world()==ED.get_editor_world()
            a.set_actor_label(k)
            a.set_editor_property('tags',[u.Name(MARK),u.Name(k)])
            if not s.dry:
                a.set_folder_path('WilliamPilot/'+m['kind'])
            s.actors[k] = a
            added.append(k)
        else:
            a = s.actors[k]
            rebound.append(k)
        c = a.static_mesh_component
        c.set_static_mesh(s.assets[k])
        c.set_collision_profile_name('BlockAll' if m['collision'] else 'NoCollision')
        a.set_actor_enable_collision(m['collision'])
        c.set_visibility(m['visible'],True)
        c.set_hidden_in_game(not m['visible'],True)
        c.set_cast_shadow(m['visible'])
    if added:
        A.select_nothing()
    s.meshes,s.records,s.palette,s.ids,s.source = data.meshes,data.items,data.palette,data.ids,data.source
    s.stages.append(stage)
    errors = verify(s)
    result = dict(source=data.source,stage=stage,built=built,finishes=edits,added=added,rebound=rebound,
                  assets={k:a.get_path_name() for k,a in s.assets.items()},ids=len(s.ids),changed=changed,
                  triangles=sum(len(m['faces']) for m in s.meshes.values()),readback_cm=errors,
                  elapsed_s=perf_counter()-start,working_set_mib=core.memory_mib())
    save(stage,result)
    if stage=='rollback':
        assert result['assets']==read(OUT/'base.json')['assets']
    print('WP update',stage,len(s.ids),len(built),len(rebound),round(result['elapsed_s'],2))


def conflict(s):
    assert s.dry
    key = 'SM_WP_C1_road_block'
    actor = s.actors[key]
    before = contents()
    c = actor.static_mesh_component
    try:
        c.set_visibility(False,True)
        assert not c.is_visible()
        try:
            update(s,'base_repeat')
        except AssertionError as e:
            assert e.__traceback__.tb_next.tb_frame.f_code.co_name=='update'
            assert e.__traceback__.tb_next.tb_next.tb_frame.f_code.co_name=='verify'
        else:
            raise RuntimeError('Unrecognized manual edit')
    finally:
        c.set_visibility(True,True)
    verify(s)
    assert before==contents()
    save('conflict',dict(key=key,change='manually hidden',rejected=True,restored=True))

def published_report():
    return read(P/'blender/checks'/read(OUT/'approved.json')['run']/'report.json')


def check_publish(data):
    root = P/'blender/publish'
    index = read(root/'index/dependencies.json')
    report = published_report()
    assert report['phase']=='final' and report['refused_reseed']
    assert data.source == index['transfer_sha256'] == report['base_sha256'] == read(OUT/'approved.json')['sha']
    assert set(data.ids)==set(index['objects']) and not data.missing
    assert report['source_sha256']==sha(P/'geo/final/tiles/T_C1.json')
    assert all(sha(ART/k)==v for k,v in report['files'].items())
    for key,item in index['meshes'].items():
        package_file = root/'batches'/(item['sha256']+'.json')
        assert sha(package_file)==item['sha256'] and read(package_file)==data.meshes[key]
        assert data.items[key]==index['instances'][key]
        m = data.meshes[key]
        if m['kind'] in ('terrain','water','riverbed','road'):
            for face in m['faces']:
                a,b,c = [m['vertices'][i] for i in face]
                assert (b[0]-a[0])*(c[1]-a[1]) > (b[1]-a[1])*(c[0]-a[0]), (key,face)
    assert set(index['meshes'])==set(data.meshes)-{'SM_WP_PocketGuard'}


def store_asset(asset,sig):
    assert package()==MAP and asset.get_path_name().startswith(BASE+'/')
    E.set_metadata_tag(asset,'WP_Fingerprint',sig)
    assert E.save_loaded_asset(asset,False)
    assert str(E.get_metadata_tag(asset,'WP_Fingerprint'))==sig


def create(name,cls,factory):
    folder = BASE+'/Materials'
    assert package()==MAP and not E.does_asset_exist(folder+'/'+name)
    obj = u.AssetToolsHelpers.get_asset_tools().create_asset(name,folder,cls,factory())
    assert obj and obj.get_path_name().split('.')[0]==folder+'/'+name
    return obj


def make_mat(s,name,values):
    lib = u.MaterialEditingLibrary
    if not hasattr(s,'master'):
        master = create('M_WP_Flat',u.Material,u.MaterialFactoryNew)
        mp = u.MaterialProperty
        for i,(key,prop) in enumerate([('Color',mp.MP_BASE_COLOR),('Rough',mp.MP_ROUGHNESS),
                                        ('Metal',mp.MP_METALLIC)]):
            cls = u.MaterialExpressionScalarParameter if i else u.MaterialExpressionVectorParameter
            node = lib.create_material_expression(master,cls,-320,i*170)
            node.set_editor_property('parameter_name',key)
            assert lib.connect_material_property(node,'',prop)
        lib.recompile_material(master)
        store_asset(master,BUILDER)
        s.master = master
    sig = core.digest([BUILDER,name,values])
    mat = create('MI_'+name[2:]+'_'+sig[:16],u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew)
    lib.set_material_instance_parent(mat,s.master)
    assert lib.set_material_instance_vector_parameter_value(mat,'Color',u.LinearColor(*values[:3],1))
    assert lib.set_material_instance_scalar_parameter_value(mat,'Rough',values[3])
    assert lib.set_material_instance_scalar_parameter_value(mat,'Metal',values[4])
    if name=='M_WP_road':
        opts = mat.get_editor_property('base_property_overrides')
        opts.set_editor_property('override_two_sided',True)
        opts.set_editor_property('two_sided',True)
        mat.set_editor_property('base_property_overrides',opts)
    lib.update_material_instance(mat)
    store_asset(mat,sig)
    return mat


def commit(s):
    assert package()==MAP and not s.dry and s.stages==['current']
    check_publish(transfer('current'))
    verify(s)
    route = read(OUT/'routes_current.json')
    assert all(row[2] is not None for row in route['controls'].values())
    assert all(not path['blocks'] and not path['steps'] for path in route['paths'].values())
    assert not IO.get_dirty_content_packages()
    A.select_nothing()
    assert L.save_current_level()
    s.committed = True
    save('installed',dict(source=s.source,packages=contents(),mesh_hashes=s.hashes,
        actors={k:a.get_path_name() for k,a in s.actors.items()},
        meshes={k:a.get_path_name() for k,a in s.assets.items()},
        materials={k:a.get_path_name() for k,a in s.mats.items()},master=s.master.get_path_name(),
        level=MAP,bindings=sequences(),entries={o['id']:dict(actor=k,start=o['start'],count=o['count'],
        pivot=o['pivot'],signature=s.ids[o['id']]) for k,m in s.meshes.items() for o in m.get('objects',[])}))
    print('WP installed',MAP,len(contents()))


def reopen():
    assert package()==MAIN and not hasattr(sys,SESSION)
    installed = read(OUT/'installed.json')
    data = transfer('current')
    check_publish(data)
    assert installed['source']==data.source and installed['packages']==contents()
    camera = ED.get_level_viewport_camera_info()
    u.collect_garbage()
    assert L.load_level(MAP,u.LevelEditorUnsavedChangesPolicy.FAIL)
    live = actors()
    s = SimpleNamespace(world=MAP,dry=False,original_camera=camera,history={},stages=['reopen'],
                        assets={k:u.load_asset(path) for k,path in installed['meshes'].items()},
                        mats={k:u.load_asset(path) for k,path in installed['materials'].items()},
                        master=u.load_asset(installed['master']),meshes=data.meshes,palette=data.palette,
                        ids=data.ids,source=data.source,records=data.items,hashes=installed['mesh_hashes'],
                        actors={k:live[k] for k in installed['actors']},committed=True,disk=contents())
    setattr(sys,SESSION,s)
    assert all(a.get_path_name()==installed['actors'][k] for k,a in s.actors.items())
    assert all(str(E.get_metadata_tag(sm,'WP_Fingerprint'))==s.hashes[k] for k,sm in s.assets.items())
    assert sequences()==installed['bindings']
    errors = verify(s)
    save('reopen',dict(world=package(),actor_count=len(live),readback_cm=errors,bindings=sequences(),
        retained_components={k:component(a) for k,a in live.items() if isinstance(a,u.StaticMeshActor)}))
    print('WP reopened',len(live),max(errors.values()))


def play(s,bridge=False):
    """Use the existing walking test driver, only replacing its map, output, and route."""
    assert s.committed and package()==MAP
    verify(s,False)
    test = importlib.util.spec_from_file_location('wp_walk',ROOT/'tools/unreal/walk_2b.py')
    driver = importlib.util.module_from_spec(test)
    test.loader.exec_module(driver)
    driver.MAP = MAP
    driver.REPORT = OUT/'play.json'
    driver.ROUTE = [('Walker',6.7,7),('William',0,1.1),('Caroline_exit',-14,1.1),
                    ('Extension',-56,1.1),('William_east',-72,1.1)]
    if bridge:
        for name,idx in [('Chatham_approach',714),('Chatham_deck',810)]:
            x,y = read(P/'geo/routes.json')['east'][idx]
            driver.ROUTE.append((name,(-2*x-y)/math.sqrt(5),(x-2*y)/math.sqrt(5)))
    n = len(driver.ROUTE)-1
    driver.LEGS = [('outbound',i,i+1) for i in range(n)]+[('return',i,i-1) for i in range(n,0,-1)]
    class PilotWalk(driver.Loop):
        def write(self):
            # A file watcher holding play.json can block atomic replacement on Windows.
            now = driver.time.monotonic()
            self.report.update(elapsed_s=round(now-self.started,2),distance_m=round(self.travel/100,2),
                               legs_complete=self.leg,legs_total=len(driver.LEGS))
            if self.report['status']!='running':
                save('play_bridge' if bridge else 'play',self.report)
            self.next_write = now+1
    PilotWalk().start()


def xy(x,y):
    return [(-2*x+y)/math.sqrt(5),(-x-2*y)/math.sqrt(5)]


def floor(x,y,ignored):
    h = u.SystemLibrary.line_trace_single(ED.get_editor_world(),pos(x,y,50),pos(x,y,-10),
        u.TraceTypeQuery.ECC_VISIBILITY, False, ignored, u.DrawDebugTrace.NONE)
    if h:
        item = h.to_dict()
        return [x,y,item['impact_point'].z/100+10,item['hit_actor'].get_actor_label()]
    return [x,y,None,None]


def capture(s):
    base = not s.stages
    if base:
        assert s.dry
        check_main()
    else:
        verify(s,False)
    ignore = [actors()['MS_Walker']]
    cams = {}
    for name,a,b,c,d,pitch in [('MS01',6.5,7,7,55,0),('MS02',7,41.4,81,41.2,6),
        ('MS03',51,41.4,81,40.7,6),('MS04',77.6,24,91,23,2),('MS05',91,21,42,41.2,-6),
        ('George',48.75,121,48.75,83,-2),('MS06',93,6,4,6,-4),('east',6.7,7,-65,7,-3),('west',93,6,161,6,0)]:
        x,y = xy(a,b)
        z = floor(x,y,ignore)[2]+1.68
        tx,ty = xy(c,d)
        cams[name] = [[x,y,z],[tx,ty,z+math.dist([x,y],[tx,ty])*math.tan(math.radians(pitch))],78]
    if not base:
        for k,v in read(OUT/'before_views.json').items():
            assert math.dist(v[0],cams[k][0])<.001,(k,v,cams[k])
            cams[k] = v
        points = read(P/'geo/routes.json')
        for key,i in [('east',670),('west',100)]:
            x,y = points[key][i]
            xx,yy = points[key][i+80]
            z = floor(x,y,ignore)[2]
            cams['william_'+key] = [[x,y,z+1.68],[xx,yy,z+1.68],78]
        for k,i,j in [('approach',775,865),('deck',942,830)]:
            x,y = points['east'][i]
            xx,yy = points['east'][j]
            z = floor(x,y,ignore)[2]
            zz = floor(xx,yy,ignore)[2]
            cams[k] = [[x,y,z+1.68],[xx,yy,zz+1.3],78]
        cams['overview'] = [[166,-310,300],[-20,0,10],74]
    stage = 'before' if base else 'pilot'
    save(stage+'_views',cams)
    core.VIEWS = cams
    core.verify = lambda *_: None
    context = SimpleNamespace(world=s.world,actors={},meshes={},records={},stages=[stage])
    try:
        core.capture(context,list(cams))
    finally:
        for a in context.actors.values():
            assert A.destroy_actor(a)
    print('WP frames',stage,len(cams))


def routes(s):
    verify(s,False)
    live = actors()
    ignore = [live['MS_Walker']]
    result = {}
    control = {k:floor(*xy(a,b),ignore) for k,a,b in [
        ('William_Caroline',0,0),('William_PrincessAnne',100,0),('George_PrincessAnne',100,121),
        ('George_Caroline',0,121),('alley_Caroline',7,41.4),('alley_square',51,41.4),('alley_George',48.75,116.5)]}
    cfg = read(P/'geo/routes.json')
    cfg['alley'] = [xy(i*.5,41.4) for i in range(103)]
    turn = [(48.75,121),(48.75,76),(50.5,68),(52.7,61),(53.6,58.1),(53.6,41.4)]
    cfg['george'] = []
    for a,b in zip(turn,turn[1:]):
        count = math.ceil(math.dist(a,b)/.5)
        cfg['george'].extend(xy(*(x+(y-x)*i/count for x,y in zip(a,b))) for i in range(count))
    cfg['george'].append(xy(*turn[-1]))
    for j in [-1,1]:
        cfg['Caroline_'+str(j)] = [xy(i*.25,41.05+3*j) for i in range(61)]
        cfg['George_'+str(j)] = [xy(48.75+j,121-i*.25) for i in range(61)]
    combined = dict(live,**s.actors)
    for key,line in cfg.items():
        rows = [floor(x,y,ignore) for x,y in line]
        bad, steps, duplicates = [], [], []
        for i,(x,y,z,actor) in enumerate(rows):
            if actor and actor in combined:
                nxt = floor(x,y,ignore+[combined[actor]])
                if nxt[2] is not None and abs(nxt[2]-z)<.75:
                    duplicates.append([i,nxt[3],nxt[2]-z])
        for i,(a,b) in enumerate(zip(rows,rows[1:])):
            if None in (a[2],b[2]):
                bad.append([i,'no floor'])
                continue
            if abs(b[2]-a[2])>.15:
                steps.append([i,b[2]-a[2]])
            hit = u.SystemLibrary.capsule_trace_single(ED.get_editor_world(),pos(*a[:2],a[2]+1),
                pos(*b[:2],b[2]+1),35.,88.,u.TraceTypeQuery.ECC_VISIBILITY,False,ignore,u.DrawDebugTrace.NONE)
            if hit:
                bad.append([i,hit.to_dict()['hit_actor'].get_actor_label()])
        result[key] = dict(floors=rows,blocks=bad,steps=steps,secondary=duplicates)
        print('WP route',key,len(rows),'blocked',len(bad),bad[:3],'steps',len(steps),steps[:3])
    assert 'SM_WalkLimit' not in live and 'SM_Apron' not in live
    start,end = xy(49,29),xy(51,29)
    guard = s.actors['SM_WP_PocketGuard']
    hit = u.SystemLibrary.line_trace_single(ED.get_editor_world(),pos(*start,15),pos(*end,15),
        u.TraceTypeQuery.ECC_VISIBILITY,False,[a for a in combined.values() if a!=guard],u.DrawDebugTrace.NONE)
    assert hit and hit.to_dict()['hit_actor']==guard
    save('routes_'+s.stages[-1],dict(pocket=True,controls=control,paths=result,sha=sha(P/'geo/routes.json')))


def boundaries(create=False):
    """Visible geometry stops at +/-250 m. Keep the temporary perimeter inside the cut."""
    assert package()==MAP
    cube = u.load_asset('/Engine/BasicShapes/Cube')
    live = actors()
    walls = {}
    for key,x,y,sx,sy in [('East',249,0,2,500),('West',-249,0,2,500),
                           ('North',0,249,500,2),('South',0,-249,500,2)]:
        name = 'WP_PilotLimit_'+key
        if create:
            assert name not in live
            a = A.spawn_actor_from_class(u.StaticMeshActor,pos(x,y,40))
            a.set_actor_label(name)
            a.set_actor_scale3d(V(sx,sy,180))
            a.set_folder_path('WilliamPilot/TemporaryLimits')
            a.set_editor_property('tags',[u.Name('WP_PilotLimit')])
            c = a.static_mesh_component
            c.set_static_mesh(cube)
            c.set_collision_profile_name('BlockAll')
            c.set_visibility(False,True)
            c.set_hidden_in_game(True,True)
            c.set_cast_shadow(False)
        else:
            a = live[name]
            c = a.static_mesh_component
        walls[key] = a
        assert a.actor_has_tag('WP_PilotLimit') and a.get_actor_enable_collision()
        assert a.get_actor_location()==pos(x,y,40) and a.get_actor_scale3d()==V(sx,sy,180)
        assert a.get_actor_rotation()==u.Rotator() and c.static_mesh==cube
        assert not c.is_visible() and c.get_editor_property('hidden_in_game')
        assert str(c.get_collision_profile_name())=='BlockAll'
    if create:
        A.select_nothing()
    assert sum(a.actor_has_tag('WP_PilotLimit') for a in actors().values())==4
    checks = []
    for key,sx,sy in [('East',1,0),('West',-1,0),('North',0,1),('South',0,-1)]:
        for across,z in [(-220,40),(0,40),(220,40)]+([(120,14.25)] if key=='East' else []):
            start = pos(246*sx+abs(sy)*across,246*sy+abs(sx)*across,z)
            end = pos(251*sx+abs(sy)*across,251*sy+abs(sx)*across,z)
            h = u.SystemLibrary.capsule_trace_single(ED.get_editor_world(),start,end,35.,88.,
                u.TraceTypeQuery.ECC_VISIBILITY,False,[],u.DrawDebugTrace.NONE)
            assert h and h.to_dict()['hit_actor']==walls[key], (key,across)
            checks.append(dict(key=key,across=across,z=z,impact_cm=h.to_dict()['impact_point'].to_tuple()))
    return checks


def step(stage):
    if not __debug__:
        raise RuntimeError('Enable assertions')
    assert Path(__file__).resolve() == ROOT/'tools/phase4handoff/ue_pilot.py'
    s = getattr(sys,SESSION,None)
    audit(stage+':before',s is not None)
    if s:
        assert package()==s.world and contents()==s.disk
    try:
        if stage=='scratch':
            start(True)
        elif stage=='pilot':
            raise ValueError('Use publish_initial() for one-call recovery')
        elif stage=='prepare':
            prepare(s)
        elif stage in ('base','base_repeat','changed','rollback','current','repeat'):
            update(s,stage)
        elif stage=='conflict':
            conflict(s)
        elif stage=='routes':
            routes(s)
        elif stage=='capture':
            capture(s)
        elif stage=='commit':
            commit(s)
        elif stage=='open':
            reopen()
        elif stage in ('play','play_bridge'):
            play(s,stage=='play_bridge')
        elif stage=='restore':
            restore(s)
        else:
            raise ValueError(stage)
    except Exception:
        audit(stage+':failed',True)
        raise
    active = getattr(sys,SESSION,None)
    if active:
        active.disk = contents()
    if stage not in ('play','play_bridge'):
        audit(stage+':after',active is not None and stage not in ('commit','open'))


def publish_initial():
    """Bootstrap only, with verified staging reports. Future edits use ue_reimport.run().
    Start on clean Main. Run synchronously so no intervening editor edits can be discarded.
    """
    if not __debug__:
        raise RuntimeError('Assertions required')
    assert Path(__file__).resolve()==ROOT/'tools/phase4handoff/ue_pilot.py'
    audit('bootstrap:before')
    registry = Path(__file__).with_name('ue_pilot_registry.json')
    assert package()==MAIN and not contents() and not registry.exists() and not hasattr(sys,SESSION)
    camera = ED.get_level_viewport_camera_info()
    try:
        start(False)
        s = getattr(sys,SESSION)
        s.disk = contents()
        step('prepare')
        save('limits',boundaries())
        for stage in ('current','routes','commit'):
            step(stage)
        info = read(OUT/'installed.json')
        info['palette'] = s.palette
        with registry.open('x',encoding='utf8') as f:
            f.write(json.dumps(info,sort_keys=True,separators=(',',':'))+'\n')
    finally:
        # Exclusive, synchronous creation of a new private map. Never discard an existing map.
        if package()==MAP and all(p.get_path_name()==MAP for p in IO.get_dirty_map_packages()):
            assert L.load_level(MAIN,u.LevelEditorUnsavedChangesPolicy.DISCARD)
        if package()==MAIN:
            if hasattr(sys,SESSION):
                delattr(sys,SESSION)
            if camera:
                ED.set_level_viewport_camera_info(*camera)
        audit('bootstrap:after')
