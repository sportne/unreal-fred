"""Reimport the William pilot after pilot.py export. Use a clean Main in exclusive Unreal MCP.
run() previews changed IDs. run(commit_sha=..., accept_ids=[...]) applies exactly that preview.
Back up and retain ue_pilot_registry.json with the map and its generated packages.
"""
import importlib.util
import json
import re
import shutil
from pathlib import Path
from types import SimpleNamespace
import uuid
import unreal as u

spec = importlib.util.spec_from_file_location('william',Path(__file__).with_name('ue_pilot.py'))
wp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wp)
REG = Path(__file__).with_name('ue_pilot_registry.json')
PUBLISH = wp.P/'blender/publish'


def protected():
    return {p.relative_to(wp.ROOT).as_posix():wp.sha(p) for d in ('Art','Config','Content','tools/unreal')
            for p in (wp.ROOT/d).rglob('*') if p.is_file() and not p.is_relative_to(wp.DISK)}


def clean():
    assert not wp.ED.get_game_world() and not wp.L.is_in_play_in_editor()
    assert not wp.IO.get_dirty_content_packages() and not wp.IO.get_dirty_map_packages()


def children(meshes,roster=None):
    """Resolve authored pieces to editable LOD0 triangles. Batches retain their own pivots."""
    result = {}
    for key,m in meshes.items():
        for o in m.get('objects',[]):
            oid = o['id']
            cursor = o['start']
            for p in o['parts']:
                cid,n = p['id'],p['count']
                assert p['start']==cursor and isinstance(n,int) and n>0, cid
                if cid==oid+'/body':
                    assert len(o['parts'])==1
                else:
                    assert re.fullmatch(re.escape(oid)+r'/C[0-9]{4,}',cid) and cid not in result,cid
                    pts = [m['vertices'][i] for f in m['faces'][cursor:cursor+n] for i in f]
                    bounds = [[fn(col) for col in zip(*pts)] for fn in (min,max)]
                    result[cid] = dict(parent=oid,actor=key,start=cursor,count=n,
                        bounds_m=bounds,geometry_sha256=wp.core.digest(pts))
                cursor += n
            assert cursor==o['start']+o['count'], oid
    if result:
        if roster is None:
            roster = wp.ART/'registry/divisions.json'
        source = wp.read(roster)
        seen = set()
        for oid,group in source['parents'].items():
            assert group['retired']==oid+'/body'
            for p in group['children']:
                cid = p['id']
                assert result[cid]['parent']==oid and cid not in seen
                seen.add(cid)
                result[cid].update(unit=p['unit'],role=p['role'])
        assert seen==set(result)
    return result


def locate(project_id,select=False):
    """Return the owning actor and LOD0 face range. Selection also frames a child from above."""
    assert wp.package()==wp.MAP
    registry = wp.read(REG)
    retired = registry.get('retired',{}).get(project_id)
    if retired:
        row = dict(registry['entries'][retired],retired_id=project_id,replaced_by=retired)
    else:
        row = registry.get('children',{}).get(project_id) or registry['entries'][project_id]
    key = row['actor']
    actor = wp.actors()[key]
    assert actor.get_path_name()==registry['actors'][key] and actor.actor_has_tag(wp.MARK)
    assert actor.static_mesh_component.static_mesh.get_path_name()==registry['meshes'][key]
    if select:
        wp.A.set_selected_level_actors([actor])
        if 'bounds_m' in row:
            lo,hi = row['bounds_m']
            center = wp.pos(*[(a+b)/2 for a,b in zip(lo,hi)])
            span = 100*max(b-a for a,b in zip(lo,hi))
            origin = center + wp.V(-.7*span,.35*span,1.2*span)
            wp.ED.set_level_viewport_camera_info(origin,u.MathLibrary.find_look_at_rotation(origin,center))
    return actor,row


def record(state):
    pieces = children(state.meshes)
    retired = {r['parent']+'/body':r['parent'] for r in pieces.values()}
    return dict(source=state.source,children=pieces,retired=retired,packages=wp.contents(),mesh_hashes=state.hashes,palette=state.palette,
        actors={k:a.get_path_name() for k,a in state.actors.items()},
        meshes={k:a.get_path_name() for k,a in state.assets.items()},
        materials={k:a.get_path_name() for k,a in state.mats.items()},master=state.master.get_path_name(),
        level=wp.MAP,bindings=wp.sequences(),entries={o['id']:dict(actor=k,start=o['start'],count=o['count'],
        pivot=o['pivot'],signature=state.ids[o['id']]) for k,m in state.meshes.items() for o in m.get('objects',[])})


