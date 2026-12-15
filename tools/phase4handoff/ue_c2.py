"""C2 extension of the saved WilliamPilot. Run in a clean, exclusive UE editor via MCP.
trial(label, reviewed_sha) verifies a staged Blender export in a disposable template.
"""
from pathlib import Path
from types import SimpleNamespace as NS
from time import perf_counter
import importlib.util
import json
import math
import re
import runpy
import shutil
import uuid
import unreal as u

spec = importlib.util.spec_from_file_location('pilot_io',Path(__file__).with_name('ue_reimport.py'))
pilot = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pilot)
wp = pilot.wp
core, ROOT, ED, A, IO, L, pos = wp.core, wp.ROOT, wp.ED, wp.A, wp.IO, wp.L, wp.pos
read, sha, save = wp.read, wp.sha, wp.save
TEMPLATE, PILOT = wp.MAP, wp.DISK
P = ROOT/'Saved/phase4c/c2'
OUT = P/'ue'
BASE = '/Game/World/C2'
MAP = BASE+'/L_Downtown'
DISK = ROOT/'Content/World/C2'
MARK = 'WP_C2'
REG = Path(__file__).with_name('ue_c2_registry.json')
# A private module instance. Only this extension owns these package destinations.
wp.MAP, wp.BASE, wp.DISK, wp.MARK, wp.OUT = MAP, BASE, DISK, MARK, OUT
wp.BUILDER = 'Downtown1'
C1 = read(pilot.REG)
ART = ROOT/'Art/World/WilliamRing'
wp.ART = ART
PUBLISH = P/'blender/publish'


def files(folder):
    return {p.relative_to(folder).as_posix():sha(p) for p in folder.rglob('*') if p.is_file()}


def protected():
    return {**pilot.protected(),pilot.REG.name:sha(pilot.REG)}


def initial():
    if not __debug__:
        raise RuntimeError('Requires assertions enabled')
    OUT.mkdir(parents=True,exist_ok=True)
    pilot.clean()
    assert wp.package() in {wp.MAIN,TEMPLATE} and not A.get_selected_level_actors()
    assert not REG.with_suffix('.pending').exists()
    assert DISK.resolve()==DISK and REG.resolve()==REG
    assert files(PILOT)==C1['packages'] and read(pilot.REG)==C1
    return NS(origin=wp.package(),camera=ED.get_level_viewport_camera_info(),
              before=protected(),disk=wp.contents())


def transfer(folder,approved=None):
    f = folder/'current.json'
    digest = sha(f)
    if approved:
        assert digest==approved
    index = read(folder/'index/dependencies.json')
    doc = read(f)
    meshes,items = core.validate(doc)
    ids = core.signatures(doc)
    assert index['transfer_sha256']==digest==sha(f)
    assert not doc['missing'] and set(ids)==set(index['objects'])
    assert set(ids).isdisjoint(C1['entries']) and set(ids).isdisjoint(C1['children'])
    assert meshes.keys()==items.keys()==index['meshes'].keys() and index['instances']==items
    assert all(re.fullmatch('M_WP_[a-zA-Z0-9_]+',k) for k in doc['materials'])
    for k,m in meshes.items():
        assert re.fullmatch('SM_WP_C2_[a-zA-Z0-9_]+',k) and len(m['materials'])==1
        assert items[k]['mesh']==k and items[k]['position']==[0,0,0] and items[k]['yaw']==0
        sig = index['meshes'][k]['sha256']
        assert re.fullmatch('[0-9a-f]{64}',sig)
        batch = folder/'batches'/(sig+'.json')
        assert sha(batch)==sig and read(batch)==m
    parts = pilot.children(meshes,(ART if folder==PUBLISH else folder.parent/'ready')/'registry/divisions.json')
    road = meshes['SM_WP_C2_road_block']
    assert all(any(all(sign*road['vertices'][j][axis]>=250 for j in f)
               for sign in (-1,1) for axis in (0,1)) for f in road['faces'])
    return NS(source=digest,meshes=meshes,palette=doc['materials'],ids=ids,parts=parts,items=items)


