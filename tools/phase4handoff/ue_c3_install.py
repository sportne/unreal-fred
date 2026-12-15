"""Persistent regional bootstrap and reimport. Use only in a clean, exclusive 5.9 editor.
publish_initial requires the approved staged manifest, its trial and an installed Blender receipt.
The compact registry indexes object digests by sorted ID in each immutable Art registry.
"""
from pathlib import Path
import base64
import hashlib
import json
import runpy
import shutil
import uuid
import re
import unreal as u

env = runpy.run_path(str(Path(__file__).with_name('ue_c3.py')))
reader,wp,city,core = [env[k] for k in ('reader','wp','city','core')]
MAP,BASE,REG,DISK = reader.MAP,reader.BASE,reader.REG,reader.DISK
ROOT,P,OUT,sha,read = reader.ROOT,reader.P,reader.OUT,reader.sha,reader.read
LIVE = P/'blender/publish'
PENDING = REG.with_suffix('.pending')
shade = env['load_module']('ue_c3_shade')


def manifest(approved=None):
    assert not (LIVE.parent/'export-pending.json').exists()
    assert not (P/'blender/install-pending.json').exists()
    path = LIVE/'manifest.json'
    sig = sha(path)
    assert not approved or approved==sig
    doc = read(path)
    assert doc['phase']=='final' and not doc['sample']
    assert set(doc['groups'])=={f'C3{i:02d}' for i in range(36)}|{'C399'}
    return sig,doc


def source(tag,g):
    assert g['tile']==tag and g['pivot']==reader.group_pivot(tag)
    assert re.fullmatch(tag+'_[a-zA-Z0-9_]+[.]blend',g['scene'])
    art = ART/Path(g['scene']).stem
    folder = LIVE/tag
    assert art.resolve()==art and folder.resolve()==folder
    assert not (folder/'index/pending.json').exists()
    assert {g['scene'],'source.json','registry/placements.json','registry/'+tag+'.json'}<=g['files'].keys()
    for rel,h in g['files'].items():
        path=art/rel
        assert path.resolve()==path and path.is_relative_to(art) and sha(path)==h,path
    assert sha(folder/'current.json')==g['transfer_sha256']
    return art


def sky():
    assert wp.package()==MAP==wp.MAP and wp.BASE==BASE==city.BASE
    live=wp.actors()
    script=runpy.run_path(str(ROOT/'tools/unreal/import_sky.py'))
    mpc=u.load_asset(script['BASE']+'/MPC_MS_Sky')
    for key in ('Day','Weather'):
        assert not wp.E.does_asset_exist(BASE+'/Sky/LS_MS_WP'+key)
        assert wp.A.destroy_actor(live['MS_'+key])
    script['cycle'](mpc,live['MS_Sun'],live['MS_Sky'],BASE+'/Sky','WP')
    script['weather'](mpc,live['MS_Sun'],BASE+'/Sky','WP')
    wp.A.select_nothing()
    return wp.sequences()


def digests(ids):
    return b''.join(hashlib.sha256(bytes.fromhex(a+b)).digest()[:16] for _,(a,b) in sorted(ids.items()))


def policy_digest(doc):
    return core.digest(sorted((o['id'],m['name'],m['kind'],m['collision'],m['visible'])
               for m in doc['meshes'] for o in m['objects']))


def owner(tag,entry,ids):
    art=source(tag,entry)
    identity=art/'registry'/(tag+'.json')
    index=read(identity)
    assert index['tile']==tag and set(ids)==index['ids'].keys()
    return dict(policy=policy_digest(read(LIVE/tag/'current.json')),source=entry['transfer_sha256'],identity=sha(identity),scene=entry['scene'],
                fingerprints=base64.b64encode(digests(ids)).decode('ascii'))


def ready(ctx,sig):
    assert wp.package()==MAP and not wp.IO.get_dirty_content_packages()
    assert all(p.get_path_name()==MAP for p in wp.IO.get_dirty_map_packages())
    assert not PENDING.exists() and sha(LIVE/'manifest.json')==sig
    assert env['protected']()==ctx.before
    wp.A.select_nothing()


