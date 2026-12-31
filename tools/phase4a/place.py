"""Fit named streetscape placements to the existing MarketStreets test level."""
from pathlib import Path
import json
import math
import re
import runpy
import unreal as u

HERE = Path(__file__).resolve().parent
pub = runpy.run_path(str(HERE/'publish.py'))
env = pub['env']
wp,A,ED,L,IO,OUT,MARK,MAP = [env[k] for k in ('wp','A','ED','L','IO','OUT','MARK','MAP')]
point = env['point']
V = u.Vector
SOURCE = HERE/'placements.json'
JUNCTIONS = HERE/'junctions.json'
LAYERS = {None:SOURCE, 'junctions':JUNCTIONS, 'utilities':HERE/'utilities.json',
          'character':HERE/'character.json'}
GUARDS = {'junctions':pub['check_base'],'utilities':pub['check_utility_base'],
          'character':pub['check_character_base']}
STAGES = {'junctions':pub['STAGE'],'utilities':pub['UTILITY_STAGE'],'character':pub['CHARACTER_STAGE']}
BASKET = 'SM_MSI_FlutedWastebasket'
STREETLIFE = '/Game/MarketSquare/StreetLife/'
MAP_FILE = pub['ROOT']/'Content/World/MarketStreets/L_MarketStreets.umap'
LEDGER = HERE/'installed.json'


def proxies(row):
    for key,suffix in (('proxy','_Block'),('proxy2','_Block2')):
        if key in row:
            radius,height = row[key]
            assert all(math.isfinite(n) and n>0 for n in (radius,height)),row['id']
            a,b,z = row.get(key+'_position',row['position'])
            yield row['id']+suffix,radius,height,a,b,z


def rows(layer=None,*,source=None,match_package=None):
    placements = pub['read'](source or LAYERS[layer])['placements']
    ids = {r['id'].lower() for r in placements}
    assert len(ids)==len(placements)>0
    assert all(re.fullmatch('[a-z0-9_]+',k) for k in ids)
    if layer=='character':
        pub['check_character_base'](match_package=match_package)
        pin = pub['read'](pub['CHARACTER_PIN'])
        assert pub['digest'](placements[:193])==pin['wp09'], 'Unexpected WP09 or inherited edits'
    if layer=='utilities':
        pub['check_utility_base'](match_package=match_package)
        first = pub['read'](JUNCTIONS)['placements']
        assert placements[:len(first)]==first, 'Do not change accepted 4A.2 placements'
    if layer:
        pub['check_base'](match_package=match_package)
        desired = {r['id']:r for r in placements}
        for original in pub['read'](SOURCE)['placements']:
            candidate = desired[original['id']]
            if original.get('preview'):
                # A supported legend may replace a blank. Preserve all original
                # IDs, host relationships, transforms, proxies and preview flags.
                for k in original.keys() | candidate.keys():
                    if k not in ('mesh','observation','estimate','confidence'):
                        assert original.get(k)==candidate.get(k),(original['id'],k)
            elif layer!='character' or original['id'] not in pin['moved']:
                assert candidate==original,original['id']
        for row in placements:
            if 'proxy2' in row:
                assert layer=='character' and 'proxy' in row and 'proxy2_position' in row,row['id']
            for key in ('proxy','proxy2'):
                if key+'_position' in row:
                    assert layer in ('utilities','character') and key in row,row['id']
                    bottom = row[key+'_position']
                    assert len(bottom)==3 and all(math.isfinite(x) for x in bottom),row['id']
            for label,*_ in proxies(row):
                assert label.lower() not in ids,label
                ids.add(label.lower())
            if row.get('host'):
                assert row['host'] in desired and row['host']!=row['id'],row['id']
    return placements


def angle(row):
    yaw = math.degrees(math.atan2(1,-2))-row['yaw']
    du,dv = row.get('slope',[0,0])
    if not (du or dv):
        return u.Rotator(yaw=yaw)
    # Preserve +X plan heading and match the street normal even across a crossfall.
    x,y = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    dx,dy = wp.xy(-du,-dv)
    return u.MathLibrary.make_rot_from_xz(V(x,y,-x*dx+y*dy),V(dx,-dy,1))