def retained():
    live = wp.actors()
    for cls,n in [(u.SkyLight,1),(u.DirectionalLight,1),(u.LevelSequenceActor,2)]:
        assert sum(isinstance(a,cls) for a in live.values())==n
    assert 'MS_Walker' in live and not {'SM_Apron','SM_WalkLimit'} & live.keys()
    assert set(C1['actors'])=={k for k,a in live.items() if a.actor_has_tag('WP_C1')}
    for key,path in C1['meshes'].items():
        a = live[key]
        assert a.static_mesh_component.static_mesh.get_path_name()==path
        assert a.get_actor_location()==pos(0,0,0)
        assert a.get_actor_rotation()==u.Rotator() and a.get_actor_scale3d()==wp.V(1,1,1)
    return {k:[a.get_class().get_name(),a.get_actor_location().to_tuple(),a.get_actor_enable_collision(),
               wp.component(a) if isinstance(a,u.StaticMeshActor) else None] for k,a in live.items()
            if not a.actor_has_tag(MARK) and not a.actor_has_tag('WP_PilotLimit')}


def sweep(a,b,ignored=()):
    h = u.SystemLibrary.capsule_trace_single(ED.get_editor_world(),pos(*a),pos(*b),35.,88.,
        u.TraceTypeQuery.ECC_VISIBILITY,False,list(ignored),u.DrawDebugTrace.NONE)
    return h.to_dict()['hit_actor'].get_actor_label() if h else None


def perimeter(move=False,radius=500):
    assert wp.package()==MAP or wp.package().startswith('/Temp/Untitled')
    live = wp.actors()
    assert sum(a.actor_has_tag('WP_PilotLimit') for a in live.values())==4
    checks = []
    for key,x,y in [('East',1,0),('West',-1,0),('North',0,1),('South',0,-1)]:
        name = 'WP_PilotLimit_'+key
        a = live[name]
        c = a.static_mesh_component
        assert a.actor_has_tag('WP_PilotLimit') and a.get_actor_enable_collision()
        assert c.static_mesh==u.load_asset('/Engine/BasicShapes/Cube')
        assert not c.is_visible() and c.get_editor_property('hidden_in_game')
        assert str(c.get_collision_profile_name())=='BlockAll'
        loc = pos((radius-1)*x,(radius-1)*y,40)
        scale = wp.V(2 if x else 2*radius,2 if y else 2*radius,180)
        if move:
            assert a.get_actor_location()==pos(249*x,249*y,40)
            a.set_actor_location(loc,False,True)
            a.set_actor_scale3d(scale)
            a.set_folder_path('Downtown/TemporaryLimits')
        assert a.get_actor_location()==loc and a.get_actor_scale3d()==scale and a.get_actor_rotation()==u.Rotator()
        for t in [-radius+4,0,radius-4]:
            def pt(d):
                return [d*x+abs(y)*t,d*y+abs(x)*t,60]
            assert sweep(pt(radius-5),pt(radius+1))==name,(key,t)
            assert not sweep(pt(245),pt(255)),(key,t)
            checks.append([key,t])
    return checks


def state(dry):
    s = NS(world=wp.package(),dry=dry,portable=True,actors={},assets={},hashes={},mats={},
           history={},colors={},palette={},master=u.load_asset(C1['master']),stages=[])
    if dry:
        assert s.world.startswith('/Temp/Untitled')
        s.owner = u.DynamicMesh(name='C0Trial_'+uuid.uuid4().hex)
    else:
        assert s.world==MAP
    return s


def material(s,name,color):
    if C1['palette'].get(name)==color:
        return u.load_asset(C1['materials'][name])
    sig = core.digest([wp.BUILDER,name,color])
    if sig not in s.colors:
        if s.dry:
            mat = core.transient(s,u.MaterialInstanceConstant,'MI_'+sig[:16])
            lib = u.MaterialEditingLibrary
            lib.set_material_instance_parent(mat,s.master)
            assert lib.set_material_instance_vector_parameter_value(mat,'Color',u.LinearColor(*color[:3],1))
            assert lib.set_material_instance_scalar_parameter_value(mat,'Rough',color[3])
            assert lib.set_material_instance_scalar_parameter_value(mat,'Metal',color[4])
            lib.update_material_instance(mat)
        else:
            path = BASE+'/Materials/MI_'+name[2:]+'_'+sig[:16]
            if wp.E.does_asset_exist(path):
                mat = u.load_asset(path)
                assert str(wp.E.get_metadata_tag(mat,'WP_Fingerprint'))==sig
            else:
                mat = wp.make_mat(s,name,color)
        s.colors[sig] = mat
    return s.colors[sig]