def write_registry(s,sig,groups,previous=None):
    ready(s,sig)
    for k in s.actors:
        env['actor_check'](s,k)
    assert env['retained'](s)==s.base
    if previous:
        shade.verify(env,s)
    assert (read(REG)==previous if previous else not REG.exists())
    assert wp.L.save_current_level()
    result=dict(level=MAP,manifest=sig,bindings=wp.sequences(),packages=wp.contents(),
                template=sha(reader.C2),materials={k:v.get_path_name() for k,v in s.mats.items()},
                palette=s.palette,actors={k:v.get_path_name() for k,v in s.actors.items()},
                meshes=s.rows,groups=groups)
    if getattr(s,'daylight',None):
        result['daylight']=s.daylight
    with PENDING.open('x',encoding='utf8') as f:
        f.write(json.dumps(result,sort_keys=True,separators=(',',':'))+'\n')
    assert read(PENDING)==result and wp.contents()==result['packages']
    if previous:
        assert read(REG)==previous
        PENDING.replace(REG)
    else:
        PENDING.rename(REG)
    return result


def publish_initial(label,approved):
    s=env['initial']()
    assert not REG.exists() and not s.disk and not wp.E.does_asset_exist(MAP)
    sig,live=manifest(approved)
    verify_pins(live,sig)
    root,record,owners=reader.staged(label,approved)
    assert live==record and read(root/'installed.json')['review']==approved
    trial=read(OUT/label/'trial.json')
    assert trial['manifest']==sig and len(trial['groups'])==37
    assert trial['triangles']==2506714 and len(trial['surfaces'])==174
    assert all(not p['bad'] and not p['steps'] for p in trial['routes'].values())
    assert {g[0] for g in trial['exits']['bad']}<={'X-RAMP-VGIN-737154/2/2'}
    assert {g[0] for g in read(OUT/label/'targets.json')['missed']}<={'X-ROAD-VGIN-353848/1/2'}
    proof=read(OUT/label/'artist_rehearsal.json')
    assert proof['stage']==approved and len(proof['edit']['swapped'])==1
    assert not proof['repeat']['swapped'] and not proof['undo']['built']
    checks=read(OUT/label/'capsules.json')
    assert sum(r['tests'] for r in checks.values())==176 and not any(r['missed'] for r in checks.values())
    assert trial['reader']==sha(Path(reader.__file__)) and trial['script']==sha(Path(env['__file__']))
    for tag,g in record['groups'].items():
        source(tag,g)
    dest=OUT/label/'saved'
    dest.mkdir(exist_ok=True)
    wp.save(label+'/bootstrap',dict(approved=approved,manifest=sig,origin=s.origin,
            protected=s.before,initial_packages=s.disk,registry=str(REG),destination=str(DISK)))
    assert city.BASE==wp.BASE==BASE and wp.MAP==MAP and wp.DISK==DISK
    assert all(not wp.E.does_asset_exist(BASE+'/Sky/LS_MS_WP'+name) for name in ('Day','Weather'))
    city.pilot.clean()
    assert not wp.contents() and env['protected']()==s.before
    try:
        assert wp.L.new_level_from_template(MAP,reader.TEMPLATE)
        s.dry,s.world=False,MAP
        sky()
        env['setup'](s,False)
        groups={}
        for tag,entry in record['groups'].items():
            row=env['apply_group'](s,LIVE/tag,entry,owners[tag])
            groups[tag]=owner(tag,entry,s.groups[tag]['ids'])
            assert len(row['built'])==entry['batches']
            assert len(s.actors)==len(s.rows)
            wp.save(label+'/saved/'+tag,row)
        assert s.rows.keys()==trial['meshes'].keys() and all(s.rows[k]['hash']==trial['meshes'][k]['hash'] for k in s.rows)
        stored=write_registry(s,sig,groups)
    finally:
        if wp.package()==MAP:
            env['restore'](s)
    assert wp.contents()==read(REG)['packages']
    print('C3 saved',len(stored['packages']),len(stored['meshes']),s.origin)


ART = ROOT/'Art/World'

