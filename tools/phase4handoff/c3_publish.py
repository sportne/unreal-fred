"""C3 append-only installation and artist export. Use Blender 5.2 as documented in c3.md."""
import argparse
import os
import re
import shutil
import sys
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

import bpy

sys.path.insert(0,str(Path(__file__).resolve().parent))
from assembly import AREAS, BUILDINGS, read, reopen, require, save, seed, sha, stamp, write_new
from c3 import (Area, DECISIONS, WORK, atomic_file, code_hashes, commit, domain, files,
                name_token, tag_name)
from pilot import dependencies
from c3_decisions import approved

TAGS={f'C3{i:02}' for i in range(36)}|{'C399'}
REGISTRY=Path(__file__).with_name('c3_registry.json')


@contextmanager
def writer(out):
    """OS releases this exclusive lock even if the Blender process is killed."""
    require(out.resolve()==out and out.is_relative_to(WORK),out)
    out.mkdir(parents=True,exist_ok=True)
    path=out/'writer.lock'
    require(path.resolve()==path,path)
    with path.open('a+b') as handle:
        handle.seek(0)
        try:
            if os.name=='nt':
                import msvcrt
                msvcrt.locking(handle.fileno(),msvcrt.LK_NBLCK,1)
            else:
                import fcntl
                fcntl.flock(handle,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except OSError as err:
            raise RuntimeError('Another C3 publication is active') from err
        yield


def protected(reg):
    for tag,name in [('C1','WilliamPilot'),('C2','WilliamRing')]:
        pin=reg['protected'][tag]
        require(files(AREAS/name,name+'.blend')==pin['files'],'Protected source changed '+tag)
        current=WORK.parents[1]/tag.lower()/'blender/publish/current.json'
        if current.exists():
            require(sha(current)==pin['transfer_sha256'],'Protected transfer changed '+tag)


def exact(folder,inventory):
    paths=set(inventory)
    paths.update(str(p).replace('\\','/') for f in inventory for p in Path(f).parents if p!=Path('.'))
    actual=set()
    for p in folder.rglob('*'):
        require(p.resolve()==p,p)
        actual.add(p.relative_to(folder).as_posix())
    require(actual==paths and all(sha(folder/f)==h for f,h in inventory.items()),
            'Unexpected contents in '+str(folder))


def policy(data,tag,src):
    """Kind and source_collision have already been authenticated by check_registry."""
    owners=read(src/'registry'/(tag+'.json'))['ids']
    seen=set()
    require(len(data['instances'])==len(data['meshes']),'Unreviewed placements '+tag)
    for mesh in data['meshes']:
        kind=mesh['kind']
        require(mesh['objects'] and mesh['materials']==['M_WP_'+kind],'Unexpected batch '+mesh['name'])
        require(mesh['visible']==(kind!='barrier') and (kind!='barrier' or mesh['collision']),
                'Visibility or collision policy failed '+mesh['name'])
        for obj in mesh['objects']:
            oid=obj['id']
            require(oid not in seen and oid==obj['source_id'] and owners[oid]['kind']==kind and
                    mesh['collision']==obj['source_collision'],'Changed owner policy '+oid)
            seen.add(oid)
    require(seen==owners.keys(),'Missing owners '+tag)


def verified_copy(src,dest,digest):
    require(src.resolve()==src and dest.resolve()==dest and sha(src)==digest,src)
    dest.parent.mkdir(parents=True,exist_ok=True)
    tmp=dest.with_name('.'+dest.name+'.'+uuid4().hex)
    with src.open('rb') as reader,tmp.open('xb') as writer:
        shutil.copyfileobj(reader,writer)
    require(sha(tmp)==digest and not dest.exists(),dest)
    tmp.rename(dest)


def promote(src,dest,inventory,resume):
    """Expose only complete directories. Leave abandoned temporary data available for inspection."""
    require(dest.resolve()==dest,dest)
    if dest.exists():
        require(resume,'Different existing owner '+str(dest))
        exact(dest,inventory)
        return
    temp=dest.parent/'.install'/uuid4().hex
    for f,h in inventory.items():
        verified_copy(src/f,temp/f,h)
    exact(temp,inventory)
    require(not dest.exists(),dest)
    temp.rename(dest)
    if not any(temp.parent.iterdir()):
        temp.parent.rmdir()


def preflight(run,approval,trial):
    marker=run/'manifest.json'
    require(sha(marker)==approval,'Unapproved manifest')
    doc=read(marker)
    reg=read(REGISTRY)
    protected(reg)
    require(approval==reg['seed_manifest_sha256'] and reg['groups'].keys()==doc['groups'].keys()
            and all(reg[k]==doc[k] for k in ('phase','source_sha256','shared_sha256','checker_sha256',
                                              'handoff_sha256')),'Mismatched portable seed pins')
    phase=doc['phase']
    if not trial:
        require(phase=='final' and not doc['sample'] and doc['groups'].keys()==TAGS,'Incomplete run')
    path,geo=domain(phase)
    require(doc['source_sha256']==sha(path) and doc['shared_sha256']==sha(path.parent/'shared.json')
            and doc['checker_sha256']==sha(Path(__file__).with_name('c3_check.py')),'Source drift')
    decisions={}
    outputs={}
    for tag,g in doc['groups'].items():
        stage=run/tag
        require(reg['scripts']==g['scripts'] and all(g[k]==v for k,v in reg['groups'][tag].items()
                                                     if k!='index_sha256'),
                'Wrong seed record '+tag)
        exact(stage/'ready',g['files'])
        require(tag in TAGS and g['scene']==tag_name(tag)+'.blend' and g['tile']==tag and
                sha(stage/'report.json')==g['report_sha256'] and g['scripts']==code_hashes() and
                files(stage/'ready',g['scene'])==g['files'],tag)
        tile='T_'+tag+'.json'
        require(g['source_sha256']==geo['tiles'][tile]['sha256']==sha(path.parent/'tiles'/tile),tag)
        for oid,h in g['decisions'].items():
            filename=oid[5:]+'.json'
            require(re.fullmatch(r'VGIN:[0-9]+',oid) and sha(stage/'decisions'/filename)==h,oid)
            if not trial:
                require(sha(DECISIONS/filename)==h,oid)
            decisions[oid]=h
        src=stage/'publish'
        index=src/'index/dependencies.json'
        require(sha(src/'current.json')==g['transfer_sha256'],tag)
        dep=read(index)
        require(sha(index)==reg['groups'][tag]['index_sha256'] and
                dep['transfer_sha256']==g['transfer_sha256'],tag)
        outputs[tag]={'current.json':g['transfer_sha256'],'index/dependencies.json':sha(index)}
        for batch in dep['meshes'].values():
            h=batch['sha256']
            f='batches/'+h+'.json'
            require(sha(src/f)==h,f)
            outputs[tag][f]=h
        exact(src,outputs[tag])
    require((decisions,doc['handoff_sha256'])==approved(path,DECISIONS),'Decision set changed')
    return doc,outputs


def install(run,approval,trial=None,interrupt=False):
    art,out=(trial/'World',trial) if trial else (AREAS,WORK)
    live=out/'publish'
    pending=out/'install-pending.json'
    receipt=(trial or run)/'installed.json'
    request=dict(label=run.name,review=approval,publisher=sha(Path(__file__)),registry=sha(REGISTRY))
    resume=pending.exists()
    require(not resume or read(pending)==request,'Other install pending')
    require(not receipt.exists() or resume and read(receipt)==request,'Already installed')
    doc,outputs=preflight(run,approval,trial)
    reserved=set()
    for p in art.glob('*/registry/C*.json'):
        r=read(p)
        tag=r['tile']
        if tag in doc['groups']:
            require(resume and p==art/tag_name(tag)/'registry'/(tag+'.json'),'Existing owner '+tag)
        else:
            reserved.update(r['ids'])
    for tag,g in doc['groups'].items():
        ids=read(run/tag/'ready/registry'/(tag+'.json'))['ids']
        require(not reserved.intersection(ids),'Duplicate owner '+tag)
        reserved.update(ids)
        dest=art/tag_name(tag)
        if dest.exists():
            require(resume and files(dest,g['scene'])==g['files'],'Scene exists or changed '+tag)
    if not resume:
        require(not live.exists(),'Existing publish')
        atomic_file(pending,request)
    elif live.exists():
        require(all(p.name in TAGS|{'.install','manifest.json'} or
                    re.fullmatch(r'\.manifest\.json\.[0-9a-f]{32}',p.name) for p in live.iterdir()),
                'Unexpected publication during recovery')
    for tag,g in doc['groups'].items():
        promote(run/tag/'ready',art/tag_name(tag),g['files'],resume)
        if interrupt:
            return
        promote(run/tag/'publish',live/tag,outputs[tag],resume)
        require(files(art/tag_name(tag),g['scene'])==g['files'],tag)
    protected(read(REGISTRY))
    if not (live/'manifest.json').exists():
        verified_copy(run/'manifest.json',live/'manifest.json',approval)
    require(sha(live/'manifest.json')==approval,'Different live manifest')
    if not receipt.exists():
        write_new(receipt,request)
    pending.unlink()
    print('Installed',approval,flush=True)


def source_state(art,reg,tag):
    src=art/tag_name(tag)
    scene=tag_name(tag)+'.blend'
    state=files(src,scene)
    frozen=reg['groups'][tag]['files']
    require(state.keys()==frozen.keys() and all(h==frozen[f] for f,h in state.items() if f!=scene),
            'Unreviewed registry or source change '+tag)
    return state


POINTERS=('current.json','index/dependencies.json')


def pointers(doc,reg,tag):
    if doc is None:
        return None,None
    entry=doc['groups'][tag]
    return entry['transfer_sha256'],entry.get('index_sha256',reg['groups'][tag]['index_sha256'])


def rollback(out):
    """Undo only generated pointer switches. Never read, save or restore an artist scene."""
    live=out/'publish'
    marker=live/'manifest.json'
    pending=out/'export-pending.json'
    require(pending.is_file() and not (out/'install-pending.json').exists(),'No interrupted artist export')
    txn=read(pending)
    reg=read(REGISTRY)
    protected(reg)
    original=sha(marker) if marker.exists() else None
    require(original==txn['before'],'Manifest changed. If already committed, rerun the original export.')
    prior=read(marker) if original else None
    require('indexes' in txn and txn['changed'].keys()==txn['indexes'].keys() and
            set(txn['changed'])<=set(txn['tags'])<=TAGS,'Invalid or older pending export')
    require(re.fullmatch('[0-9a-f]{64}',txn['after']),'Invalid recovery ID')
    archive=out/'export-recovery'/(original or txn['after'])
    require(archive.resolve()==archive and live.resolve()==live,archive)
    restore=[]
    guards=[]
    for tag,new in txn['changed'].items():
        before,old_index=pointers(prior,reg,tag)
        new_index=txn['indexes'][tag]
        guard=live/tag/'index/pending.json'
        if guard.exists():
            require(guard.resolve()==guard and read(guard)==dict(before=before,after=new,
                    old_index=old_index,new_index=new_index),'Different pending batch '+tag)
            guards.append(guard)
        for f,h,target in zip(POINTERS,(before,old_index),(new,new_index)):
            dest=live/tag/f
            require(dest.resolve()==dest and (sha(dest) if dest.exists() else None) in (h,target),
                    'Unrecognized generated file '+str(dest))
            if prior:
                src=archive/tag/f
                require(src.resolve()==src and sha(src)==h,'Recovery copy changed '+tag)
                restore.append((src,dest,h))
        if prior:
            for batch in read(archive/tag/POINTERS[1])['meshes'].values():
                h=batch['sha256']
                require(sha(live/tag/'batches'/(h+'.json'))==h,'Prior batch changed '+tag)
    if prior:
        for src,dest,h in restore:
            if sha(dest)!=h:
                temp=dest.with_name('.restore-'+uuid4().hex)
                verified_copy(src,temp,h)
                os.replace(temp,dest)
        for guard in guards:
            guard.unlink()
        require(sha(marker)==original and all(sha(p)==h for _,p,h in restore),'Recovery failed')
    elif live.exists():
        # An interrupted first export has no old manifest or pointers. Retain it for inspection.
        require(all(p.name in txn['changed'] and p.is_dir() for p in live.iterdir()),
                'Unexpected initial publication contents')
        archive.mkdir(parents=True,exist_ok=True)
        live.rename(archive/('incomplete-'+uuid4().hex))
    pending.unlink()
    print('Generated transfer restored. Export the latest saved scenes for',txn['tags'],flush=True)


def export(art,out,tags,interrupt=False):
    """Validate the entire selection before mutating any transfer. The manifest switches last."""
    require(not (out/'install-pending.json').exists(),'Finish interrupted installation first')
    live=out/'publish'
    marker=live/'manifest.json'
    pending=out/'export-pending.json'
    reg=read(REGISTRY)
    protected(reg)
    original=sha(marker) if marker.exists() else None
    if original:
        doc=read(marker)
        require((original==reg['seed_manifest_sha256'] or
                 doc.get('seed_manifest_sha256')==reg['seed_manifest_sha256']) and
                doc['source_sha256']==reg['source_sha256'] and doc['groups'].keys()==TAGS,
                'Unexpected publication provenance')
    else:
        doc={k:reg[k] for k in ('phase','source_sha256','checker_sha256','handoff_sha256','shared_sha256')}
        doc.update(groups={},sample=False)
    chosen=sorted(tags or TAGS)
    require(chosen and set(chosen)<=TAGS and len(set(chosen))==len(chosen),'Invalid selection')
    require(original or set(chosen)==TAGS,'First export from a clean checkout needs all areas')
    txn=read(pending) if pending.exists() else None
    if txn:
        require(chosen==txn['tags'] and original in (txn['before'],txn['after']),
                'Resume the same interrupted export')
        if original==txn['after']:
            for tag,h in txn['changed'].items():
                require(sha(live/tag/'current.json')==h,'Changed publication '+tag)
            pending.unlink()
            txn=None
    deltas={}
    changed={}
    states={}
    with TemporaryDirectory(dir=out) as tmp:
        for tag in chosen:
            area=Area(tag,tag_name(tag))
            src=art/tag_name(tag)
            source=read(src/'source.json')
            state=states[tag]=source_state(art,reg,tag)
            data=area.transfer(src)
            policy(data,tag,src)
            digest=stamp(data)
            folder=live/tag
            prior=doc['groups'].get(tag)
            pin=reg['groups'][tag]
            if prior:
                require(prior['source_sha256']==pin['source_sha256'] and prior['decisions']==pin['decisions']
                        and prior['report_sha256']==pin['report_sha256'],'Changed seed evidence '+tag)
            resuming=txn and tag in txn['changed']
            if not resuming:
                require(not (folder/'index/pending.json').exists(),'Unexplained interrupted batch '+tag)
                if prior:
                    require(sha(folder/'current.json')==prior['transfer_sha256'] and
                            sha(folder/'index/dependencies.json')==
                            prior.get('index_sha256',pin['index_sha256']),'Unknown publication '+tag)
                    for batch in read(folder/'index/dependencies.json')['meshes'].values():
                        h=batch['sha256']
                        require(sha(folder/'batches'/(h+'.json'))==h,'Changed batch '+tag)
                else:
                    require(not folder.exists(),'Unexpected initial publication '+tag)
            deltas[tag]={}
            if not prior or digest!=prior['transfer_sha256'] or state!=prior['files']:
                if not prior or digest!=prior['transfer_sha256']:
                    write_new(Path(tmp)/(tag+'.json'),data)
                    changed[tag]=digest
                entry=dict(prior or pin)
                entry.update(tile=tag,files=state,scene=area.scene,phase=doc['phase'],
                    pivot=source['pivot'],bounds=source['bounds'],source_sha256=source['source_sha256'],
                    transfer_sha256=digest,batches=len(data['meshes']),artist_export=True,
                    scripts=reg['scripts'],seed_transfer_sha256=pin['transfer_sha256'],
                    index_sha256=stamp(dependencies(data)),triangles=sum(len(m['faces']) for m in data['meshes']),
                    ids=sum(len(m['objects']) for m in data['meshes']))
                doc['groups'][tag]=entry
                doc.pop('seams',None)
                doc.update(artist_export=True,seed_manifest_sha256=reg['seed_manifest_sha256'],
                           publisher_sha256=sha(Path(__file__)))
        protected(reg)
        for tag,state in states.items():
            require(source_state(art,reg,tag)==state,'Artist source changed '+tag)
        require((sha(marker) if marker.exists() else None)==original,'Concurrent publication')
        if original and doc==read(marker):
            require(not txn,'Resume with the original saved scenes')
            print('Unchanged',chosen,flush=True)
            return deltas
        request=dict(tags=chosen,before=original,after=stamp(doc),changed=changed,
                     indexes={tag:doc['groups'][tag]['index_sha256'] for tag in changed})
        if txn:
            require(txn==request,'Saved scenes changed. Run rollback, then export the latest scenes.')
        else:
            if original:
                prior=read(marker)
                for tag in changed:
                    for f,h in zip(POINTERS,pointers(prior,reg,tag)):
                        backup=out/'export-recovery'/original/tag/f
                        if backup.exists():
                            require(backup.resolve()==backup and sha(backup)==h,'Changed recovery file '+tag)
                        else:
                            verified_copy(live/tag/f,backup,h)
            atomic_file(pending,request)
        for tag,h in changed.items():
            folder=live/tag
            data=read(Path(tmp)/(tag+'.json'))
            require(stamp(data)==h and (sha(marker) if marker.exists() else None)==original,
                    'Publication changed before commit')
            deltas[tag]=commit(data,folder)
            require(sha(folder/'current.json')==h and
                    sha(folder/'index/dependencies.json')==doc['groups'][tag]['index_sha256'],tag)
            if interrupt:
                return deltas
        require((sha(marker) if marker.exists() else None)==original,'Concurrent publication')
        atomic_file(marker,doc)
        pending.unlink()
    return deltas


def rehearse(run,approval):
    trial=WORK/'guards'/(run.name+'_'+uuid4().hex[:8])
    trial.mkdir(parents=True)
    print('Trial',trial,flush=True)
    try:
        with writer(WORK):
            raise ValueError('Concurrent writer admitted')
    except RuntimeError as err:
        require('Another C3 publication' in str(err),err)
    install(run,approval,trial,interrupt=True)
    require((trial/'install-pending.json').exists() and not (trial/'publish/manifest.json').exists(),trial)
    art=trial/'World'
    first=art/tag_name('C300')
    extra=first/'extra.txt'
    extra.write_text('unexpected file',encoding='utf8')
    try:
        promote(run/'C300/ready',first,read(REGISTRY)['groups']['C300']['files'],True)
        raise RuntimeError('Resume accepted unexpected file')
    except ValueError as err:
        require('Unexpected contents' in str(err),err)
    extra.rename(trial/extra.name)
    install(run,approval,trial)
    root=trial/'publish'
    marker=root/'manifest.json'
    reg=read(REGISTRY)
    require(not any(export(art,trial,['C307'])['C307'].values()) and sha(marker)==approval,
            'Changed C307 baseline')
    tag='C314'
    scene=art/tag_name(tag)/(tag_name(tag)+'.blend')
    reopen(scene,[])
    pid='VGIN:2307480/C0002'
    child=next(o for o in bpy.context.scene.objects if o.get('placement_id')==pid)
    oid=child.parent['project_id']
    child.name='Raised central roof'
    mesh=child.data
    top=max(v.co.z for v in mesh.vertices)
    for v in mesh.vertices:
        if abs(v.co.z-top)<.0001:
            v.co.z+=.25
    mesh.update()
    save(scene,[])
    pin=sha(scene)
    geo=domain('final')[0].parent
    try:
        seed(geo/'tiles'/'T_C314.json',scene.parent/'Renamed.blend',[],scene.parent)
    except FileExistsError as err:
        require('already registered' in str(err) and pin==sha(scene),err)
    else:
        raise ValueError('Reseed guard failed')
    barrier=art/tag_name('C399')/(tag_name('C399')+'.blend')
    reopen(barrier,[])
    guard=next(o for o in bpy.context.scene.objects if o.get('kind')=='barrier')
    invalid=guard['project_id']
    guard['collision']=False
    save(barrier,[])
    try:
        export(art,trial,[tag,'C399'])
        raise RuntimeError('Accepted nonblocking barrier')
    except ValueError as err:
        require('Visibility or collision policy failed' in str(err),err)
    require(sha(marker)==approval and not (trial/'export-pending.json').exists(),'Premature commit')
    for t in [tag,'C399']:
        require(sha(root/t/'current.json')==reg['groups'][t]['transfer_sha256'],t)
    barrier.rename(trial/'refused.blend')
    verified_copy(run/'C399/ready'/barrier.name,barrier,reg['groups']['C399']['files'][barrier.name])
    delta=export(art,trial,[tag],interrupt=True)[tag]
    require(delta['objects']==[oid] and len(delta['meshes'])==1 and
            not delta['instances'] and not delta['materials'],delta)
    require(sha(marker)==approval and (trial/'export-pending.json').exists(),trial)
    export(art,trial,[tag])
    require(not (trial/'export-pending.json').exists(),'Unresolved publication')
    edited=sha(marker)
    require(edited!=approval and read(marker)['seed_manifest_sha256']==approval,trial)
    require(not any(export(art,trial,[tag])[tag].values()) and sha(marker)==edited,'Unstable repeat')
    protected(reg)
    write_new(trial/'tests.json',dict(delta=delta,refused_reseed=True,resumed_install=True,
              concurrent_writer_refused=True,refused_extra=True,resumed_export=True,changed_child=pid,
              refused_nonblocking_barrier=invalid,manifest_sha256=edited,repeat=True,
              changed_sha256=sha(root/tag/'current.json'),baseline_C307=sha(root/'C307/current.json')))
    print('Tests passed',pid,edited,flush=True)


def main():
    p=argparse.ArgumentParser()
    p.add_argument('action',choices=('install','export','rollback','rehearse'))
    p.add_argument('--label')
    p.add_argument('--approved-sha')
    p.add_argument('--groups',nargs='+')
    args=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    require(bpy.app.version[:2]==(5,2),'Use Blender 5.2')
    with writer(WORK):
        if args.action=='rollback':
            rollback(WORK)
        elif args.action=='export':
            export(AREAS,WORK,args.groups)
        else:
            run=WORK/'checks'/name_token(args.label)
            (install if args.action=='install' else rehearse)(run,args.approved_sha)


if __name__=='__main__':
    main()