def verify(s,geometry=True):
    # Reuse the C1 mesh verifier. Downtown has its own perimeter and sequence bindings.
    if not s.dry:
        wp.sequences()
        perimeter()
    return wp.verify(NS(**dict(vars(s),dry=True)),geometry)


def apply(s,data,expected):
    assert wp.package()==s.world and (s.world.startswith('/Temp/Untitled') if s.dry else s.world==MAP)
    started = perf_counter()
    changed,built,rebound,added = [],[],[],[]
    if s.stages:
        verify(s,False)
        assert data.items==s.records and data.ids.keys()==s.ids.keys() and data.palette.keys()==s.palette.keys()
        changed = sorted(k for k in data.ids if s.ids[k]!=data.ids[k])
    else:
        assert set(data.items).isdisjoint(wp.actors())
    assert changed==sorted(expected),(changed,expected)
    for k,v in data.palette.items():
        if s.palette.get(k)!=v:
            s.mats[k] = material(s,k,v)
    for k,m in data.meshes.items():
        finish, = m['materials']
        sig = core.digest([wp.BUILDER,m,data.palette[finish]])
        if s.hashes.get(k)==sig:
            continue
        if sig not in s.history:
            path = BASE+'/Meshes/'+k+'_'+sig[:16]
            if not s.dry and wp.E.does_asset_exist(path):
                asset = u.load_asset(path)
                assert str(wp.E.get_metadata_tag(asset,'WP_Fingerprint'))==sig
                s.history[sig] = asset
            else:
                s.history[sig] = wp.make_sm(s,k,m,s.mats[finish],sig)
                built.append(k)
        s.assets[k],s.hashes[k] = s.history[sig],sig
        if k not in s.actors:
            a = A.spawn_actor_from_class(u.StaticMeshActor,pos(0,0,0),u.Rotator(),s.dry)
            assert a and a.get_world()==ED.get_editor_world()
            a.set_actor_label(k)
            a.set_editor_property('tags',[u.Name(MARK),u.Name(k)])
            if not s.dry:
                a.set_folder_path('Downtown/C2/'+m['kind'])
            s.actors[k] = a
            added.append(k)
        else:
            a = s.actors[k]
            rebound.append(k)
        c = a.static_mesh_component
        if not s.dry:
            a.modify()
            c.modify()
        c.set_static_mesh(s.assets[k])
        c.set_collision_profile_name('BlockAll' if m['collision'] else 'NoCollision')
        a.set_actor_enable_collision(m['collision'])
        c.set_visibility(m['visible'],True)
        c.set_hidden_in_game(not m['visible'],True)
        c.set_cast_shadow(m['visible'])
    if added:
        A.select_nothing()
    s.meshes,s.records,s.palette,s.ids,s.source = data.meshes,data.items,data.palette,data.ids,data.source
    s.stages.append('current')
    errors = verify(s)
    return dict(sha=data.source,changed=changed,built=built,rebound=rebound,added=added,ids=len(data.ids),
                triangles=sum(len(m['faces']) for m in s.meshes.values()),readback_cm=errors,
                elapsed_s=perf_counter()-started,working_set_mib=core.memory_mib())


