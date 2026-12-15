"""One portable scene and one immutable transfer per C3 owner. Run with Blender 5.2."""
import argparse
import math
import re
import shutil
import sys
from functools import lru_cache
from uuid import uuid4
from pathlib import Path
from time import perf_counter

import bpy

sys.path.insert(0,str(Path(__file__).resolve().parent))
from assembly import (AREAS, BUILDINGS, ROOT, center, read, records, require, save, seed, sha, stamp, write_new)
from c2 import Area, commit, files, name_token, neighbors, scripts
from c3_decisions import approved
from divisions import migrate
from audit import point_data
from pilot import atomic_file, publish, transfer as c1_transfer

BASE=ROOT/'Saved/phase4c/c3'
WORK=BASE/'blender'
DECISIONS=BASE/'divisions/approved'


def code_hashes():
    return dict(scripts(),**{f:sha(Path(__file__).with_name(f)) for f in ('c3.py','c3_decisions.py')})


def compare(data, tile, divided=()):
    """Compare every corner, partition and policy against its unchanged geographic owner."""
    index=point_data(data)
    worst=0
    seen=set()
    for m in tile['meshes']:
        for o in m['objects']:
            oid=o['id']
            mesh,obj,pts=index[oid]
            require(oid not in seen and obj['source_id']==oid,oid)
            require(all(mesh[k]==m[k] for k in ('kind','visible','collision')),oid)
            require(all(obj[k]==o[k] for k in ('origin_id','source_tile','source_mesh',
                                                'source_face_start','source_face_count')),oid)
            start,n=o['face_start'],o['face_count']
            seen.add(oid)
            if oid in divided:
                continue
            require(obj['count']==obj['source_count']==n and obj['source_start']==start,oid)
            original=(m['vertices'][j] for tri in m['faces'][start:start+n] for j in tri)
            error=max(math.dist(x,y) for x,y in zip(original,pts,strict=True))
            # One 4.465 km rail line and the 11 km global horizon exceed 2 km from the mesh origin.
            long_rail=(tile['tile'],m['kind'],oid)==('C316','rail','NTAD_NARN:391895:0')
            tolerance=.0005 if tile['tile']=='C399' else .00015 if long_rail else .0001
            require(error<tolerance,('Geographic transfer drift',tile['tile'],oid,error))
            worst=max(worst,error)
    require(seen==index.keys(),('Changed owner set',tile['tile']))
    return dict(ids=len(index),triangles=sum(len(m['faces']) for m in data['meshes']),
                max_error_mm=worst*1000,batches=len(data['meshes']))


def tag_name(tag):
    require(re.fullmatch(r'C3[0-9]{2}',tag),tag)
    x,y,_=center(tag)
    if tag=='C399':
        return tag+'_Global'
    return f"{tag}_{'W' if x<0 else 'E'}{abs(x)}_{'S' if y<0 else 'N'}{abs(y)}"


@lru_cache(None)
def domain(stage):
    path=BASE/'geo'/name_token(stage)/'manifest.json'
    manifest=read(path)
    require(manifest['source']=='geo_b4' and manifest['source_sha256']==sha(
        ROOT/'Saved/phase4c/builds/geo_b4/greybox/manifest.json'),'Stale geography')
    for area,field in [('c1','published_pilot_sha256'),('c2','published_ring_sha256')]:
        require(manifest[field]==sha(BASE.parent/area/'blender/publish/current.json'),field)
    return path,manifest


