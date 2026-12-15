"""William Pilot. Stage and verify a seed in Saved, install exclusively, then export Blender only."""
import argparse
import math
import os
from pathlib import Path
import shutil
import sys
import tempfile

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from assembly import (C1_SOURCE as SOURCE, C1_WORK as WORK, C1_REVISION, LIBRARY, ROOT, area_work, encode, extract,
                      read, reopen, require, save, seed, sha, stamp, write_new)
from audit import point_data
from trial import changed, signatures

SCENE = 'WilliamPilot.blend'
GEO = WORK.parent/'geo'
TILE = 'C1'
FILES = (SCENE, 'registry/C1.json', 'registry/placements.json', 'source.json')


def verify_inputs(phase):
    src = GEO/phase/'tiles/T_C1.json'
    manifest = read(src.parent.parent/'manifest.json')
    require(manifest['source']=='geo_b4' and manifest['bounds']==[-250,-250,250,250], manifest)
    require(manifest['source_sha256']==sha(ROOT/'Saved/phase4c/builds/geo_b4/greybox/manifest.json'),
            'C1 source differs from the frozen world')
    require(manifest['tiles'][src.name]['sha256']==sha(src), src)
    for m in read(src)['meshes']:
        for o in m['objects']:
            require(o['face_count'] and o['source_tile'] and o['source_mesh'] and
                    not any(k in str(o).lower() for k in ('overture','odbl','osm_')), o['id'])
    return src, manifest


def registry_hash(folder):
    return stamp(read(folder/'registry/C1.json'))


def check_surfaces(data):
    minima = {}
    for m in data['meshes']:
        if m['kind'] not in {'terrain','water','riverbed','road'}:
            continue
        for i,face in enumerate(m['faces']):
            a,b,c = (m['vertices'][j] for j in face)
            area = ((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]))/2
            require(area>0, ('Non-upward surface', m['name'],i,area))
            minima[m['kind']] = min(area,minima.get(m['kind'],math.inf))
    return minima


def transfer(folder):
    source = read(folder/'source.json')
    require(source['identity_sha256']==registry_hash(folder), 'Original ID registry changed')
    require(source['scene']==SCENE and source['tile']==TILE, source)
    before = sha(folder/SCENE)
    data = extract([folder/SCENE], LIBRARY, [], pilot_root=folder)
    require(data['inputs']=={TILE:source['source_sha256']} and not data['missing'], 'Incomplete pilot')
    check_surfaces(data)
    require(sha(folder/SCENE)==before, 'Scene changed during export')
    return data


def compare_source(data, src):
    index = point_data(data)
    error = 0
    seen = set()
    for m in read(src)['meshes']:
        for item in m['objects']:
            oid = item['id']
            batch, obj, points = index[oid]
            require(oid not in seen and batch['kind']==m['kind'] and batch['visible']==m['visible']
                    and batch['collision']==m['collision'] and obj['source_id']==oid, oid)
            for key in ('source_mesh','source_tile','source_face_start','source_face_count'):
                require(obj[key]==item[key], (oid,key))
            lo, n = item['face_start'], item['face_count']
            require(obj['source_start']==lo and obj['count']==obj['source_count']==n, oid)
            source = [m['vertices'][v] for face in m['faces'][lo:lo+n] for v in face]
            error = max(error,max(math.dist(a,b) for a,b in zip(source,points,strict=True)))
            seen.add(oid)
    require(len(seen)==len(index) and error<.0001, ('Incomplete or moved source geometry',error))
    return dict(ids=len(index), triangles=sum(len(m['faces']) for m in data['meshes']),
                max_error_mm=error*1000, batches=len(data['meshes']))


def dependencies(data):
    result = dict(objects={}, materials={k:stamp(v) for k,v in data['materials'].items()},
                  meshes={}, instances={}, transfer_sha256=stamp(data))
    per_id = signatures(data)
    for m in data['meshes']:
        name = m['name']
        result['meshes'][name] = dict(sha256=stamp(m), materials=m['materials'])
        for o in m['objects']:
            result['objects'][o['id']] = dict(mesh=name,start=o['start'],count=o['count'],sha256=per_id[o['id']],
                    parts=o['parts'],pivot=o['pivot'],tile=o['source_tile'],source=o['source_mesh'])
    for i in data['instances']:
        result['instances'][i['id']] = i
    return result