def routes(s,label):
    (OUT/label).mkdir(exist_ok=True)
    live = wp.actors()
    ignore = [live['MS_Walker']]
    controls = {k:wp.floor(*wp.xy(a,b),ignore) for k,a,b in [
        ('William_Caroline',0,0),('William_PrincessAnne',100,0),('George_PrincessAnne',100,121),
        ('George_Caroline',0,121),('alley_Caroline',7,41.4),('alley_square',51,41.4),('alley_George',48.75,116.5)]}
    source = P/'geo/routes.json'
    cfg = read(source)
    alleys = {}
    for name,turns in [('Caroline',[(0,41.4),(51,41.4)]),
                       ('George',[(48.75,121),(48.75,76),(50.5,68),(52.7,61),(53.6,58.1),(53.6,41.4)])]:
        points = []
        for a,b in zip(turns,turns[1:]):
            n = math.ceil(math.dist(a,b)/.5)
            points.extend(wp.xy(*(x+(y-x)*j/n for x,y in zip(a,b))) for j in range(n))
        points.append(wp.xy(*turns[-1]))
        rows = [wp.floor(*p,ignore) for p in points]
        for p,q in zip(rows,rows[1:]):
            assert p[2]!=None and q[2]!=None and abs(p[2]-q[2])<=.15,(name,p,q)
            assert not sweep([*p[:2],p[2]+1],[*q[:2],q[2]+1],ignore),(name,p,q)
        alleys[name] = rows
    rail = [wp.floor(x,-480.5455+(x-491.848)*.49,ignore) for x in (484,490,494,496)]
    assert all(p[3]=='SM_WP_C2_rail_block' for p in rail),rail
    rail_stop = sweep([*rail[1][:2],rail[1][2]+1],[*rail[2][:2],rail[2][2]+1],ignore)
    assert rail_stop=='SM_WP_C2_barrier_block_hidden',rail_stop
    combined = dict(live,**s.actors)
    seams = {}
    bad,other,paths = [],[],{}
    for k,line in cfg.items():
        rows = [wp.floor(x,y,ignore) for x,y in line]
        paths[k] = rows
        if k.startswith('seam_'):
            a,b = next((p,q) for p,q in zip(line,line[1:]) if
                       (max(map(abs,p))-250)*(max(map(abs,q))-250)<=0)
            t = (250-max(map(abs,a)))/(max(map(abs,b))-max(map(abs,a)))
            p = [x+t*(y-x) for x,y in zip(a,b)]
            axis = 0 if abs(p[0])>abs(p[1]) else 1
            pair = []
            for d,area in [(-.01,'C1'),(.01,'C2')]:
                q = p.copy()
                q[axis] += d*(1 if p[axis]>0 else -1)
                row = wp.floor(*q,ignore)
                assert row[3]=='SM_WP_'+area+'_road_block',(k,q,row)
                other_road = combined['SM_WP_'+('C2' if area=='C1' else 'C1')+'_road_block']
                h = u.SystemLibrary.line_trace_single(ED.get_editor_world(),pos(*q,50),pos(*q,-10),
                    u.TraceTypeQuery.ECC_VISIBILITY,False,[a for a in combined.values() if a!=other_road],
                    u.DrawDebugTrace.NONE)
                assert not h,(k,q)
                pair.append(row)
            seams[k] = pair
        for i,(x,y,z,actor) in enumerate(rows):
            if actor is None:
                bad.append([k,i,'missing'])
                continue
            second = wp.floor(x,y,ignore+[combined[actor]])
            if second[2] is not None and abs(second[2]-z)<.75:
                other.append([k,i,actor,second[3],second[2]-z])
            if not i or rows[i-1][2] is None:
                continue
            a,b,c,_ = rows[i-1]
            if abs(c-z)>.15:
                bad.append([k,i,'step',c-z])
            hit = sweep([a,b,c+1],[x,y,z+1],ignore)
            if hit:
                bad.append([k,i,hit])
    center = paths['east'][-1]
    stop = sweep([*center[:2],center[2]+1],[399,190,center[2]+1],ignore)
    sides = {}
    for x in (225,260,310,355):
        a,b,c,_ = min(paths['east'],key=lambda r:abs(r[0]-x))
        sides[x] = [sweep([a,b,c+1],[a-7*t,b+14*t,c+1],ignore) for t in (-1,1)]
    result = dict(controls=controls,alleys={k:len(v) for k,v in alleys.items()},rail=rail,rail_stop=rail_stop,
                  seams=seams,bad=bad,secondary=other,stop=stop,parapets=sides,
                  perimeter=perimeter(),stations=sum(map(len,paths.values())),sha=sha(source))
    save(label+'/routes',dict(result,paths=paths,alley_paths=alleys))
    assert len(paths)==19 and not bad and all(v[2] is not None for v in controls.values()),bad[:8]
    assert stop=='SM_WP_C2_barrier_block_hidden' and all(
        h and 'barrier_block_hidden' in h for pair in sides.values() for h in pair),(stop,sides)
    return result


