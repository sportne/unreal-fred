"""C3 regional assembly, UE 5.9 via MCP. Keep the editor exclusive and clean.
trial(label,manifest_sha) creates only a disposable copy of Downtown.
"""
from pathlib import Path
from time import perf_counter
from types import SimpleNamespace as NS
import hashlib
import importlib.util
import json
import math
import re
import runpy
import uuid
import unreal as u


def load_module(stem):
    spec = importlib.util.spec_from_file_location(stem,Path(__file__).with_name(stem+'.py'))
    obj = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj


reader,city = load_module('ue_c3_reader'),load_module('ue_c2')
wp,core = city.wp,city.core
ROOT,P,OUT,BASE,MAP,DISK = reader.ROOT,reader.P,reader.OUT,reader.BASE,reader.MAP,reader.DISK
A,ED,IO,L,pos = wp.A,wp.ED,wp.IO,wp.L,wp.pos
read,sha,save = wp.read,wp.sha,wp.save
MARK = 'WP_C3'
city.BASE = BASE
wp.BASE,wp.MAP,wp.DISK,wp.OUT = BASE,MAP,DISK,OUT
wp.BUILDER = 'Region1'


def protected():
    return {**city.protected(),reader.C2.name:sha(reader.C2)}


def initial():
    if not __debug__:
        raise RuntimeError('Enable assertions')
    city.pilot.clean()
    assert wp.package() in {reader.TEMPLATE,city.TEMPLATE,wp.MAIN}
    assert not A.get_selected_level_actors()
    assert DISK.resolve()==DISK and reader.REG.resolve()==reader.REG
    assert not reader.REG.with_suffix('.pending').exists()
    pilot,ring,_ = reader.existing()
    return NS(origin=wp.package(),camera=ED.get_level_viewport_camera_info(),before=protected(),
              disk=wp.contents(),pilot=pilot,ring=ring)


def retained(s):
    live = wp.actors()
    assert not any(a.actor_has_tag('WP_PilotLimit') for a in live.values())
    assert 'MS_Walker' in live and 'SM_WalkLimit' not in live and 'SM_Apron' not in live
    for cls,n in [(u.SkyLight,1),(u.DirectionalLight,1),(u.LevelSequenceActor,2)]:
        assert sum(isinstance(a,cls) for a in live.values())==n
    for reg,tag in [(s.pilot,'WP_C1'),(s.ring,'WP_C2')]:
        assert set(reg['actors'])=={k for k,a in live.items() if a.actor_has_tag(tag)}
        for k,v in reg['meshes'].items():
            actor = live[k]
            assert actor.static_mesh_component.static_mesh.get_path_name()==v
            assert actor.get_actor_location()==pos(0,0,0) and actor.get_actor_rotation()==u.Rotator()
            assert actor.get_actor_scale3d()==wp.V(1,1,1)
    return {k:a.get_path_name() for k,a in live.items() if not a.actor_has_tag(MARK)}


def setup(s,dry):
    s.dry,s.world = dry,wp.package()
    assert s.world.startswith('/Temp/Untitled') if dry else s.world==MAP
    s.master = u.load_asset(s.pilot['master'])
    s.palette,s.colors,s.mats,s.history,s.actors,s.rows,s.groups = {},{},{},{},{},{},{}
    if dry:
        s.owner = u.DynamicMesh(name='C0Trial_'+uuid.uuid4().hex)
    live = wp.actors()
    limits = [k for k,a in live.items() if a.actor_has_tag('WP_PilotLimit')]
    assert set(limits)=={'WP_PilotLimit_'+d for d in ('East','West','North','South')}
    for k in limits:
        assert A.destroy_actor(live[k])
    A.select_nothing()
    s.base = retained(s)


def restore(s):
    assert s.world==wp.package() and not ED.get_game_world() and not L.is_in_play_in_editor()
    assert not IO.get_dirty_content_packages()
    assert all(p.get_path_name()==s.world for p in IO.get_dirty_map_packages())
    assert s.world.startswith('/Temp/Untitled') if s.dry else s.world==MAP
    assert L.load_level(s.origin,u.LevelEditorUnsavedChangesPolicy.DISCARD)
    if s.camera:
        ED.set_level_viewport_camera_info(*s.camera)
    city.pilot.clean()
    assert wp.package()==s.origin and protected()==s.before
    if s.dry:
        assert s.disk==wp.contents()


def palette(s,colors):
    lib = u.MaterialEditingLibrary
    for name,rgb in colors.items():
        assert re.fullmatch('M_WP_[a-zA-Z0-9_]+',name)
        if name in s.mats:
            assert s.palette[name]==rgb,name
            continue
        if s.ring['palette'].get(name)==rgb:
            mat = u.load_asset(s.ring['materials'][name])
        else:
            mat = city.material(s,name,rgb)
        assert mat.get_editor_property('parent')==s.master
        c = lib.get_material_instance_vector_parameter_value(mat,'Color')
        actual = [c.r,c.g,c.b,lib.get_material_instance_scalar_parameter_value(mat,'Rough'),
                  lib.get_material_instance_scalar_parameter_value(mat,'Metal')]
        assert math.dist(actual,rgb)<.00001,name
        s.mats[name],s.palette[name] = mat,rgb


