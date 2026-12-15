"""Apply explicitly listed, reviewed divisions on a copy of the current C1. No seed or bulk inference."""
import argparse
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from assembly import (BUILDINGS, C1_REVISION as WORK, check_registry, object_in, records,
                      read, reopen, require, save, sha, stamp, transform, write_new)
from pilot import (FILES, GEO, SCENE, SOURCE, TILE, WORK as ORIGINAL, changed, publish, registry_hash,
                   transfer)
from trial import signatures

ROSTER = 'registry/divisions.json'
DECISIONS = WORK.parent/'geography'
LIVE = ORIGINAL/'publish'


def files(folder):
    names = FILES + ((ROSTER,) if (folder/ROSTER).exists() else ())
    for name in names:
        require((folder/name).resolve()==folder/name, name)
    return {name:sha(folder/name) for name in names}


def scripts():
    return {n:sha(Path(__file__).with_name(n)) for n in ('assembly.py','pilot.py','divisions.py','division_check.py')}


def snapshot(folder, dest):
    entries = files(folder)
    for name in entries:
        (dest/name).parent.mkdir(exist_ok=True,parents=True)
        shutil.copyfile(folder/name, dest/name)
    require(files(dest)==entries, 'Source changed while copying')
    return entries


def unchanged_body(body, points, triangles):
    """Only plain, untouched seed geometry can be automatically retired. Never reconstruct a scene."""
    oid = body.parent['project_id']
    x,y,z=zip(*points)
    origin=Vector(((min(x)+max(x))/2,(min(y)+max(y))/2,min(z)))
    expected=[tuple(Vector([v-a for v,a in zip(p,origin)])) for p in points]
    seed_layers={'position','.corner_vert','.corner_edge','.edge_verts','sharp_face',
                 '.select_vert','.select_edge','.select_poly'}
    require(tuple(body.parent.location)==tuple(origin) and
            [tuple(v.co) for v in body.data.vertices]==expected and
            [tuple(f.vertices) for f in body.data.polygons]==triangles and
            not body.modifiers and not body.data.shape_keys and not body.data.animation_data and
            not body.data.has_custom_normals and not any(f.use_smooth for f in body.data.polygons) and
            set(body.data.attributes.keys())<=seed_layers and
            not body.data.uv_layers and not body.data.color_attributes and
            not body.hide_render and not body.hide_viewport and not body.hide_select and
            not body.rigid_body and not body.particle_systems and
            set(body.keys())=={'placement_id'} and not list(body.data.keys()) and
            body.name==body.data.name=='Body '+oid,
            'Edited body needs individual migration '+oid)


def migrate(path, baseline, roster, frozen):
    plan = read(path)
    oid = 'VGIN:'+path.stem
    require(plan['id']==oid and plan['source_sha256']==baseline and oid not in roster['parents'],
            'Wrong parent, stale transfer or already divided '+oid)
    evidence = plan['evidence']
    require(evidence and len(plan['children'])>=2, 'Missing evidence or too few children '+oid)
    root, = [o for o in bpy.context.scene.objects if o.get('project_id')==oid]
    old, = [o for o in root.children if o.get('placement_id')==oid+'/body']
    require(all(c==old or c.get('library_part') or c.get('window') for c in root.children),
            'Additional nonlibrary placements require review '+oid)
    unchanged_body(old,*frozen[oid])
    pos,yaw = transform(root)
    require(root['kind'] in BUILDINGS and not yaw and transform(old)==(pos,yaw) and
            len(old.material_slots)==1 and old.data.users==1 and not old.constraints and
            not old.animation_data and not old.vertex_groups, 'Edited body needs individual migration '+oid)
    group, = old.users_collection
    item = dict(retired=oid+'/body', evidence=evidence, source_sha256=baseline,
                decision_sha256=sha(path), children=[])
    for p in plan['children']:
        pid = p['id']
        require(re.fullmatch(re.escape(oid)+r'/C[0-9]{4,}',pid) and p['role'] and
                re.fullmatch(re.escape(oid)+r'/U[0-9]{4,}',p['unit']),pid)
        mesh = bpy.data.meshes.new('Body '+pid)
        points = [tuple(x-y for x,y in zip(v,pos,strict=True)) for v in p['vertices']]
        mesh.from_pydata(points, [], p['triangles'])
        mesh.update()
        require(len(mesh.polygons)==len(p['triangles']) and not mesh.validate(verbose=True),pid)
        mesh.materials.append(old.material_slots[0].material)
        part = object_in(group,pid,mesh)
        part.parent = root
        part['placement_id'] = part['division_id'] = pid
        part['role'] = p['role']
        part['unit'] = p['unit']
        item['children'].append(dict(id=pid,role=p['role'],unit=p['unit'],roof_m=p['roof_m']))
    bpy.data.objects.remove(old,do_unlink=True)
    roster['parents'][oid]=item