def specs(items,layer=None,*,signed_visuals=False,match_package=None):
    heights = env['elevations']([[*r['position'][:2],r.get('ground_z',r['position'][2])] for r in items])
    specs, checks, policies = {}, {}, {}
    index = pub['read'](pub['INDEX'])
    cylinder = u.load_asset('/Engine/BasicShapes/Cylinder')
    if layer:
        # A fresh checkout has the pinned library but no old transfer cache.
        # Keep the accepted proxy policy for every original mesh. This also
        # covers the two prebuilt street blades first placed in 4A.2.
        base = GUARDS[layer](match_package=match_package)
        policies.update({key:'none' for key in index['sources'] if key.lower() in base})
        inherited = LAYERS['utilities'] if layer=='character' else JUNCTIONS if layer=='utilities' else SOURCE
        solids = {r['mesh'] for r in pub['read'](inherited)['placements'] if 'proxy' in r}
        for r in items:
            if r['mesh'] in solids:
                assert 'proxy' in r,r['id']
    for r,(ground,surface) in zip(items,heights):
        name,key = r['id'],r['mesh']
        direct = layer=='character' and key==BASKET
        assert direct or key in index['sources'], key
        delta = ground-r.get('ground_z',r['position'][2])
        assert abs(delta)<.03, (name,delta,surface)
        checks[name] = dict(ground=ground,surface=surface,delta_mm=delta*1000)
        obj = u.load_asset(STREETLIFE+key if direct else pub['DEST']+'/'+key)
        assert obj and obj.get_name()==key
        if direct:
            assert name.startswith('F02_') and not r.get('host') and r['yaw']==0
            assert r['scale']==[1,1,1] and r['proxy']==[.285,.733] and r['position'][2]==r['ground_z']
            assert not any(k in r for k in ('proxy_position','proxy2','slope'))
            assert obj.get_num_sections(0)==2
            assert [obj.get_material(i) for i in range(2)]==[
                u.load_asset(STREETLIFE+n) for n in ('MI_MSI_Liner','MI_MSI_Cast')]
            policies[key]='none'
        if signed_visuals:
            # crown.py verifies all 291 fingerprints, including the collision
            # policies, before use. No transfer cache is required on checkout.
            assert layer=='character'
            policies[key]='none'
        if key not in policies:
            transfer = pub['read'](OUT/'transfer'/(index['sources'][key]+'.json'))
            for mesh in transfer['meshes']:
                policies[mesh['name']] = mesh['collision']
        if name.startswith(('L01_','L02_','T01_','T02_')):
            assert 'proxy' in r or (r.get('host') and policies[key]=='none'),name
        a,b,z = r['position']
        folder = 'Market Streets/'+r.get('folder','Props')
        specs[name] = (obj,point(a,b,z),angle(r),V(*r.get('scale',[1,1,1])),
                       'proxy' not in r and policies[key]=='complex',False,folder)
        for label,radius,height,a,b,z in proxies(r):
            assert cylinder
            specs[label] = (cylinder,point(a,b,z+height*.5),u.Rotator(),
                                    V(2*radius,2*radius,height),True,True,folder+'/Collision')
    assert len(specs)==len(items)+sum(1 for r in items for _ in proxies(r))
    return specs, checks


def assign(a,name,desired):
    mesh,loc,rot,scale,block,hidden,folder = desired
    if a is None:
        a = A.spawn_actor_from_class(u.StaticMeshActor,loc,rot)
        a.set_actor_label(name)
        a.set_editor_property('tags',[u.Name(MARK),u.Name(name)])
    else:
        assert a.actor_has_tag(MARK) and a.actor_has_tag(name)
        a.set_actor_location_and_rotation(loc,rot,False,True)
    a.set_folder_path(folder)
    a.set_actor_scale3d(scale)
    c = a.static_mesh_component
    c.set_static_mesh(mesh)
    c.set_collision_profile_name('BlockAll' if block else 'NoCollision')
    a.set_actor_enable_collision(block)
    c.set_cast_shadow(not hidden)
    c.set_visibility(not hidden,True)
    c.set_hidden_in_game(hidden,True)
    return a


def verify(a,name,desired):
    mesh,loc,rot,scale,block,hidden,folder = desired
    assert a.get_actor_label()==name and a.actor_has_tag(name) and a.actor_has_tag(MARK),name
    assert a.static_mesh_component.static_mesh==mesh and str(a.get_folder_path())==folder, name
    assert (a.get_actor_location()-loc).length()<.01 and (a.get_actor_scale3d()-scale).length()<.0001,name
    for p,q in zip(a.get_actor_rotation().to_tuple(),rot.to_tuple()):
        assert abs((p-q+180)%360-180)<.001, (name,p,q)
    c = a.static_mesh_component
    assert a.get_actor_enable_collision()==block and c.is_visible()!=hidden,name
    assert c.get_editor_property('hidden_in_game')==hidden and c.get_editor_property('cast_shadow')!=hidden,name
    assert str(c.get_collision_profile_name())==('BlockAll' if block else 'NoCollision'),name
    assert (c.get_collision_enabled()!=u.CollisionEnabled.NO_COLLISION)==block,name
    assert list(c.get_materials())==[mesh.get_material(i) for i in range(mesh.get_num_sections(0))],name


def collision(items):
    report = {}
    for label,radius,height,a,b,z in (v for row in items for v in proxies(row)):
        name = label.removesuffix('_Block')
        h = u.SystemLibrary.line_trace_single(ED.get_editor_world(),point(a+radius+.2,b,z+height*.5),
              point(a,b,z+height*.5),u.TraceTypeQuery.ECC_VISIBILITY,False,[],u.DrawDebugTrace.NONE)
        assert h and h.to_dict()['hit_actor'].get_actor_label()==label, name
        d = (h.to_dict()['impact_point']-point(a,b,z+height*.5)).length()
        assert abs(d-radius*100)<1, (name,d,radius)
        report[name]=d
    return report