def readback(asset,m,tag):
    """Measure all LOD0 corners in local centimetres. Actor placement is checked separately."""
    actual,status = u.GeometryScript_AssetUtils.copy_mesh_from_static_mesh(
        asset,u.DynamicMesh(),u.GeometryScriptCopyMeshFromAssetOptions(),u.GeometryScriptMeshReadLOD())
    assert status==u.GeometryScriptOutcomePins.SUCCESS and actual.get_triangle_count()==len(m['faces'])
    reference = [wp.V(100*x,-100*y,100*z) for x,y,z in m['vertices']]
    upward = m['kind'] in ('terrain','terrain_far','road','riverbed','water')
    err = 0
    for i,(ia,ib,ic) in enumerate(m['faces']):
        valid,a,b,c = actual.get_triangle_positions(i)
        assert valid and actual.get_triangle_material_id(i)==(0,True),(m['name'],i)
        delta = max((a-reference[ia]).length(),(b-reference[ib]).length(),(c-reference[ic]).length())
        if delta>(.05 if tag=='C399' else .01):
            owner = next(o for o in m['objects'] if o['start']<=i<o['start']+o['count'])
            assert owner['id']=='NTAD_NARN:391895:0' and delta<=.015,(m['name'],i,owner['id'],delta)
        err = max(err,delta)
        if upward:
            assert (b.y-a.y)*(c.x-a.x)>(b.x-a.x)*(c.y-a.y),(m['name'],i)
    return err*10


def actor_check(s,k):
    row,a = s.rows[k],s.actors[k]
    c = a.static_mesh_component
    sm = c.static_mesh
    assert a.get_actor_label()==k and all(a.actor_has_tag(n) for n in (MARK,k,row['tag'])),k
    assert a.get_world()==ED.get_editor_world() and a.get_actor_location()==pos(*row['pivot']),k
    assert a.get_actor_rotation()==u.Rotator() and a.get_actor_scale3d()==wp.V(1,1,1),k
    assert a.get_actor_enable_collision()==row['collision'] and c.is_visible()==row['visible'],k
    assert c.get_editor_property('hidden_in_game')!=row['visible'],k
    assert str(c.get_collision_profile_name())==('BlockAll' if row['collision'] else 'NoCollision')
    assert sm.get_path_name()==row['path'] and sm.get_num_triangles(0)==row['count'] and sm.get_num_sections(0)==1,k
    mat = s.mats[row['finish']]
    override=getattr(s,'overrides',{}).get(row['kind'],mat)
    assert sm.get_material(0)==mat and list(c.get_materials())==[override],k
    if row['collision']:
        body = sm.get_editor_property('body_setup')
        assert body.get_editor_property('collision_trace_flag')==core.COMPLEX
        assert body.get_editor_property('double_sided_geometry')
    if not s.dry:
        assert str(wp.E.get_metadata_tag(sm,'WP_Fingerprint'))==row['hash']


def build(s,tag,m,sig):
    key,finish = m['name'],m['materials'][0]
    if sig not in s.history:
        try:
            wp.BASE = BASE+'/'+tag
            sm = wp.make_sm(s,key,m,s.mats[finish],sig)
        finally:
            wp.BASE = BASE
        s.history[sig] = sm
        created = True
    else:
        sm = s.history[sig]
        created = False
    pivot = reader.group_pivot(tag)
    if key not in s.actors:
        actor = A.spawn_actor_from_class(u.StaticMeshActor,pos(*pivot),u.Rotator(),s.dry)
        actor.set_actor_label(key)
        actor.set_editor_property('tags',[u.Name(x) for x in (MARK,tag,key)])
        if not s.dry:
            actor.set_folder_path('Fredericksburg/'+tag+'/'+m['kind'])
        s.actors[key] = actor
    a = s.actors[key]
    c = a.static_mesh_component
    if not s.dry:
        a.modify()
        c.modify()
    c.set_static_mesh(sm)
    if m['kind'] in getattr(s,'overrides',{}):
        c.set_material(0,s.overrides[m['kind']])
    c.set_collision_profile_name('BlockAll' if m['collision'] else 'NoCollision')
    a.set_actor_enable_collision(m['collision'])
    c.set_visibility(m['visible'],True)
    c.set_hidden_in_game(not m['visible'],True)
    c.set_cast_shadow(m['visible'] and m['kind']!='backdrop')
    s.rows[key] = dict(tag=tag,pivot=pivot,path=sm.get_path_name(),hash=sig,count=len(m['faces']),
                       collision=m['collision'],visible=m['visible'],finish=finish,kind=m['kind'])
    actor_check(s,key)
    s.rows[key]['error_mm'] = readback(sm,m,tag)
    return created


