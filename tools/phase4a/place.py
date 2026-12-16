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
MAP_FILE = pub['ROOT']/'Content/World/MarketStreets/L_MarketStreets.umap'
LEDGER = HERE/'installed.json'


def rows():
    placements = pub['read'](SOURCE)['placements']
    ids = {r['id'].lower() for r in placements}
    assert len(ids)==len(placements)>0
    assert all(re.fullmatch('[a-z0-9_]+',k) for k in ids)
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


def specs(items):
    heights = env['elevations']([[*r['position'][:2],r.get('ground_z',r['position'][2])] for r in items])
    specs, checks, policies = {}, {}, {}
    index = pub['read'](pub['INDEX'])
    cylinder = u.load_asset('/Engine/BasicShapes/Cylinder')
    for r,(ground,surface) in zip(items,heights):
        name,key = r['id'],r['mesh']
        assert key in index['sources'], key
        delta = ground-r.get('ground_z',r['position'][2])
        assert abs(delta)<.03, (name,delta,surface)
        checks[name] = dict(ground=ground,surface=surface,delta_mm=delta*1000)
        obj = u.load_asset(pub['DEST']+'/'+key)
        assert obj and obj.get_name()==key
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
        if 'proxy' in r:
            radius,height = r['proxy']
            assert radius>0 and height>0 and cylinder
            specs[name+'_Block'] = (cylinder,point(a,b,z+height*.5),u.Rotator(),
                                    V(2*radius,2*radius,height),True,True,folder+'/Collision')
    assert len(specs)==len(items)+sum('proxy' in r for r in items)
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
    for row in items:
        if 'proxy' not in row:
            continue
        name = row['id']
        radius,height = row['proxy']
        a,b,z = row['position']
        h = u.SystemLibrary.line_trace_single(ED.get_editor_world(),point(a+radius+.2,b,z+height*.5),
              point(a,b,z+height*.5),u.TraceTypeQuery.ECC_VISIBILITY,False,[],u.DrawDebugTrace.NONE)
        assert h and h.to_dict()['hit_actor'].get_actor_label()==name+'_Block', name
        d = (h.to_dict()['impact_point']-point(a,b,z+height*.5)).length()
        assert abs(d-radius*100)<1, (name,d,radius)
        report[name]=d
    return report



def fingerprint(spec):
    obj,loc,rot,scale,block,hidden,folder = spec
    return pub['model'].digest([obj.get_path_name(),loc.to_tuple(),rot.to_tuple(),
                                scale.to_tuple(),block,hidden,folder])


def run():
    env['clean']()
    env['check']()
    assert wp.package()==MAP
    env['audit']()
    assert pub['packages']()==pub['read'](pub['INDEX'])['packages']
    items = rows()
    desired,ground = specs(items)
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
    if changed:
        pub['backup']('place',[MAP_FILE,LEDGER,SOURCE])
    for name,spec in desired.items():
        a = owned.get(name)
        if name in changed:
            a = assign(a,name,spec)
        verify(a,name,spec)
    A.select_nothing()
    report = dict(env['audit'](),changed=changed,ground=ground,proxy_radii_cm=collision(items),
                  visual_count=len(items),blocking_count=sum(s[4] for s in desired.values()))
    if changed:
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
    (OUT/('place.json' if changed else 'place_repeat.json')).write_text(json.dumps(report,indent=2))
    return dict(actors=report['actors'],changed=len(changed),protected=report['protected'],
                radii=len(report['proxy_radii_cm']),stamp=report['map_sha256'])