def restore(ctx,temporary,own_changes=False):
    assert not ED.get_game_world() and not L.is_in_play_in_editor()
    assert not IO.get_dirty_content_packages()
    assert all(p.get_path_name()==wp.package() for p in IO.get_dirty_map_packages())
    if temporary:
        assert wp.package().startswith('/Temp/Untitled')
    else:
        assert wp.package()==MAP
    assert L.load_level(ctx.origin,u.LevelEditorUnsavedChangesPolicy.DISCARD if temporary or own_changes
                        else u.LevelEditorUnsavedChangesPolicy.FAIL)
    if ctx.camera:
        ED.set_level_viewport_camera_info(*ctx.camera)
    pilot.clean()
    assert wp.package()==ctx.origin
    assert protected()==ctx.before


def trial(label,approved):
    ctx = initial()
    assert re.fullmatch('[A-Za-z0-9_]+',label) and re.fullmatch('[0-9a-f]{64}',approved)
    (OUT/label).mkdir(exist_ok=True)
    root = P/'blender/checks'/label
    report = read(root/'report.json')
    assert report['base_sha256']==approved and report['pilot_transfer']==C1['source']
    data = transfer(root/'publish',approved)
    edit = transfer(root/'edit_publish',report['edit_sha256'])
    src = wp.P/'blender/publish/current.json'
    assert sha(src)==C1['source']
    inner, = [m for m in read(src)['meshes'] if m['kind']=='road']
    assert all(max(abs(x),abs(y))<=250 for x,y,z in inner['vertices'])
    assert not ctx.disk and not wp.E.does_asset_exist(MAP)
    pilot.clean()
    assert IO.new_map_from_template(TEMPLATE,False)
    try:
        original = retained()
        s = state(True)
        perimeter(True)
        first = apply(s,data,[])
        original_assets = s.assets.copy()
        save(label+'/base',first)
        checks = routes(s,label)
        repeat = apply(s,data,[])
        assert not repeat['built'] and not repeat['rebound']
        key = report['changed_id']
        delta = apply(s,edit,[key])
        undo = apply(s,data,[key])
        assert len(delta['built'])==1 and not undo['built'] and s.assets==original_assets
        assert len(delta['rebound'])==len(undo['rebound'])==1
        actor = s.actors[delta['rebound'][0]].static_mesh_component
        actor.set_visibility(False,True)
        try:
            wp.verify(s,False)
        except AssertionError:
            actor.set_visibility(True,True)
        else:
            raise RuntimeError('Manual visibility conflict undetected')
        wp.verify(s,False)
        assert retained()==original
    finally:
        restore(ctx,True)
        assert wp.contents()==ctx.disk
    save(label+'/trial',dict(base=first,repeat=repeat,edit=delta,undo=undo,conflict_rejected=True,
        checks=checks,retained=len(original),restored=ctx.origin,protected=len(ctx.before),
        engine=u.SystemLibrary.get_engine_version(),script=sha(Path(__file__))))
    print('C2 trial',first['ids'],checks['stations'],len(checks['secondary']),delta['rebound'],ctx.origin)


def bindings():
    """Give the new map its own two sequences. Reuse lights and static sky resources."""
    assert wp.package()==MAP
    live = wp.actors()
    sky = runpy.run_path(str(ROOT/'tools/unreal/import_sky.py'))
    mpc = u.load_asset(sky['BASE']+'/MPC_MS_Sky')
    for key in ('Day','Weather'):
        assert not wp.E.does_asset_exist(BASE+'/Sky/LS_MS_WP'+key)
        assert A.destroy_actor(live['MS_'+key])
    sky['cycle'](mpc,live['MS_Sun'],live['MS_Sky'],BASE+'/Sky','WP')
    sky['weather'](mpc,live['MS_Sun'],BASE+'/Sky','WP')
    A.select_nothing()
    return wp.sequences()