def part_hashes(data):
    result = {}
    for m in data['meshes']:
        for obj in m['objects']:
            for p in obj['parts']:
                a,b = p['start'],p['start']+p['count']
                result[p['id']]=stamp([[[m['vertices'][i] for i in tri] for tri in m['faces'][a:b]],
                                       m['slots'][a:b]])
    return result


def exercise(run, ready, oid, base, log):
    scratch = run/'scratch'
    snapshot(ready,scratch)
    reopen(scratch/SCENE,log)
    scene = bpy.context.scene
    root, = [o for o in scene.objects if o.get('project_id')==oid]
    children = [o for o in root.children if o.get('division_id')]
    high = max(children,key=lambda o:max(v.co.z for v in o.data.vertices))
    pid = high['placement_id']
    sibling = next(o for o in children if o!=high)
    guards = {}
    def rejected(name,fn,match):
        try:
            fn()
        except ValueError as exc:
            require(match in str(exc),str(exc))
            guards[name]=str(exc)
            return
        raise ValueError('Failed to reject '+name)
    def registry():
        check_registry(scratch,scene,TILE)
    high['placement_id'] = sibling['placement_id']
    rejected('duplicate',registry,'duplicate part')
    high['placement_id'] = pid
    high.parent = None
    rejected('detached',registry,'Detached')
    high.parent = root
    owner, = high.users_collection
    owner.objects.unlink(high)
    rejected('missing',registry,'Placement registry mismatch')
    owner.objects.link(high)
    registry()
    high.location.z+=0.2
    save(scratch/SCENE,log)
    rejected('broken_seam',lambda:transfer(scratch),'Open or inconsistent division shell')
    # Reopen the untouched staged copy. Raising an isolated high roof moves its own risers too.
    reopen(ready/SCENE,log)
    high, = [o for o in bpy.context.scene.objects if o.get('placement_id')==pid]
    top=max(v.co.z for v in high.data.vertices)
    high.name = 'Local roof edit'
    for v in high.data.vertices:
        if abs(v.co.z-top)<.0001:
            v.co.z+=.25
    high.data.update()
    save(scratch/SCENE,log)
    modified = transfer(scratch)
    require(changed(part_hashes(base),part_hashes(modified))==[pid], 'Unexpected child edit scope')
    require(changed(signatures(base),signatures(modified))==[oid], 'Unexpected parent edit scope')
    delta = publish(modified,run/'edit_publish')
    require(delta['objects']==[oid] and len(delta['meshes'])==1 and
            not delta['instances'] and not delta['materials'], delta)
    require(transfer(scratch)==modified,'Lost child edit')
    return dict(guards=guards,changed_child=pid,edit_sha256=stamp(modified))


