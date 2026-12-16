"""Review a saved WilliamPilot export on a copy of the approved Crown map."""
from pathlib import Path
from types import SimpleNamespace as NS
import json
import re
import runpy
import shutil
import uuid
import unreal as u

HERE = Path(__file__).resolve().parent
views = runpy.run_path(str(HERE/'ue_views.py'))
env, wp, OUT, TARGET = [views[k] for k in ('env','wp','OUT','TARGET')]
ROOT, SOURCE = env['ROOT'], env['MAP']
BASE = TARGET.rsplit('/',1)[0]
DISK = ROOT/'Content'/BASE[6:]
INDEX = HERE/'ue_registry.json'
BLOCK = 'SM_WP_C1_building_block'
PROVISIONAL = 'SM_WP_C1_building_provisional_block'
BUILDINGS = (BLOCK, PROVISIONAL)
# Provenance of interpreted edits. No change to the original VGIN source fields.
NOTES = {
    'VGIN:2317388': ['EstimatedEducationWing', 'SanctuaryWallRefit203cm'],
    'VGIN:2317402': ['ApothecaryRefit115cm'],
    'VGIN:2317368': ['EstimatedShopDoors'],
}
C1 = wp.read(HERE.parent/'phase4handoff/ue_pilot_registry.json')
core, A, L = wp.core, wp.A, wp.L


def plan(path):
    stamp = wp.sha(path)
    doc = wp.read(path)
    assert stamp==wp.sha(path), 'Transfer changed during read'
    batches, items = core.validate(doc)
    assert not doc['missing'] and batches.keys()==items.keys()
    assert all(k==r['mesh'] and r['position']==[0,0,0] and r['yaw']==0 for k,r in items.items())
    original = C1['entries']
    ids = core.signatures(doc)
    assert ids.keys()==original.keys()
    assert all(sig[0]==original[k]['signature'][0] for k,sig in ids.items())
    changed = sorted(k for k,sig in ids.items() if sig[1]!=original[k]['signature'][1])
    assert changed and all(original[k]['actor'] in BUILDINGS for k in changed), changed
    assert all(original[o['id']]['actor']==k for k,m in batches.items() for o in m['objects'])
    assert all(re.fullmatch(r'M_WP_[a-zA-Z0-9_]+',k) and C1['palette'].get(k,v)==v
               for k,v in doc['materials'].items())
    # Expand only the building batch. Cut on parent boundaries, never between shared roof pieces.
    meshes, parts, owners, tags = {}, {}, {}, {}
    for batch in BUILDINGS:
        if not any(original[k]['actor']==batch for k in changed):
            continue
        src = batches[batch]
        assert src['visible'] and src['collision']
        for obj in src['objects']:
            oid = obj['id']
            key = 'SM_Context_'+oid.split(':')[1] if oid in changed else batch
            assert owners.setdefault(key,batch)==batch
            if key!=batch:
                tags[key] = ['MarketContext',key,oid,*NOTES.get(oid,[])]
                if batch==PROVISIONAL:
                    tags[key].append('Provisional')
            m = meshes.setdefault(key, dict(name=key,kind=src['kind'],collision=True,vertices=[],
                                             faces=[],materials=[],slots=[]))
            cursor = obj['start']
            for part in obj['parts']:
                assert cursor==part['start'] and part['count']>0 and part['id'] not in parts
                if key!=batch:
                    parts[part['id']] = [key,len(m['faces'])+cursor-obj['start'],part['count']]
                cursor += part['count']
            assert cursor==obj['start']+obj['count']
            for i in range(obj['start'],cursor):
                mat = src['materials'][src['slots'][i]]
                if mat not in m['materials']:
                    m['materials'].append(mat)
                m['slots'].append(m['materials'].index(mat))
                start = len(m['vertices'])
                m['vertices'].extend(src['vertices'][v] for v in src['faces'][i])
                m['faces'].append([start,start+1,start+2])
        assert batch in meshes, 'Retiring an entire batch requires an explicit migration'
        assert sum(len(m['faces']) for key,m in meshes.items() if owners[key]==batch)==len(src['faces'])
    assert len(tags)==len(changed)
    colors = {k:doc['materials'][k] for m in meshes.values() for k in m['materials']}
    return NS(source=stamp,changed=changed,meshes=meshes,colors=colors,parts=parts,owners=owners,tags=tags)