def snapshot(s,data):
    result = pilot.record(s)
    result['children'] = data.parts
    result['template_registry_sha256'] = sha(pilot.REG)
    result['items'] = data.items
    result['policies'] = {k:dict(materials=m['materials'],kind=m['kind'],collision=m['collision'],
                                 visible=m['visible']) for k,m in data.meshes.items()}
    return result


def persist(ctx,s,data,prior):
    assert wp.package()==MAP and not s.dry and not IO.get_dirty_content_packages()
    assert sha(PUBLISH/'current.json')==data.source
    assert protected()==ctx.before
    assert all(p.get_path_name()==MAP for p in IO.get_dirty_map_packages())
    if prior:
        assert read(REG)==prior and prior['packages']==ctx.disk
    else:
        assert not REG.exists()
    pending = REG.with_suffix('.pending')
    assert not pending.exists()
    A.select_nothing()
    assert L.save_current_level()
    record = snapshot(s,data)
    with pending.open('x',encoding='utf8') as f:
        f.write(json.dumps(record,sort_keys=True,separators=(',',':'))+'\n')
    assert record['packages']==wp.contents()
    if prior:
        assert read(REG)==prior
        pending.replace(REG)
    else:
        pending.rename(REG)


def publish_initial(label,approved):
    """Bootstrap only, after an approved, successful trial of this exact transfer."""
    ctx = initial()
    assert not ctx.disk and not wp.E.does_asset_exist(MAP) and not REG.exists()
    assert re.fullmatch('[A-Za-z0-9_]+',label) and re.fullmatch('[0-9a-f]{64}',approved)
    root = P/'blender/checks'/label
    trial_result = read(OUT/label/'trial.json')
    assert trial_result['base']['sha']==approved and trial_result['script']==sha(Path(__file__))
    assert trial_result['checks']['sha']==sha(P/'geo/routes.json')
    receipt = read(root/'installed.json')
    assert receipt['review']==sha(root/'checked.json') and receipt['transfer']==approved
    assert read(root/'checked.json')['report']==sha(root/'report.json')
    source = read(root/'report.json')
    assert source['phase']=='final' and source['pilot_transfer']==C1['source']
    assert receipt['files']==source['files'] and all(sha(ART/k)==v for k,v in receipt['files'].items())
    data = transfer(PUBLISH,approved)
    pilot.clean()
    assert protected()==ctx.before and not wp.contents()
    try:
        assert L.new_level_from_template(MAP,TEMPLATE)
        original = retained()
        sky = bindings()
        perimeter(True)
        s = state(False)
        result = apply(s,data,[])
        checks = routes(s,label)
        assert retained()==original and wp.sequences()==sky
        persist(ctx,s,data,None)
    finally:
        if wp.package()==MAP:
            restore(ctx,False,own_changes=True)
    assert read(REG)['packages']==wp.contents()
    save(label+'/installed',dict(build=result,checks=checks,bindings=sky,restored=ctx.origin,
                                 protected=len(ctx.before),packages=wp.contents()))
    print('C2 saved',MAP,len(wp.contents()),ctx.origin)


def backup(prior):
    path = OUT/'recovery'/uuid.uuid4().hex
    assert path.resolve()==path and not path.exists()
    path.mkdir(parents=True)
    shutil.copytree(DISK,path/'C2')
    shutil.copyfile(REG,path/REG.name)
    assert files(path/'C2')==prior['packages']==wp.contents()
    assert read(path/REG.name)==prior and sha(path/REG.name)==sha(REG)
    (path/'verified.json').write_text(json.dumps(dict(registry_sha256=sha(REG),
        packages=len(prior['packages']),level=MAP),indent=2))
    return str(path.relative_to(ROOT))


def locate(project_id,select=False):
    """Resolve an original C1 or extension object to its actor and editable triangle range."""
    assert wp.package()==MAP
    reg = read(REG)
    assert reg['template_registry_sha256']==sha(pilot.REG)
    source = C1 if any(project_id in C1[k] for k in ('entries','children','retired')) else reg
    replacement = source['retired'].get(project_id)
    if replacement:
        row = dict(source['entries'][replacement],retired_id=project_id,replaced_by=replacement)
    else:
        row = source['children'].get(project_id) or source['entries'][project_id]
    key = row['actor']
    actor = wp.actors()[key]
    assert actor.actor_has_tag(MARK if source is reg else 'WP_C1')
    assert actor.static_mesh_component.static_mesh.get_path_name()==source['meshes'][key]
    if select:
        A.set_selected_level_actors([actor])
    return actor,row