def stage(run, ids):
    require(ids and all(i.isdecimal() for i in ids) and len(set(ids))==len(ids),ids)
    run.mkdir(parents=True,exist_ok=False)
    backup,ready = run/'backup',run/'ready'
    before = snapshot(SOURCE,backup)
    snapshot(backup,ready)
    old = transfer(ready)
    baseline = stamp(old)
    require(baseline==sha(LIVE/'current.json'),'Publish existing edits before dividing')
    write_new(backup/'current.json',old)
    geo = GEO/'final/tiles/T_C1.json'
    require(sha(geo)==old['inputs'][TILE], 'Missing original seed geometry for migration check')
    frozen = {obj['id']:(points,faces) for _,obj,points,faces in records(read(geo))}
    log = []
    scene = bpy.context.scene
    roster = read(ready/ROSTER) if ROSTER in before else dict(tile=TILE,identity_sha256=registry_hash(ready),parents={})
    for i in ids:
        path = DECISIONS/(i+'.json')
        decision = run/'decisions'/path.name
        decision.parent.mkdir(exist_ok=True)
        shutil.copyfile(path,decision)
        migrate(decision, baseline, roster, frozen)
    scene['division_sha256']=stamp(roster)
    if ROSTER in before:
        # Only an isolated staging copy is replaced. Never modify the original on stage.
        (ready/ROSTER).unlink()
    write_new(ready/ROSTER,roster)
    save(ready/SCENE,log)
    staged = files(ready)
    base = transfer(ready)
    require(stamp(transfer(ready))==stamp(base),'Unstable saved export')
    target = run/'publish'
    publish(old,target)
    delta = publish(base,target)
    wanted = sorted('VGIN:'+i for i in ids)
    require(delta['objects']==wanted and not delta['instances'] and not delta['materials'] and
            set(delta['meshes'])=={m['name'] for m in base['meshes'] if any(o['id'] in wanted for o in m['objects'])},delta)
    times = {p:p.stat().st_mtime_ns for p in target.rglob('*') if p.is_file()}
    require(not any(publish(transfer(ready),target).values()) and
            all(p.stat().st_mtime_ns==v for p,v in times.items()), 'Unnecessary writes')
    publish(base,run/'edit_publish')
    test = exercise(run,ready,'VGIN:'+ids[0],base,log)
    require(files(SOURCE)==files(backup)==before and files(ready)==staged,'Unexpected mutation')
    report = dict(before=before,files=staged,source_sha256=baseline,base_sha256=stamp(base),
                  scripts=scripts(),blender=bpy.app.version_string,delta=delta,log=log,**test)
    write_new(run/'report.json',report)
    print('Verified migration',run.name,wanted,test,stamp(base))


def replace_from(src,dest):
    require(dest.resolve()==dest and dest.is_relative_to(SOURCE),dest)
    with tempfile.NamedTemporaryFile(dir=dest.parent,delete=False) as temp:
        temp.write(src.read_bytes())
    os.replace(temp.name,dest)


def install(run, approval):
    ready,backup = run/'ready',run/'backup'
    report = read(run/'report.json')
    proof = read(run/'checked.json')
    require(sha(run/'checked.json')==approval and proof['report']==sha(run/'report.json') and
            report['scripts']==scripts(),'Stale review or approval')
    require(files(ready)==report['files'] and files(backup)==files(SOURCE)==report['before'] and
            sha(LIVE/'current.json')==report['source_sha256'],'Source changed since review')
    require(stamp(transfer(ready))==report['base_sha256'],'Staged scene changed')
    require(not (run/'installed.json').exists() and files(SOURCE)==report['before'],'Already installed or stale')
    for name in (ROSTER, SCENE):
        replace_from(ready/name,SOURCE/name)
    require(files(SOURCE)==report['files'],'Installation changed')
    data = transfer(SOURCE)
    require(stamp(data)==report['base_sha256'],'Unexpected installed transfer')
    delta=publish(data,LIVE)
    require(delta==report['delta'] and not any(publish(transfer(SOURCE),LIVE).values()),delta)
    write_new(run/'installed.json',dict(review=approval,files=files(SOURCE),transfer=sha(LIVE/'current.json'),delta=delta))
    print('Installed',run.name,delta,sha(LIVE/'current.json'))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('action',choices=('stage','install'))
    parser.add_argument('label')
    parser.add_argument('ids',nargs='*')
    parser.add_argument('--approved-sha')
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    run=WORK/'checks'/args.label
    require(args.label.isalnum() and run.resolve()==run and bpy.app.version[:2]==(5,2),run)
    if args.action=='stage':
        stage(run,args.ids)
    else:
        install(run,args.approved_sha)