def rehearse(sandbox,approved):
    """Exercise only the manifest and changed scene from an isolated Blender rehearsal."""
    global LIVE,ART
    assert re.fullmatch('Final2_[0-9a-f]{8}',sandbox)
    base=P/'blender/guards'/sandbox
    assert base.resolve()==base
    tests=read(base/'tests.json')
    assert tests['refused_nonblocking_barrier'] and tests['resumed_export'] and tests['repeat']
    old_live,old_art=LIVE,ART
    s=env['initial']()
    try:
        LIVE,ART=base/'publish',base/'World'
        sig,doc=manifest(tests['manifest_sha256'])
        verify_pins(doc,sig)
        stage,original,owners=reader.staged('Final2',approved)
        changed=[tag for tag,g in doc['groups'].items() if g['transfer_sha256']!=original['groups'][tag]['transfer_sha256']]
        assert changed==['C314']
        tag,=changed
        folder=stage/tag/'publish'
        g=original['groups'][tag]
        new=doc['groups'][tag]
        assert new['transfer_sha256']==tests['changed_sha256'] and new['seed_transfer_sha256']==g['transfer_sha256']
        odata,_=reader.group(folder,g,owners[tag])
        ndata,_=reader.group(LIVE/tag,new,owners[tag])
        assert policy_digest(odata)==policy_digest(ndata)
        roster=source(tag,new)/'registry/divisions.json'
        def children(d):
            return city.pilot.children({m['name']:m for m in d['meshes']},roster)
        a,b=children(odata),children(ndata)
        delta=[k for k in a if a[k]['geometry_sha256']!=b[k]['geometry_sha256']]
        assert delta==[tests['changed_child']]
        child,=delta
        assert abs(b[child]['bounds_m'][1][2]-a[child]['bounds_m'][1][2]-.25)<.0001
        assert wp.IO.new_map_from_template(reader.TEMPLATE,False)
        try:
            env['setup'](s,True)
            env['apply_group'](s,folder,g,owners[tag])
            before=s.rows.copy()
            ids=tests['delta']['objects']
            edit=env['apply_group'](s,LIVE/tag,new,owners[tag],ids)
            assert len(edit['built'])==1 and edit['swapped']==edit['built']
            repeat=env['apply_group'](s,LIVE/tag,new,owners[tag])
            undo=env['apply_group'](s,folder,g,owners[tag],ids)
            assert repeat['built']==repeat['swapped']==undo['built']==[] and before==s.rows
            report=dict(stage=approved,sandbox=sandbox,edited=sig,child=child,edit=edit,repeat=repeat,undo=undo)
        finally:
            env['restore'](s)
    finally:
        LIVE,ART=old_live,old_art
    wp.save('Final2/artist_rehearsal',report)
    print('C3 isolated rehearsal',child,edit['built'],s.origin)


def verify_pins(doc,sig):
    pins=read(Path(__file__).with_name('c3_registry.json'))
    assert sig==pins['seed_manifest_sha256'] or doc.get('seed_manifest_sha256')==pins['seed_manifest_sha256']
    assert all(doc[k]==pins[k] for k in ('phase','source_sha256','checker_sha256','handoff_sha256','shared_sha256'))
    for tag,g in doc['groups'].items():
        ref=pins['groups'][tag]
        assert all(ref[k]==g[k] for k in ('source_sha256','report_sha256','decisions'))
        assert all(g['files'][k]==v for k,v in ref['files'].items() if k not in (g['scene'],'registry/placements.json'))
        assert g.get('seed_transfer_sha256',g['transfer_sha256'])==ref['transfer_sha256']
        assert sha(LIVE/tag/'index/dependencies.json')==g.get('index_sha256',ref['index_sha256'])
        source(tag,g)
    return pins


def bind_existing(s,reg):
    assert wp.package()==MAP and reg['bindings']==wp.sequences()
    live=wp.actors()
    s.world,s.dry=MAP,False
    s.base=env['retained'](s)
    s.palette,s.mats,s.colors,s.history={},{},{},{}
    s.master=u.load_asset(s.pilot['master'])
    for name,path in reg['materials'].items():
        mat=u.load_asset(path)
        assert mat and mat.get_editor_property('parent')==s.master
        s.mats[name]=mat
        s.palette[name]=reg['palette'][name]
    s.actors,s.rows,s.groups={},reg['meshes'].copy(),{}
    shade.bind(env,s,reg)
    for key,path in reg['actors'].items():
        a=live[key]
        assert a.get_path_name()==path
        s.actors[key]=a
        env['actor_check'](s,key)
    assert set(s.actors)=={k for k,a in live.items() if a.actor_has_tag(env['MARK'])}


def backup(reg):
    dest=OUT/'recovery'/uuid.uuid4().hex
    assert not dest.exists() and dest.resolve()==dest
    dest.mkdir(parents=True)
    shutil.copytree(DISK,dest/'C3')
    shutil.copyfile(REG,dest/REG.name)
    assert reader.files(dest/'C3')==reg['packages']==wp.contents()
    assert read(REG)==reg and sha(REG)==sha(dest/REG.name)
    (dest/'verified.json').write_text(json.dumps(dict(level=MAP,registry=sha(REG),packages=len(reg['packages']))))
    print('C3 verified backup',dest.name,flush=True)
    return str(dest.relative_to(ROOT))