def verify(s):
    live = wp.actors()
    proof = {}
    for key,m in s.meshes.items():
        actor = live[key]
        if key in s.tags:
            assert list(map(str,actor.tags))==s.tags[key]
        c = actor.static_mesh_component
        sm = c.static_mesh
        assert actor.get_actor_location()==wp.pos(0,0,0) and actor.get_actor_rotation()==u.Rotator()
        assert actor.get_actor_scale3d()==wp.V(1,1,1) and sm==s.assets[key]
        assert c.is_visible() and not c.get_editor_property('hidden_in_game')
        assert actor.get_actor_enable_collision() and str(c.get_collision_profile_name())=='BlockAll'
        assert c.get_collision_enabled()!=u.CollisionEnabled.NO_COLLISION
        body = sm.get_editor_property('body_setup')
        assert body.get_editor_property('collision_trace_flag')==core.COMPLEX
        assert body.get_editor_property('double_sided_geometry')
        assert sm.get_num_triangles(0)==len(m['faces']) and sm.get_num_sections(0)==len(m['materials'])
        assert list(c.get_materials())==[s.mats[k] for k in m['materials']]
        proof[key] = dict(triangles=len(m['faces']),slots=m['materials'],error_cm=core.readback(s,key))
    return proof


def bind(s):
    live = wp.actors()
    for key,sm in s.assets.items():
        actor = live.get(key)
        if not actor:
            actor = A.spawn_actor_from_class(u.StaticMeshActor,wp.pos(0,0,0),u.Rotator())
            actor.set_actor_label(key)
            actor.set_editor_property('tags',[u.Name(tag) for tag in s.tags[key]])
            actor.set_folder_path('Market Context')
        c = actor.static_mesh_component
        if c.static_mesh!=sm:
            assert c.set_static_mesh(sm)
            c.set_collision_profile_name('BlockAll')
    A.select_nothing()


def trial(s):
    assert wp.package().startswith('/Temp/Untitled')
    retained_before = retained()
    before = env['original']()
    assert len(before)==408 and all(before[k]['mesh']==C1['meshes'][k] for k in BUILDINGS)
    s.owner = u.DynamicMesh(name='C0Trial_'+uuid.uuid4().hex)
    s.mats = {k:u.load_asset(C1['materials'][k]) if k in C1['materials'] else core.material(s,k,v)
              for k,v in s.colors.items()}
    s.assets = {}
    for key,m in s.meshes.items():
        sm,_ = core.mesh(s,m,[s.mats[k] for k in m['materials']])
        sm.get_editor_property('body_setup').set_editor_property('double_sided_geometry',True)
        s.assets[key] = sm
    bind(s)
    now = env['original']()
    assert all(now[k]==v for k,v in before.items() if k not in BUILDINGS)
    assert retained()==retained_before
    return dict(source=s.source,changed=s.changed,owners=s.owners,tags=s.tags,meshes=verify(s),retained=retained_before)


async def preview(path,label,only=None,detail=False):
    env['clean']()
    protected = guard()
    s = plan(path)
    count = await views['capture'](label,lambda:trial(s),only,detail)
    assert guard()==protected and wp.sha(path)==s.source
    return count


def guard():
    files = [p for top in ('Content','Config','Art/World') for p in (ROOT/top).rglob('*')
             if p.is_file() and not p.is_relative_to(DISK)]
    files.extend((HERE.parent/'phase4handoff').glob('*registry.json'))
    files.extend((HERE.parent/'phase4a').glob('*.json'))
    compact = {p.relative_to(ROOT).as_posix():wp.sha(p) for p in files}
    assert compact['Content/'+SOURCE[6:]+'.umap']==views['BASELINE']
    return compact


def retained():
    # The inherited C1 batch keeps its label, tags, placement, visibility and collision.
    # Its mesh and the two sequence bindings are verified separately.
    records = env['original']()
    for batch in BUILDINGS:
        records[batch].pop('mesh')
    for label,a in wp.actors().items():
        if a.actor_has_tag('MarketContext'):
            assert label.startswith('SM_Context_')
            records.pop(label)
        elif a.actor_has_tag(env['MARK']):
            c = a.static_mesh_component
            records[label] = dict(wp.component(a),mesh=c.static_mesh.get_path_name(),
                tags=list(map(str,a.tags)),folder=str(a.get_folder_path()),shadow=c.get_editor_property('cast_shadow'),
                transform=[v.to_tuple() for v in (a.get_actor_location(),a.get_actor_rotation(),a.get_actor_scale3d())])
    assert len(records)==699
    return core.digest(records)