def apply_group(s,folder,meta,owners,expected=()):
    started = perf_counter()
    assert wp.package()==s.world
    tag = meta['tile']
    doc,index = reader.group(folder,meta,owners)
    meshes,items = core.validate(doc)
    ids = core.signatures(doc)
    changed,built,swapped = [],[],[]
    if tag in s.groups:
        prev = s.groups[tag]
        assert prev['ids'].keys()==ids.keys() and prev['keys']==sorted(meshes)
        for key in meshes:
            actor_check(s,key)
        changed = sorted(k for k,v in ids.items() if list(v)!=list(prev['ids'][k]))
    else:
        assert meshes.keys().isdisjoint(s.base) and meshes.keys().isdisjoint(s.actors)
    assert changed==sorted(expected),(tag,changed)
    palette(s,doc['materials'])
    for key,m in meshes.items():
        sig = core.digest([wp.BUILDER,index['meshes'][key]['sha256'],s.palette[m['materials'][0]]])
        if s.rows.get(key,{}).get('hash')==sig:
            continue
        if key in s.rows:
            swapped.append(key)
        if build(s,tag,m,sig):
            built.append(key)
    s.groups[tag] = dict(ids=ids,keys=sorted(meshes),source=meta['transfer_sha256'])
    A.select_nothing()
    report = dict(tag=tag,source=meta['transfer_sha256'],ids=len(ids),triangles=meta['triangles'],
                  built=built,swapped=swapped,changed=changed,max_mm=max(s.rows[k]['error_mm'] for k in meshes),
                  seconds=perf_counter()-started,mib=core.memory_mib())
    return report


def exits(s,phase):
    file = P/'exits'/phase/'ue.json'
    if not file.is_file():
        return None
    probes = read(file)
    actors = dict(wp.actors(),**s.actors)
    ignore = [a for k,a in actors.items() if not k.endswith('barrier_block_hidden')]
    bad = []
    for rec in probes:
        for start,end in [(rec['start'],rec['end']),(rec['end'],rec['start'])]:
            h = u.SystemLibrary.line_trace_single(ED.get_editor_world(),pos(*start),pos(*end),
                u.TraceTypeQuery.ECC_VISIBILITY,False,ignore,u.DrawDebugTrace.NONE)
            if bool(h)!=(rec['expect']=='hit'):
                bad.append([rec['id'],start,end,rec['expect']])
    return dict(count=2*len(probes),sha=sha(file),bad=bad)