def output_path(path):
    require(path.resolve()==path and (area_work(path) or path.is_relative_to(C1_REVISION)), path)


def atomic_file(path, payload):
    output_path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as tmp:
        tmp.write(encode(payload).encode())
    os.replace(tmp.name,path)


def publish(data, folder):
    """Write immutable changed batches only. current.json is the last step and the importer entry point."""
    output_path(folder)
    current = folder/'current.json'
    index = folder/'index/dependencies.json'
    prior = {}
    if current.exists() or index.exists():
        prior = read(index)
        require(current.is_file() and sha(current)==prior['transfer_sha256'] and
                dependencies(read(current))==prior, 'Changed published transfer or dependency record')
    new = dependencies(data)
    delta = {kind:changed(prior.get(kind,{}),new[kind]) for kind in ('objects','materials','meshes','instances')}
    # A changed triangle count shifts later ranges in the same batch without changing those buildings.
    def relative(item):
        return dict(item,start=0,parts=[dict(p,start=p['start']-item['start']) for p in item['parts']])
    offsets = [oid for oid in delta['objects'] if oid in prior.get('objects',{}) and oid in new['objects']
               and relative(prior['objects'][oid])==relative(new['objects'][oid])]
    if offsets:
        delta['reindexed']=offsets
        delta['objects']=sorted(set(delta['objects'])-set(offsets))
    for m in data['meshes']:
        digest = new['meshes'][m['name']]['sha256']
        path = folder/'batches'/f'{digest}.json'
        if path.exists():
            require(sha(path)==digest, 'Edited generated batch '+m['name'])
        else:
            write_new(path,m)
    if new != prior:
        atomic_file(index,new)
        atomic_file(current,data)
    return delta


def stage(phase, label):
    from trial import protected
    before = protected()
    src, manifest = verify_inputs(phase)
    run = WORK/'checks'/label
    ready = run/'ready'
    require(not run.exists() and run.resolve()==run, run)
    report = dict(phase=phase, log=[], blender=bpy.app.version_string,
                  script=sha(Path(__file__)), assembly=sha(Path(__file__).with_name('assembly.py')),
                  source_sha256=sha(src), manifest_sha256=stamp(manifest))
    seed(src, ready/SCENE, report['log'], ready)
    write_new(ready/'registry/placements.json',{TILE:{}})
    write_new(ready/'source.json', dict(scene=SCENE,tile=TILE,identity_sha256=registry_hash(ready),
          source_sha256=sha(src),revision=manifest['revision'],upstream=manifest['source_sha256'],
          bounds=manifest['bounds'],frame=read(src)['frame'],source='geo_b4',blender=bpy.app.version_string,
          pilot_sha256=report['script'], assembly_sha256=report['assembly'],
          omitted_cap_guards=manifest.get('omitted_cap_guards',[]),
          credits='VGIN 2026 Q3 roads, Q4 footprints (CC0). USGS 3DEP 2022 (public domain), NHD 2004–2021 (presumed public domain). December 2026 cache. Retained project street edges. River depths, dimensions, approach transitions, fallback heights and canopy are estimates. See tools/phase4c/PIPELINE.md.'))
    report['files'] = {f:sha(ready/f) for f in FILES}
    copy = run/'scratch'
    shutil.copytree(ready,copy)
    base = transfer(copy)
    report['minimum_surface_area_xy_m2'] = check_surfaces(base)
    report.update(compare_source(base,src))
    repeated = transfer(copy)
    require(base==repeated, 'Unstable repeat after reopening')
    test_output = run/'mock_publish'
    publish(base,test_output)
    times = {p:p.stat().st_mtime_ns for p in test_output.rglob('*') if p.is_file()}
    require(not any(publish(repeated,test_output).values()) and all(p.stat().st_mtime_ns==t for p,t in times.items()),
            'Repeated publish wrote files')
    reopen(copy/SCENE, report['log'])
    target = min((o for o in bpy.context.scene.objects if o.get('kind')=='building'),
                 key=lambda o:(o.location.x-100)**2+(o.location.y-50)**2)
    oid = target['project_id']
    target.name = 'Edited roof test'
    mesh = target.children[0].data
    top = max(v.co.z for v in mesh.vertices)
    for v in mesh.vertices:
        if abs(v.co.z-top)<.0001:
            v.co.z += 1
    mesh.update()
    save(copy/SCENE,report['log'])
    modified = transfer(copy)
    require(changed(signatures(base),signatures(modified))==[oid], 'Unexpected edit scope')
    delta = publish(modified,test_output)
    require(delta['objects']==[oid] and len(delta['meshes'])==1 and
            not delta['instances'] and not delta['materials'], delta)
    report.update(changed_id=oid,delta=delta)
    previous = sha(copy/SCENE)
    try:
        seed(src,copy/'Renamed.blend',[],copy)
    except FileExistsError as exc:
        require('already registered' in str(exc) and sha(copy/SCENE)==previous, exc)
        report['refused_reseed'] = True
    else:
        raise RuntimeError('Duplicate seed')
    require(transfer(copy)==modified, 'Lost roof edit')
    require(protected()==before and sha(src)==report['source_sha256'] and
            all(sha(ready/f)==h for f,h in report['files'].items()), 'Source changed')
    report['protected_count']=len(before)
    report['protected_digest']=stamp(before)
    for name,data in [('base',base),('base_repeat',repeated),('changed',modified)]:
        write_new(run/'export'/f'{name}.json',data)
    report['base_sha256']=stamp(base)
    write_new(run/'report.json',report)
    print('Verified',label,report)