def backup(prior):
    """Preserve the exact last accepted map, all referenced packages and matching registry."""
    folder = wp.OUT/'recovery'/uuid.uuid4().hex
    assert folder.resolve()==folder and not folder.exists()
    folder.mkdir(parents=True)
    assert wp.contents()==prior['packages'] and wp.read(REG)==prior
    shutil.copytree(wp.DISK,folder/'WilliamPilot')
    shutil.copyfile(REG,folder/REG.name)
    actual = {p.relative_to(folder/'WilliamPilot').as_posix():wp.sha(p)
              for p in (folder/'WilliamPilot').rglob('*') if p.is_file()}
    assert actual==prior['packages']==wp.contents()
    assert wp.sha(folder/REG.name)==wp.sha(REG) and wp.read(folder/REG.name)==prior
    (folder/'verified.json').write_text(json.dumps(dict(registry_sha256=wp.sha(REG),
        pilot_files=len(actual),original_map=wp.MAP),indent=2))
    print('WP verified recovery backup',str(folder))
    return str(folder.relative_to(wp.ROOT))


def run(commit_sha=None,accept_ids=(),*,exercise=False,stage=None,inspect=None,trial_edit=False):
    """Same-ID, same-batch geometry and finish changes. Keep pre-existing packages immutable."""
    if not __debug__:
        raise RuntimeError('Assertions required')
    clean()
    assert wp.package()==wp.MAIN and REG.resolve()==REG and wp.DISK.resolve()==wp.DISK
    replacement = REG.with_suffix('.pending')
    assert not replacement.exists() and not replacement.is_symlink(), 'Review the interrupted registry commit before writing'
    prior = wp.read(REG)
    before = protected()
    assert wp.contents()==prior['packages'], 'Pilot package conflict. Review before importing.'
    assert not (exercise and commit_sha) and not (inspect and commit_sha)
    assert not trial_edit or stage is not None
    root = wp.P/'blender/uecheck/publish' if exercise else PUBLISH
    if stage is not None:
        assert not (exercise or commit_sha) and re.fullmatch('[A-Za-z0-9_]+',stage)
        root = wp.P/'revision/blender/checks'/stage/('edit_publish' if trial_edit else 'publish')
        assert root.resolve()==root
    transient = exercise or stage is not None
    data = wp.transfer('current',root/'current.json')
    index = wp.read(root/'index/dependencies.json')
    assert index['transfer_sha256']==data.source and set(index['objects'])==set(data.ids)
    assert not data.missing and prior['entries'].keys()==data.ids.keys()
    assert set(data.meshes)==set(prior['meshes']) and set(data.palette)==set(prior['palette'])
    assert set(data.meshes)==set(index['meshes'])|{'SM_WP_PocketGuard'}
    for key,m in index['meshes'].items():
        path = root/'batches'/(m['sha256']+'.json')
        assert wp.sha(path)==m['sha256'] and wp.read(path)==data.meshes[key]
        assert data.items[key]==index['instances'][key]
    for k,m in data.meshes.items():
        for o in m.get('objects',[]):
            assert prior['entries'][o['id']]['actor']==k
    ids = sorted(k for k,v in data.ids.items() if list(v)!=prior['entries'][k]['signature'])
    finishes = sorted(k for k,v in data.palette.items() if v!=prior['palette'][k])
    hashes = {k:wp.core.digest([wp.BUILDER,m,data.palette[m['materials'][0]]]) for k,m in data.meshes.items()}
    builds = sorted(k for k in hashes if hashes[k]!=prior['mesh_hashes'][k])
    prior_children = prior.get('children',{})
    roster = root.parent/'ready/registry/divisions.json' if stage is not None else None
    next_children = children(data.meshes,roster)
    for cid,row in prior_children.items():
        assert cid in next_children and all(next_children[cid][k]==row[k] for k in ('parent','unit','role')),(
            'Missing or reassigned child',cid)
    delta = sorted(k for k,v in next_children.items() if
                   v['geometry_sha256']!=prior_children.get(k,{}).get('geometry_sha256'))
    if not builds:
        assert prior_children==next_children
    report = dict(source=data.source,changed=ids,children=delta,materials=finishes,batches=builds,applied=False)
    if commit_sha:
        assert commit_sha==data.source and sorted(accept_ids)==ids
    if builds and not (transient or commit_sha):
        print('WP preview',report)
        return report
    if exercise:
        assert ids==['VGIN:2317361'] and builds==['SM_WP_C1_building_block'] and not finishes
    if stage is not None:
        approved = wp.read(root.parent/'report.json')
        assert data.source==approved['edit_sha256' if trial_edit else 'base_sha256']
        assert ids==sorted(approved['delta']['objects']) and builds==sorted(approved['delta']['meshes'])
        assert not finishes and all(k.startswith('SM_WP_C1_building') for k in builds)
        if trial_edit:
            earlier = wp.transfer('current',root.parent/'publish/current.json')
            assert earlier.source==approved['base_sha256']
            base = children(earlier.meshes,roster)
            changed = sorted(k for k,v in next_children.items() if v['geometry_sha256']!=base[k]['geometry_sha256'])
            assert changed==[approved['changed_child']]
            report['edited_since_stage'] = changed
    camera = wp.ED.get_level_viewport_camera_info()
    loaded = False
    try:
        assert wp.L.load_level(wp.MAP,u.LevelEditorUnsavedChangesPolicy.FAIL)
        loaded = True
        clean()
        live = wp.actors()
        s = SimpleNamespace(world=wp.MAP,dry=transient,portable=True,stages=['current'],
            assets={k:u.load_asset(v) for k,v in prior['meshes'].items()},
            mats={k:u.load_asset(v) for k,v in prior['materials'].items()},
            master=u.load_asset(prior['master']),actors={k:live[k] for k in prior['actors']},
            ids=data.ids,source=data.source,hashes=hashes,palette=data.palette,meshes=data.meshes)
        assert wp.sequences()==prior['bindings']
        wp.boundaries()
        for key,a in s.actors.items():
            c = a.static_mesh_component
            m = data.meshes[key]
            assert prior['actors'][key]==a.get_path_name() and a.actor_has_tag(wp.MARK)
            assert a.get_actor_location()==wp.pos(0,0,0) and a.get_actor_rotation()==u.Rotator()
            assert a.get_actor_scale3d()==wp.V(1,1,1) and c.is_visible()==m['visible']
            assert c.static_mesh==s.assets[key] and list(c.get_materials())==[s.mats[m['materials'][0]]]
            assert a.get_actor_enable_collision()==m['collision']
            assert str(wp.E.get_metadata_tag(c.static_mesh,'WP_Fingerprint'))==prior['mesh_hashes'][key]
        if builds and stage is None:
            report['backup'] = backup(prior)
        if transient:
            s.owner = u.DynamicMesh(name='C0Trial_'+uuid.uuid4().hex)
        for k in finishes:
            sig = wp.core.digest([wp.BUILDER,k,data.palette[k]])
            path = wp.BASE+'/Materials/MI_'+k[2:]+'_'+sig[:16]
            if wp.E.does_asset_exist(path):
                mat = u.load_asset(path)
                assert str(wp.E.get_metadata_tag(mat,'WP_Fingerprint'))==sig
                s.mats[k] = mat
            else:
                s.mats[k] = wp.make_mat(s,k,data.palette[k])
        for k in builds:
            m,sig = data.meshes[k],hashes[k]
            path = wp.BASE+'/Meshes/'+k+'_'+sig[:16]
            if not transient and wp.E.does_asset_exist(path):
                asset = u.load_asset(path)
                assert str(wp.E.get_metadata_tag(asset,'WP_Fingerprint'))==sig
            else:
                asset = wp.make_sm(s,k,m,s.mats[m['materials'][0]],sig)
            s.assets[k] = asset
            s.actors[k].modify()
            s.actors[k].static_mesh_component.modify()
            s.actors[k].static_mesh_component.set_static_mesh(asset)
        report['readback_cm'] = wp.verify(s)
        if inspect:
            inspect(s)
        if exercise:
            report['injected_failure'] = 'after changed mesh readback, before map save'
            raise InterruptedError('Controlled recovery rehearsal')
        if builds and not transient:
            assert commit_sha and not wp.IO.get_dirty_content_packages()
            assert protected()==before and wp.package()==wp.MAP
            assert wp.L.save_current_level()
            with replacement.open('x',encoding='utf8') as f:
                f.write(json.dumps(record(s),sort_keys=True,separators=(',',':'))+'\n')
            replacement.replace(REG)
            report['applied'] = True
    except InterruptedError:
        if not exercise or 'injected_failure' not in report:
            raise
    finally:
        # Single synchronous editor call. Only this newly opened map can have our unsaved changes.
        if loaded and wp.package()==wp.MAP:
            assert all(p.get_path_name()==wp.MAP for p in wp.IO.get_dirty_map_packages())
            assert wp.L.load_level(wp.MAIN,u.LevelEditorUnsavedChangesPolicy.DISCARD)
            if camera:
                wp.ED.set_level_viewport_camera_info(*camera)
        assert protected()==before
    clean()
    assert wp.package()==wp.MAIN and wp.contents()==wp.read(REG)['packages']
    report['restored'] = wp.package()
    print('WP reimport',ids,builds,report['applied'])
    return report