def run(commit_sha=None,accept_ids=(),accept_finishes=(),*,check_routes=False):
    """Preview a fresh export. Commit only reviewed changes with the same owners and policies.
    Geometry-only reimport needs the portable registries and Blender export, no old Saved logs.
    """
    ctx = initial()
    prior = read(REG)
    assert ctx.disk==prior['packages'] and prior['template_registry_sha256']==sha(pilot.REG)
    data = transfer(PUBLISH)
    assert set(data.ids)==set(prior['entries']) and data.items==prior['items']
    assert set(data.palette)==set(prior['palette']) and data.parts.keys()==prior['children'].keys()
    for key,m in data.meshes.items():
        assert all(m[k]==v for k,v in prior['policies'][key].items())
        assert all(prior['entries'][o['id']]['actor']==key for o in m['objects'])
    changed = sorted(k for k,v in data.ids.items() if list(v)!=prior['entries'][k]['signature'])
    finishes = sorted(k for k,v in data.palette.items() if prior['palette'][k]!=v)
    batches = sorted(k for k,m in data.meshes.items()
                     if core.digest([wp.BUILDER,m,data.palette[m['materials'][0]]])!=prior['mesh_hashes'][k])
    children = sorted(k for k,v in data.parts.items()
                      if prior['children'][k]['geometry_sha256']!=v['geometry_sha256'])
    report = dict(source=data.source,changed=changed,finishes=finishes,children=children,batches=batches,applied=False)
    if not batches:
        assert data.source==prior['source'] and not changed and not finishes
    if batches and commit_sha is None:
        print('C2 preview',report)
        return report
    if commit_sha is not None:
        assert commit_sha==data.source and changed==sorted(accept_ids) and finishes==sorted(accept_finishes)
        assert changed or finishes or not batches
    pilot.clean()
    assert protected()==ctx.before and wp.contents()==ctx.disk and read(REG)==prior
    assert L.load_level(MAP,u.LevelEditorUnsavedChangesPolicy.FAIL)
    try:
        pilot.clean()
        live = wp.actors()
        retained()
        assert wp.sequences()==prior['bindings']
        s = state(False)
        for k,path in prior['actors'].items():
            actor = live[k]
            asset = actor.static_mesh_component.static_mesh
            assert actor.get_path_name()==path and asset.get_path_name()==prior['meshes'][k]
            sig = prior['mesh_hashes'][k]
            assert str(wp.E.get_metadata_tag(asset,'WP_Fingerprint'))==sig
            s.actors[k],s.assets[k],s.hashes[k] = actor,asset,sig
        s.palette = prior['palette']
        s.mats = {k:u.load_asset(v) for k,v in prior['materials'].items()}
        s.records = prior['items']
        s.ids = {k:tuple(row['signature']) for k,row in prior['entries'].items()}
        s.meshes = {k:dict(m,faces=range(s.assets[k].get_num_triangles(0))) for k,m in data.meshes.items()}
        s.stages.append('current')
        verify(s,False)
        if batches:
            report['backup'] = backup(prior)
        report['update'] = apply(s,data,changed)
        if check_routes:
            report['checks'] = routes(s,'reopen')
        if batches:
            persist(ctx,s,data,prior)
            report['applied'] = True
        else:
            for group in (C1,prior):
                for oid,replacement in group['retired'].items():
                    actor,entry = locate(oid)
                    assert entry['replaced_by']==replacement and actor.get_actor_label()==group['entries'][replacement]['actor']
                for key in ('entries','children'):
                    if group[key]:
                        oid = next(iter(group[key]))
                        assert locate(oid)[1]==group[key][oid]
            pilot.clean()
    finally:
        restore(ctx,False,own_changes=bool(batches))
    assert wp.contents()==read(REG)['packages']
    report.update(restored=ctx.origin,protected=len(ctx.before))
    save('last_update',report)
    print('C2 verified',len(data.ids),changed,report['applied'],ctx.origin)
    return report