def fingerprint(spec):
    obj,loc,rot,scale,block,hidden,folder = spec
    return pub['model'].digest([obj.get_path_name(),loc.to_tuple(),rot.to_tuple(),
                                scale.to_tuple(),block,hidden,folder])


def run(layer=None,*,snapshot=None):
    env['clean']()
    if LEDGER.exists() and 'crown' in pub['read'](LEDGER):
        assert layer=='character' and snapshot is None, 'Already at the Crown revision'
        return runpy.run_path(str(HERE/'crown.py'))['run']()
    env['check']()
    assert wp.package()==MAP
    env['audit']()
    assert pub['packages']()==pub['read'](pub['INDEX'])['packages']
    source = LAYERS[layer]
    if snapshot:
        assert layer=='character' and re.fullmatch('[A-Za-z0-9_]+',snapshot)
        source = STAGES[layer].parent/'layout'/(snapshot+'.json')
        assert pub['read'](source)['through']==snapshot
    source_hash = pub['sha'](source)
    items = rows(layer,source=source)
    desired,ground = specs(items,layer)
    live = wp.actors()
    owned = {k:a for k,a in live.items() if a.actor_has_tag(MARK)}
    external = {k.lower() for k in live.keys()-owned.keys()}
    assert not any(k.lower() in external for k in desired)
    before = pub['sha'](MAP_FILE)
    old = pub['read'](LEDGER) if LEDGER.exists() else dict(map_sha256=before,actors={})
    assert old['map_sha256']==before, 'Map edited outside of placement script. Review before continuing.'
    assert old['actors'].keys()==owned.keys() and owned.keys()<=desired.keys(), 'Review missing IDs'
    hashes = {k:fingerprint(s) for k,s in desired.items()}
    changed = [k for k in desired if hashes[k]!=old['actors'].get(k)]
    if layer=='character':
        pin = pub['read'](pub['CHARACTER_PIN'])
        accepted = pub['read'](LAYERS['utilities'])['placements']
        inherited = {r['id'] for r in accepted} | {k for r in accepted for k,*_ in proxies(r)}
        assert not (inherited-set(pin['moved'])).intersection(changed)
        assert all(hashes[k]==v for k,v in pin['moved'].items()), 'Incorrect WP09 transforms'
        if 'L02_P_001_Shoe' not in owned:
            prior,_ = specs(accepted,layer)
            for k in inherited:
                verify(owned[k],k,prior[k])
    if layer=='utilities':
        accepted = pub['read'](JUNCTIONS)['placements']
        inherited = {r['id'] for r in accepted} | {r['id']+'_Block' for r in accepted if 'proxy' in r}
        assert not inherited.intersection(changed), 'Unexpected 4A.2 actor or proxy changes'
        for key in inherited:
            verify(owned[key],key,desired[key])
    if layer:
        original = pub['read'](SOURCE)['placements']
        unchanged = {r['id'] for r in original if not r.get('preview')}
        unchanged.update(r['id']+'_Block' for r in original if 'proxy' in r)
        if layer=='character':
            unchanged.difference_update(pin['moved'])
        assert not unchanged.intersection(changed), 'Unexpected 4A.1 changes'
        for name,(mesh,loc,rot,scale,block,hidden,folder) in desired.items():
            assert block==hidden, 'Only proxy cylinders can block in junctions: '+name
    if changed:
        pub['backup']('place',[MAP_FILE,LEDGER,source])
    for name,spec in desired.items():
        a = owned.get(name)
        if name in changed:
            a = assign(a,name,spec)
        verify(a,name,spec)
    A.select_nothing()
    report = dict(env['audit'](),changed=changed,ground=ground,proxy_radii_cm=collision(items),
                  visual_count=len(items),blocking_count=sum(s[4] for s in desired.values()))
    if changed:
        assert pub['sha'](source)==source_hash, 'Placement input changed during update'
        assert L.save_current_level()
        env['clean']()
        assert L.load_level(env['TEMPLATE']) and L.load_level(MAP)
        env['clean']()
        reopened = wp.actors()
        for name,spec in desired.items():
            verify(reopened[name],name,spec)
        report.update(env['audit'](),proxy_radii_cm=collision(items))
    env['clean']()
    report.update(map_sha256=pub['sha'](MAP_FILE),protected=env['check']())
    if changed:
        temp = LEDGER.with_suffix('.pending')
        temp.write_text(json.dumps(dict(actors=hashes,map_sha256=report['map_sha256']),
                                   indent=2,sort_keys=True)+'\n')
        temp.replace(LEDGER)
    else:
        assert before==report['map_sha256']
    folder = OUT
    if layer:
        GUARDS[layer]()
        report.update(source_sha256=source_hash,stage=pub['read'](source)['through'])
        folder = STAGES[layer]/source_hash[:12]
        folder.mkdir(parents=True,exist_ok=True)
        (folder/LAYERS[layer].name).write_bytes(source.read_bytes())
    (folder/('place.json' if changed else 'place_repeat.json')).write_text(json.dumps(report,indent=2))
    return dict(actors=report['actors'],changed=len(changed),protected=report['protected'],
                radii=len(report['proxy_radii_cm']),stamp=report['map_sha256'])