def install(label, approved_sha):
    """Install exactly the verified files, once. Never open an existing source for saving."""
    run = WORK/'checks'/label
    report = read(run/'report.json')
    require(report['phase']=='final' and report['refused_reseed'] and report['script']==sha(Path(__file__))
            and report['assembly']==sha(Path(__file__).with_name('assembly.py')), 'Stale verification')
    src, manifest = verify_inputs('final')
    require(approved_sha==sha(src)==report['source_sha256'] and stamp(manifest)==report['manifest_sha256'],
            'Approval does not match the final geography')
    ready = run/'ready'
    require(set(report['files'])==set(FILES) and all(sha(ready/f)==h for f,h in report['files'].items()),
            'Edited staging files')
    require(stamp(transfer(ready))==report['base_sha256'], 'Staged scene differs')
    require(SOURCE.resolve()==SOURCE and not SOURCE.exists() and not SOURCE.is_symlink(), SOURCE)
    for record in SOURCE.parent.glob('*/registry/C1.json'):
        raise FileExistsError('Tile C1 already installed at '+str(record.parent.parent))
    SOURCE.mkdir(parents=True, exist_ok=False)
    for rel in FILES:
        path = SOURCE/rel
        path.parent.mkdir(exist_ok=True)
        with (ready/rel).open('rb') as src_file, path.open('xb') as dst:
            shutil.copyfileobj(src_file,dst)
    result = transfer(SOURCE)
    require(stamp(result)==report['base_sha256'], 'Installation verification failed')
    print('Verified installation',SOURCE,report['base_sha256'])


def main():
    p = argparse.ArgumentParser()
    p.add_argument('action',choices=('dry','final','install','export'))
    p.add_argument('--label',default='trial')
    p.add_argument('--approved-sha')
    args=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    require(bpy.app.version[:2]==(5,2) and args.label.isalnum(), 'Use Blender 5.2 and an alphanumeric label')
    if args.action=='export':
        print('Changed dependencies',publish(transfer(SOURCE),WORK/'publish'))
    elif args.action=='install':
        install(args.label,args.approved_sha)
    else:
        stage(args.action,args.label)


if __name__=='__main__':
    main()