def edit_data(tag,entry,group,prior):
    """Authenticate the live export, retaining the original actor, ownership and role policy."""
    art=source(tag,entry)
    src=art/'registry'/(tag+'.json')
    assert sha(src)==group['identity'] and entry['scene']==group['scene']
    index=read(src)['ids']
    roles={}
    for k,m in prior['meshes'].items():
        if m['tag']==tag:
            roles[k]=(m['kind'],m['collision'])
    folder=LIVE/tag
    dependencies=read(folder/'index/dependencies.json')
    assert dependencies['objects'].keys()==index.keys()
    rules={oid:roles[v['mesh']] for oid,v in dependencies['objects'].items()}
    doc,_=reader.group(folder,entry,rules)
    assert all(index[k]['kind']==v[0] for k,v in rules.items())
    assert policy_digest(doc)==group['policy']
    for m in doc['meshes']:
        barrier_policy(m,fingerprint(m,dependencies,prior['palette']),prior)
    assert all(prior['palette'][k]==v for k,v in doc['materials'].items()),'Review shared finish changes separately'
    meshes,_=core.validate(doc)
    assert set(meshes)==set(roles)
    ids=core.signatures(doc)
    hashes=base64.b64decode(group['fingerprints'],validate=True)
    next_hashes=digests(ids)
    assert len(hashes)==len(next_hashes)
    delta=[oid for i,oid in enumerate(sorted(ids))
           if hashes[16*i:16*i+16]!=next_hashes[16*i:16*i+16]]
    return rules,delta,doc


def gate(s):
    result=env['load_module']('ue_c3_walk').check(env,s)
    result['surfaces']=env['surfaces'](s)
    return result


def fingerprint(mesh,index,palette):
    return core.digest([wp.BUILDER,index['meshes'][mesh['name']]['sha256'],
                        palette[mesh['materials'][0]]])


def barrier_policy(mesh,sig,prior):
    if mesh['kind']=='barrier':
        assert sig==prior['meshes'][mesh['name']]['hash'],'Moving or rebuilding guards needs a new boundary review'


def preview(ctx,prior,doc,changes,daylight=False):
    """Test the complete proposed assembly before any asset creation or package save."""
    city.pilot.clean()
    assert wp.IO.new_map_from_template(MAP,False)
    try:
        ctx.world,ctx.dry=wp.package(),True
        assert ctx.world.startswith('/Temp/Untitled')
        ctx.owner=u.DynamicMesh(name='C0Trial_'+uuid.uuid4().hex)
        live=wp.actors()
        ctx.rows=prior['meshes'].copy()
        ctx.actors={k:live[k] for k in prior['actors']}
        ctx.mats={k:u.load_asset(v) for k,v in prior['materials'].items()}
        ctx.palette=prior['palette']
        ctx.history={}
        shade.bind(env,ctx,prior)
        for k in ctx.actors:
            env['actor_check'](ctx,k)
        for tag,ids in changes.items():
            _,expected,doc3=edit_data(tag,doc['groups'][tag],prior['groups'][tag],prior)
            assert ids==expected
            index=read(LIVE/tag/'index/dependencies.json')
            for m in doc3['meshes']:
                sig=fingerprint(m,index,ctx.palette)
                barrier_policy(m,sig,prior)
                if sig!=ctx.rows[m['name']]['hash']:
                    env['build'](ctx,tag,m,sig)
        if daylight:
            shade.install(env,ctx)
        shade.verify(env,ctx)
        result=gate(ctx)
    finally:
        env['restore'](ctx)
    assert read(REG)==prior
    return result