def surfaces(s):
    """Probe an interior face on each saved or transient batch independently of neighboring geometry."""
    live = dict(wp.actors(),**s.actors)
    result = {}
    for key,a in s.actors.items():
        row = s.rows[key]
        mesh,status = u.GeometryScript_AssetUtils.copy_mesh_from_static_mesh(
            a.static_mesh_component.static_mesh,u.DynamicMesh(),u.GeometryScriptCopyMeshFromAssetOptions(),
            u.GeometryScriptMeshReadLOD())
        assert status==u.GeometryScriptOutcomePins.SUCCESS
        sample = None
        for face in range(0,row['count'],max(1,row['count']//32)):
            valid,x,y,z = mesh.get_triangle_positions(face)
            assert valid
            cross = (y-x).cross(z-x)
            size = cross.length()
            if sample is None or size>sample[0]:
                sample = (size,face,a.get_actor_location()+(x+y+z)/3,cross/size)
        _,face,p,n = sample
        h = u.SystemLibrary.line_trace_single(ED.get_editor_world(),p-n*20,p+n*20,
            u.TraceTypeQuery.ECC_VISIBILITY,False,[v for v in live.values() if v!=a],u.DrawDebugTrace.NONE)
        assert bool(h)==row['collision'],(key,face)
        if h:
            assert h.to_dict()['hit_actor']==a
        result[key]=dict(triangle=face,hit=bool(h),point_cm=p.to_tuple())
    return result


def targets(s,phase):
    data = P/'exits'/phase
    recs = read(data/'ue.json')
    live = dict(wp.actors(),**s.actors)
    barriers = {k:v for k,v in live.items() if k.endswith('barrier_block_hidden')}
    omit = [a for k,a in live.items() if k not in barriers]
    ground_ignore = [a for k,a in live.items() if not k.endswith(
        ('_road_block','_terrain_block','_terrain_far_block','_rail_block','_riverbed_block'))]
    floor_ignore = [a for k,a in live.items() if not k.endswith(
        ('_terrain_block','_terrain_far_block','_riverbed_block'))]
    def hit(a,b,ignore):
        h = u.SystemLibrary.line_trace_single(ED.get_editor_world(),pos(*a),pos(*b),
            u.TraceTypeQuery.ECC_VISIBILITY,False,ignore,u.DrawDebugTrace.NONE)
        if h:
            info=h.to_dict()
            return info['hit_actor'].get_actor_label(),info['impact_point'].z/100+10
    def floor(x,y,lower):
        return hit((x,y,150),(x,y,-20),floor_ignore if lower else ground_ignore)
    missed,walk,heights,midpoints,air = [],[],{},0,0
    for rec in recs:
        if rec['expect']!='hit':
            continue
        a,b,key=rec['start'],rec['end'],rec['id']
        x,y,z=[(p+q)/2 for p,q in zip(a,b)]
        dx,dy=(b[0]-x)/2,(b[1]-y)/2
        def pair(distance,height):
            return [[x+t*distance*dx,y+t*distance*dy,height] for t in (-1,1)]
        if not key.startswith('crossing/'):
            l,r=pair(.01,z)
            midpoints+=1
            if not hit(l,r,omit) or not hit(r,l,omit):
                missed.append([key,x,y,z])
        base=floor(x,y,False)
        low=floor(x,y,True)
        if not base:
            air+=1
            continue
        levels=[base]
        if low and abs(base[1]-low[1])>2:
            levels.append(low)
        for actor,level in levels:
            l,r=pair(1.0,level+1)
            guard=city.sweep(l,r,omit)
            heights.setdefault(actor,[0,0])[bool(guard)]+=1
            if key.startswith(('crossing/','rail_abutment:','under_deck:','X-')):
                walk.append([key,actor,round(level,4),guard])
    islands={}
    for name,x,y in [('near',189.521,115.028),('north',-451.479,1454.028)]:
        rows=[]
        for n in range(-160,161):
            p=floor(x+n,y,True)
            rows.append([n,p])
        islands[name] = rows
    return dict(short_rays=midpoints*2,missed=missed,height_checks=heights,no_ground=air,walk=walk,islands=islands)


def route_checks(s,phase):
    path = P/'geo'/phase/'routes.json'
    if not path.exists():
        return None
    ignore = [wp.actors()['MS_Walker']]
    result = {}
    for key,points in read(path).items():
        rows,bad,steps = [],[],[]
        for x,y in points:
            h = u.SystemLibrary.line_trace_single(ED.get_editor_world(),pos(x,y,150),pos(x,y,-30),
                u.TraceTypeQuery.ECC_VISIBILITY,False,ignore,u.DrawDebugTrace.NONE)
            if not h:
                bad.append([len(rows),'no floor'])
                rows.append(None)
                continue
            info=h.to_dict()
            z=info['impact_point'].z/100+10
            if rows and rows[-1]:
                ax,ay,az,_ = rows[-1]
                hit=city.sweep([ax,ay,az+1],[x,y,z+1],ignore)
                if hit:
                    bad.append([len(rows),hit])
                if abs(z-az)>.15:
                    steps.append([len(rows),z-az])
            rows.append([x,y,z,info['hit_actor'].get_actor_label()])
        result[key]=dict(floors=rows,bad=bad,steps=steps)
    return result


def trial(label,manifest_sha):
    """Check only the approved staged transfer. Exercise edits separately in ue_c3_install.rehearse."""
    s = initial()
    assert not s.disk and not reader.REG.exists() and not wp.E.does_asset_exist(MAP)
    root,record,owners = reader.staged(label,manifest_sha)
    folders = {k:root/k/'publish' for k in record['groups']}
    (OUT/label).mkdir(parents=True,exist_ok=True)
    city.pilot.clean()
    assert IO.new_map_from_template(reader.TEMPLATE,False)
    try:
        setup(s,True)
        rows = []
        for tag,entry in record['groups'].items():
            row = apply_group(s,folders[tag],entry,owners[tag])
            rows.append(row)
            save(label+'/'+tag,row)
        assert retained(s)==s.base
        for k in s.actors:
            actor_check(s,k)
        guards = exits(s,record['phase'])
        save(label+'/exits',guards)
        extra = targets(s,record['phase']) if not record['sample'] else None
        save(label+'/targets',extra)
        report = dict(manifest=manifest_sha,groups=rows,exits=guards,surfaces=surfaces(s),
                      routes=route_checks(s,record['phase']) if not record['sample'] else None,
                      meshes=s.rows,actors=len(s.actors),
                      triangles=sum(r['triangles'] for r in rows),protected=len(s.before),
                      script=sha(Path(__file__)),reader=sha(reader.Path(reader.__file__)))
    finally:
        restore(s)
    report['restored'] = s.origin
    save(label+'/trial',report)
    print('C3 trial',len(rows),report['triangles'],len(s.actors),guards and len(guards['bad']),s.origin)