def publish(s,repeat):
    assert wp.package()==TARGET
    wp.BASE, wp.MAP, wp.DISK, wp.BUILDER = BASE,TARGET,DISK,'Context1'
    model,writer,_ = runpy.run_path(str(HERE.parent/'unreal/import_3i.py'))['helpers']()
    model.BASE = writer.BASE = BASE+'/Meshes'
    model.TAG = 'MarketContextSource'
    s.master = u.load_asset(C1['master'])
    s.assets,s.mats = {},{}
    for name,color in s.colors.items():
        if name in C1['materials']:
            mat = u.load_asset(C1['materials'][name])
        else:
            sig = core.digest([wp.BUILDER,name,color])
            path = BASE+'/Materials/MI_'+name[2:]+'_'+sig[:16]
            assert not repeat or wp.E.does_asset_exist(path)
            mat = u.load_asset(path) if wp.E.does_asset_exist(path) else wp.make_mat(s,name,color)
            assert wp.E.get_metadata_tag(mat,'WP_Fingerprint')==sig
        assert mat and mat.get_editor_property('parent')==s.master
        s.mats[name] = mat
    for key,m in s.meshes.items():
        resolved = [s.mats[k].get_path_name() for k in m['materials']]
        name = key+'_'+core.digest([wp.BUILDER,m,resolved])[:16]
        record = dict(m,name=name,resolved=resolved,uv0=[[0,0],[1,0],[0,1]]*len(m['faces']))
        writer.WALLS = {name}
        asset = model.load(name)
        if asset:
            assert wp.E.get_metadata_tag(asset,model.TAG)==model.digest(record)
        else:
            assert not repeat
            asset,created = writer.wall(model,record,s.mats)
            assert created
            asset.get_editor_property('body_setup').set_editor_property('double_sided_geometry',True)
            model.save(asset,model.digest(record))
        s.assets[key] = asset


def install(path,approved_sha,approved_ids):
    """Run with clean MarketStreets open. Require exact inputs and the reviewed set of parents."""
    env['clean']()
    assert wp.package()==SOURCE and DISK.resolve()==DISK
    assert not INDEX.with_suffix('.pending').exists(), 'Interrupted publication, recover first'
    protected = guard()
    s = plan(path)
    assert approved_sha==s.source and sorted(approved_ids)==s.changed
    for batch in BUILDINGS:
        assert wp.actors()[batch].static_mesh_component.static_mesh.get_path_name()==C1['meshes'][batch]
    actors = retained()
    wp.DISK = DISK
    prior = wp.read(INDEX) if INDEX.exists() else dict(packages={},changed=[])
    assert wp.contents()==prior['packages'], 'Unexpected manual or interrupted writes'
    assert set(prior['changed'])<=set(s.changed), 'Retiring a parent requires an explicit migration'
    repeat = prior.get('source')==s.source
    OUT.mkdir(parents=True,exist_ok=True)
    if prior['packages']:
        assert prior['retained']==actors
        if not repeat:
            backup = OUT/'backups'/uuid.uuid4().hex
            shutil.copytree(DISK,backup/'Context')
            shutil.copyfile(INDEX,backup/INDEX.name)
            assert all(wp.sha(backup/'Context'/k)==v for k,v in prior['packages'].items())
            assert wp.sha(backup/INDEX.name)==wp.sha(INDEX)
        assert L.load_level(TARGET)
    else:
        assert not DISK.exists() and not wp.E.does_asset_exist(TARGET)
        assert L.new_level_from_template(TARGET,SOURCE)
        live = wp.actors()
        for key in ('MS_Day','MS_Weather'):
            assert A.destroy_actor(live[key])
        sky = runpy.run_path(str(HERE.parent/'unreal/import_sky.py'))
        mpc = u.load_asset(sky['BASE']+'/MPC_MS_Sky')
        sky['cycle'](mpc,live['MS_Sun'],live['MS_Sky'],BASE+'/Sky','WP')
        sky['weather'](mpc,live['MS_Sun'],BASE+'/Sky','WP')
    assert retained()==actors
    publish(s,repeat)
    if not repeat:
        bind(s)
        verify(s)
        assert retained()==actors and wp.sequences() and guard()==protected and wp.sha(path)==s.source
        assert L.save_current_level()
        env['clean']()
        assert L.load_level(SOURCE) and L.load_level(TARGET)
    env['clean']()
    assert retained()==actors and len(wp.actors())==699+len(s.changed)
    proof = verify(s)
    crown = runpy.run_path(str(HERE.parent/'phase4a/crown.py'))
    rows = crown['turn'](wp.read(HERE.parent/'phase4a/character.json')['placements'])
    radii = crown['place']['collision'](rows)
    assert len(radii)==71 and wp.sha(path)==s.source and guard()==protected
    data = dict(source=s.source,changed=s.changed,parts=s.parts,owners=s.owners,tags=s.tags,packages=wp.contents(),retained=actors,
                meshes={k:v.get_path_name() for k,v in s.assets.items()},bindings=wp.sequences())
    assert all(data['packages'][k]==v for k,v in prior['packages'].items() if not k.endswith('.umap'))
    if repeat:
        assert data==prior
    else:
        tmp = INDEX.with_suffix('.pending')
        with tmp.open('x') as f:
            json.dump(data,f,sort_keys=True,indent=2)
            f.write('\n')
        tmp.replace(INDEX)
    report = dict(data,geometry=proof,radii=radii,protected=core.digest(protected))
    (OUT/(('repeat_' if repeat else 'install_')+s.source[:12]+'.json')).write_text(json.dumps(report,indent=2))
    return dict(repeat=repeat,parents=len(s.changed),actors=len(wp.actors()),protected=len(protected))