def run(commit_sha=None,accept_ids=(),audit=False,daylight=False):
    """Preview saved Blender changes. Commit by reviewed LIVE manifest digest and exact changed IDs.
    A repeat reads the installed map and checks all components. audit=True re-reads all geometry.
    """
    s=env['initial']()
    prior=read(REG)
    assert prior['level']==MAP and prior['template']==sha(reader.C2) and prior['packages']==s.disk
    sig,doc=manifest()
    verify_pins(doc,sig)
    assert prior['groups'].keys()==doc['groups'].keys()
    changes={}
    for tag,g in doc['groups'].items():
        group=prior['groups'][tag]
        if g['transfer_sha256']!=group['source']:
            _,ids,_=edit_data(tag,g,group,prior)
            assert ids,'Unexplained batch change'
            changes[tag]=ids
    report=dict(manifest=sig,changes=changes,applied=False,verified={},groups=len(doc['groups']))
    if daylight:
        assert not prior.get('daylight') and changes=={'C320':['canopy:-78:22']}
        report['daylight']={role:shade.name(role) for role in shade.TINT}
    if commit_sha:
        assert changes and commit_sha==sig and sorted(accept_ids)==sorted(k for v in changes.values() for k in v)
    if changes:
        report['preview']=preview(s,prior,doc,changes,daylight)
        wp.save('preview',report)
        if not commit_sha:
            print('C3 preview',sig,changes)
            return report
    city.pilot.clean()
    assert read(REG)==prior and wp.contents()==s.disk and env['protected']()==s.before
    assert wp.L.load_level(MAP,u.LevelEditorUnsavedChangesPolicy.FAIL)
    s.world,s.dry=MAP,False
    try:
        city.pilot.clean()
        bind_existing(s,prior)
        groups=prior['groups'].copy()
        if changes:
            report['backup']=backup(prior)
            for tag,ids in changes.items():
                g=doc['groups'][tag]
                rules,expected,transfer=edit_data(tag,g,groups[tag],prior)
                assert ids==expected
                index=read(LIVE/tag/'index/dependencies.json')
                result=dict(added=[],swapped=[],changed=ids)
                for mesh in transfer['meshes']:
                    key=mesh['name']
                    sig_mesh=fingerprint(mesh,index,s.palette)
                    barrier_policy(mesh,sig_mesh,prior)
                    if s.rows[key]['hash']==sig_mesh:
                        continue
                    path=BASE+'/'+tag+'/Meshes/'+key+'_'+sig_mesh[:16]
                    if wp.E.does_asset_exist(path):
                        asset=u.load_asset(path)
                        assert str(wp.E.get_metadata_tag(asset,'WP_Fingerprint'))==sig_mesh
                        s.history[sig_mesh]=asset
                    if env['build'](s,tag,mesh,sig_mesh):
                        result['added'].append(key)
                    result['swapped'].append(key)
                assert result['swapped']
                groups[tag]=owner(tag,g,core.signatures(transfer))
                report['verified'][tag]=result
            if daylight:
                shade.install(env,s)
            report['before_save']=gate(s)
            write_registry(s,sig,groups,prior)
            report['applied']=True
        else:
            if audit:
                for tag,g in doc['groups'].items():
                    _,changed,doc3=edit_data(tag,g,groups[tag],prior)
                    assert not changed
                    for m in doc3['meshes']:
                        k=m['name']
                        report['verified'][k]=env['readback'](s.actors[k].static_mesh_component.static_mesh,m,tag)
                report['checks']=gate(s)
            city.pilot.clean()
            assert not report['applied'] and wp.contents()==s.disk and read(REG)==prior
    finally:
        if wp.package()==MAP:
            env['restore'](s)
    report.update(restored=s.origin,protected=len(s.before))
    wp.save('last_update',report)
    print('C3 verified',s.origin,len(report['verified']),changes)
    return report


def locate(project_id,select=False):
    """Resolve a retired /body record, current parent ID or child ID to its stored LOD0 range.
    For C3 a current export must be available. Export unchanged artist files first on a clean checkout.
    """
    assert wp.package()==MAP
    reg=read(REG)
    assert sha(reader.C2)==reg['template'] and wp.contents()==reg['packages']
    for earlier in (reader.C1,reader.C2):
        data=read(earlier)
        key=data.get('retired',{}).get(project_id,project_id)
        row=data['children'].get(key) or data['entries'].get(key)
        if row:
            a=wp.actors()[row['actor']]
            assert a.static_mesh_component.static_mesh.get_path_name()==data['meshes'][row['actor']]
            if select:
                wp.A.set_selected_level_actors([a])
            return a,dict(row,id=key,requested=project_id)
    parent=project_id.rsplit('/',1)[0] if '/' in project_id else project_id
    sig,doc=manifest()
    verify_pins(doc,sig)
    for tag,group in reg['groups'].items():
        art=source(tag,doc['groups'][tag])
        identity=art/'registry'/(tag+'.json')
        assert sha(identity)==group['identity']
        if parent not in read(identity)['ids']:
            continue
        assert doc['groups'][tag]['transfer_sha256']==group['source'],'The UE group has a different revision'
        row=read(LIVE/tag/'index/dependencies.json')['objects'][parent]
        entry=dict(actor=row['mesh'],id=parent,pivot=row['pivot'],start=row['start'],
                   count=row['count'],group=tag,requested=project_id)
        if parent!=project_id:
            part=next((p for p in row['parts'] if p['id']==project_id),None)
            if part:
                entry.update(part)
            elif parent+'/body'!=project_id:
                raise KeyError(project_id)
        a=wp.actors()[row['mesh']]
        assert a.get_path_name()==reg['actors'][row['mesh']]
        assert a.static_mesh_component.static_mesh.get_path_name()==reg['meshes'][row['mesh']]['path']
        if select:
            wp.A.set_selected_level_actors([a])
        return a,entry
    raise KeyError(project_id)