def stage_group(label,phase,tag,resume=False):
    begin=perf_counter()
    area=Area(tag,tag_name(tag))
    dest=WORK/'checks'/name_token(label)/tag
    folder=dest.with_name(tag+'.working')
    require(folder.resolve()==folder and dest.resolve()==dest and not area.folder.exists(),
            'Invalid or already installed '+tag)
    path,manifest=domain(phase)
    decision_root=DECISIONS if phase=='final' else WORK/'fixtures'/phase
    plan,pin={},None
    if phase=='final':
        plan,pin=approved(path,decision_root)
    elif (decision_root/'handoff.json').is_file():
        pin=sha(decision_root/'handoff.json')
        plan=read(decision_root/'handoff.json')['exports']
    src=path.parent/'tiles'/('T_'+tag+'.json')
    entry=manifest['tiles'][src.name]
    require(sha(src)==entry['sha256'] and entry['pivot']==list(center(tag)),src)
    if resume and dest.exists():
        prior=read(dest/'report.json')
        require(prior['source_sha256']==entry['sha256'] and prior['phase']==phase and
                prior['handoff_sha256']==pin and
                prior['scripts']==code_hashes() and prior['files']==files(dest/'ready',area.scene) and
                prior['transfer_sha256']==sha(dest/'publish/current.json'),'Stale stage '+tag)
        print('Retaining verified stage',tag,flush=True)
        return
    require(not dest.exists() and not (dest.parent/'manifest.json').exists(),'Existing stage '+tag)
    if resume and folder.exists():
        folder.rename(folder.with_name(tag+'.incomplete-'+uuid4().hex))
    reserved=neighbors(tag)
    tile=read(src)
    require(tile['tile']==tag and tile['bounds']==entry['bounds'],tag)
    for m in tile['meshes']:
        for o in m['objects']:
            oid=o['id']
            require(oid not in reserved and o['face_count'] and o['origin_id'] and
                    not any(bad in str(o).lower() for bad in ('overture','odbl','osm_')),oid)
            if m['kind'] in BUILDINGS|{'trees'}:
                require(o['origin_id']==oid,oid)
    folder.mkdir(parents=True,exist_ok=False)
    ready=folder/'ready'
    log=[]
    seed(src,ready/area.scene,log,ready)
    write_new(ready/'registry/placements.json',{tag:{}})
    source=dict(tile=tag,scene=area.scene,frame=tile['frame'],bounds=entry['bounds'],pivot=entry['pivot'],
                identity_sha256=stamp(read(ready/area.registry)),source_sha256=entry['sha256'],
                revision=manifest['revision'],upstream=manifest['source_sha256'],source=manifest['source'],
                blender=bpy.app.version_string,assembly_sha256=sha(Path(__file__).with_name('assembly.py')),
                estimates=manifest['estimates'],credits=manifest['sources'],
                screening='VGIN Q3 2026 parcels (CC0), USDOT National Address Database 20260930 '
                'via Overture address cache (public domain US), USGS 3DEP 2022 (public domain). '
                'Screening only. No OSM building geometry.')
    write_new(ready/'source.json',source)
    data=area.transfer(ready)
    stats=compare(data,tile)
    require(stats['ids']==entry['objects'] and stats['triangles']==entry['triangles'],tag)
    require(all(i['position']==entry['pivot'] and i['yaw']==0 for i in data['instances']),tag)
    reviewed={}
    if plan:
        require(all(re.fullmatch(r'VGIN:[0-9]+',k) for k in plan),'Invalid decision owner')
        frozen={o['id']:(pts,faces) for m,o,pts,faces in records(tile)
                if m['kind'] in BUILDINGS and o['id'] in plan}
        if frozen:
            roster=dict(tile=tag,identity_sha256=source['identity_sha256'],parents={})
            (folder/'decisions').mkdir()
            for oid in sorted(frozen):
                decision=folder/'decisions'/(oid[5:]+'.json')
                shutil.copyfile(decision_root/decision.name,decision)
                require(sha(decision)==plan[oid],oid)
                migrate(decision,entry['sha256'],roster,frozen)
                reviewed[oid]=plan[oid]
            bpy.context.scene['division_sha256']=stamp(roster)
            save(ready/area.scene,log)
            write_new(ready/'registry/divisions.json',roster)
            data=area.transfer(ready)
            stats=compare(data,tile,reviewed)
    require(not (folder/'publish').exists(),folder)
    publish(data,folder/'publish')
    report=dict(phase=phase,tile=tag,scene=area.scene,pivot=entry['pivot'],bounds=entry['bounds'],
                source_sha256=entry['sha256'],transfer_sha256=sha(folder/'publish/current.json'),
                files=files(ready,area.scene),log=log,decisions=reviewed,handoff_sha256=pin,scripts=code_hashes(),
                seconds=round(perf_counter()-begin,3),**stats)
    write_new(folder/'report.json',report)
    folder.rename(dest)
    print('Verified',tag,stats,report['seconds'],report['transfer_sha256'],flush=True)


def verify_stage(run,tag):
    area=Area(tag,tag_name(tag))
    group=run/tag
    report=read(group/'report.json')
    require(report['tile']==tag and files(group/'ready',area.scene)==report['files'],tag)
    doc=area.transfer(group/'ready')
    require(stamp(doc)==report['transfer_sha256']==sha(group/'publish/current.json'),tag)
    print('Reopened exact match',tag,report['transfer_sha256'],flush=True)


def regression(label):
    sandbox=WORK/'checks'/name_token(label)
    sandbox.mkdir(parents=True,exist_ok=False)
    verified={}
    for tile,name in [('C1','WilliamPilot'),('C2','WilliamRing')]:
        src=AREAS/name
        before=files(src,name+'.blend')
        dest=sandbox/tile
        for f in before:
            (dest/f).parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(src/f,dest/f)
        data=c1_transfer(dest) if tile=='C1' else Area(tile,name).transfer(dest)
        verified[tile]=stamp(data)
        current=BASE.parent/tile.lower()/'blender/publish/current.json'
        require(verified[tile]==sha(current) and files(src,name+'.blend')==before,tile)
        print(tile,verified[tile],flush=True)
    write_new(sandbox/'protected.json',verified)


def main():
    p=argparse.ArgumentParser()
    p.add_argument('action',choices=('stage','regression','reopen'))
    p.add_argument('--phase',default='final')
    p.add_argument('--label',required=True)
    p.add_argument('--groups',nargs='+')
    p.add_argument('--resume',action='store_true')
    args=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    require(bpy.app.version[:2]==(5,2),'Use Blender 5.2')
    if args.action=='regression':
        regression(args.label)
    elif args.action=='reopen':
        for tag in args.groups:
            verify_stage(WORK/'checks'/name_token(args.label),tag)
    else:
        for tag in args.groups:
            stage_group(args.label,args.phase,tag,args.resume)


if __name__=='__main__':
    main()
