"""4C2+ geographic batches. Private rehearsals and additive installation. Never seed into Art."""
import argparse
import re
import shutil
import sys
from pathlib import Path

import bpy

sys.path.insert(0,str(Path(__file__).resolve().parent))
from assembly import (AREAS, AREA_ID, BUILDINGS, C1_SOURCE, C1_WORK, LIBRARY, ROOT, extract,
                      read, records, reopen, require, save, seed, sha, stamp, write_new)
from divisions import migrate
from pilot import (atomic_file, changed, check_surfaces, compare_source, dependencies, publish, signatures,
                   transfer as pilot_transfer)


def name_token(s):
    require(re.fullmatch('[A-Za-z][A-Za-z0-9_]{0,48}',s),s)
    return s


def scripts():
    return {f:sha(Path(__file__).with_name(f)) for f in
            ('c2.py','c2_check.py','assembly.py','pilot.py','divisions.py','division_check.py','trial.py','audit.py')}


def files(folder, scene):
    names=[scene,'source.json','registry/placements.json']
    names+=['registry/'+read(folder/'source.json')['tile']+'.json']
    if (folder/'registry/divisions.json').exists():
        names.append('registry/divisions.json')
    for f in names:
        require((folder/f).resolve()==folder/f,f)
    return {f:sha(folder/f) for f in names}


def neighbors(area):
    """Read existing area owners even if a directory or scene has been renamed."""
    owned={}
    for path in sorted(AREAS.glob('*/registry/C*.json')):
        record=read(path)
        tile=record['tile']
        require(path.name==tile+'.json' and re.fullmatch(AREA_ID,tile),path)
        require(tile!=area,'Area already registered '+tile)
        for oid in record['ids']:
            require(oid not in owned,'Duplicate ownership '+oid)
            owned[oid]=tile
    return owned


def commit(data,folder):
    """Resume a known interrupted index switch. Refuse unexplained edits to generated files."""
    marker=folder/'index/pending.json'
    index=folder/'index/dependencies.json'
    current=folder/'current.json'
    if marker.exists():
        txn=read(marker)
        saved=sha(current) if current.exists() else None
        index_sha=sha(index) if index.exists() else None
        require(saved in (txn['before'],txn['after']) and index_sha in (txn['old_index'],txn['new_index']),
                'Publication changed during recovery')
        if saved==txn['before'] and index_sha==txn['new_index']:
            if saved:
                old=dependencies(read(current))
                require(stamp(old)==txn['old_index'],'Unknown prior index')
                atomic_file(index,old)
            else:
                require(stamp(data)==txn['after'],'Finish interrupted initial export from its original scene')
                atomic_file(current,data)
        marker.unlink()
    before=sha(current) if current.exists() else None
    after=stamp(data)
    if before!=after:
        require(index.exists()==current.exists(),'Missing published index or transfer')
        if before:
            require(dependencies(read(current))==read(index),'Unexpected changes to prior transfer')
        atomic_file(marker,dict(before=before,after=after,old_index=sha(index) if before else None,
                                new_index=stamp(dependencies(data))))
    delta=publish(data,folder)
    if before!=after:
        marker.unlink()
    return delta


def check_pilot():
    before=files(C1_SOURCE,'WilliamPilot.blend')
    digest=stamp(pilot_transfer(C1_SOURCE))
    require(digest==sha(C1_WORK/'publish/current.json') and files(C1_SOURCE,'WilliamPilot.blend')==before,
            'Publish or resolve existing pilot changes first')
    return digest


class Area:
    def __init__(self,tile,name):
        require(re.fullmatch(AREA_ID,tile) and tile!='C1',tile)
        self.tile=tile
        self.folder=AREAS/name_token(name)
        self.scene=name+'.blend'
        self.registry='registry/'+tile+'.json'
        self.work=ROOT/'Saved/phase4c'/tile.lower()/'blender'
        require(self.work.resolve()==self.work and self.folder.resolve()==self.folder,self.folder)

    def run(self,label):
        path=self.work/'checks'/name_token(label)
        require(path.resolve()==path,path)
        return path

    def inputs(self,phase):
        path=self.work.parent/'geo'/phase/'tiles'/('T_'+self.tile+'.json')
        manifest=read(path.parent.parent/'manifest.json')
        require(manifest['source']=='geo_b4' and manifest['source_sha256']==sha(
            ROOT/'Saved/phase4c/builds/geo_b4/greybox/manifest.json'), 'Different geography build')
        require(manifest['pilot_sha256']==read(C1_SOURCE/'source.json')['source_sha256'],'Pilot pin changed')
        if self.tile=='C2':
            require(manifest['bounds']==[-500,-500,500,500] and
                    manifest['exclude']==[-250,-250,250,250],'Wrong ring')
        require(manifest['tiles'][path.name]['sha256']==sha(path),path)
        tile=read(path)
        require(tile['tile']==self.tile,path)
        owners=neighbors(self.tile)
        for m in tile['meshes']:
            for o in m['objects']:
                oid=o['id']
                require(oid not in owners,'Previously owned '+oid)
                if m['kind'] in BUILDINGS|{'trees'}:
                    require(o.get('origin_id',oid)==oid,'Whole-object ownership required '+oid)
                require(o['face_count'] and o['source_tile'] and o['source_mesh'] and
                        not any(k in str(o).lower() for k in ('overture','odbl','osm_')),oid)
                if m['kind'] in BUILDINGS:
                    require(bool(m['collision'])==(o['zone']=='play'),oid)
        return path,manifest

    def transfer(self,folder):
        source=read(folder/'source.json')
        require(source['tile']==self.tile and source['scene']==self.scene and
                source['identity_sha256']==stamp(read(folder/self.registry)), 'Source identity mismatch')
        before=files(folder,self.scene)
        data=extract([folder/self.scene],LIBRARY,[],pilot_root=folder)
        require(data['inputs']=={self.tile:source['source_sha256']} and not data['missing'],'Incomplete transfer')
        check_surfaces(data)
        require(files(folder,self.scene)==before,'Source changed during export')
        return data

    def stage(self,phase,label):
        require(not self.folder.exists(), 'An artist source already exists')
        path,manifest=self.inputs(phase)
        run=self.run(label)
        run.mkdir(parents=True,exist_ok=False)
        ready=run/'ready'
        log=[]
        seed(path,ready/self.scene,log,ready)
        write_new(ready/'registry/placements.json',{self.tile:{}})
        source=dict(scene=self.scene,tile=self.tile,identity_sha256=stamp(read(ready/self.registry)),
                    source_sha256=sha(path),revision=manifest['revision'],upstream=manifest['source_sha256'],
                    bounds=manifest['bounds'],exclude=manifest['exclude'],frame=read(path)['frame'],
                    source=manifest['source'],blender=bpy.app.version_string,
                    credits=manifest['sources'],estimates=manifest['estimates'],
                    pilot_sha256=manifest['pilot_sha256'],assembly_sha256=sha(Path(__file__).with_name('assembly.py')))
        write_new(ready/'source.json',source)
        base=self.transfer(ready)
        stats=compare_source(base,path)
        require(all(i['position']==[0,0,0] and i['yaw']==0 for i in base['instances']), 'Batch origin')
        report=dict(phase=phase,source_sha256=sha(path),manifest_sha256=stamp(manifest),log=log,
                    registry=self.registry,stats=stats)
        self.verify(run,base,report,path)

    def divide(self,label,origin,screen,ids):
        """Finish a fresh area on a copy of the same verified seed. No inference or reseeding."""
        require(ids and len(ids)==len(set(ids)) and all(i.isdecimal() for i in ids),ids)
        path,manifest=self.inputs('final')
        raw=self.run(origin)
        run=self.run(label)
        ready=run/'ready'
        prior=read(raw/'report.json')
        require(prior['phase']=='final' and prior['source_sha256']==sha(path) and
                prior['manifest_sha256']==stamp(manifest) and
                prior['files']==files(raw/'ready',self.scene) and
                'registry/divisions.json' not in prior['files'],'Changed or unsuitable seed')
        run.mkdir(parents=True,exist_ok=False)
        shutil.copytree(raw/'ready',ready)
        base=self.transfer(ready)
        base_sha=stamp(base)
        require(base_sha==prior['base_sha256']==sha(raw/'publish/current.json'),'Seed transfer changed')
        reviewed=self.run(screen)/'publish/current.json'
        review_sha=sha(reviewed)
        require(review_sha==read(self.run(screen)/'report.json')['base_sha256'],'Review snapshot changed')
        review=read(reviewed)
        def details(data):
            return {o['id']:{k:v for k,v in o.items() if k not in ('start','parts')}
                    for m in data['meshes'] for o in m['objects']}
        geo_a,geo_b=signatures(review),signatures(base)
        meta_a,meta_b=details(review),details(base)
        frozen={o['id']:(pts,faces) for m,o,pts,faces in records(read(path)) if m['kind'] in BUILDINGS}
        roster=dict(tile=self.tile,identity_sha256=stamp(read(ready/self.registry)),parents={})
        (run/'decisions').mkdir()
        for number in ids:
            oid='VGIN:'+number
            plan=run/'decisions'/(number+'.json')
            shutil.copyfile(self.work.parent/'revision/geography'/plan.name,plan)
            pin=read(plan)['source_sha256']
            if pin!=base_sha:
                require(pin==review_sha and geo_a[oid]==geo_b[oid] and meta_a[oid]==meta_b[oid],
                        'Review target changed. Recheck against the final base '+oid)
            migrate(plan,pin,roster,frozen)
        bpy.context.scene['division_sha256']=stamp(roster)
        write_new(ready/'registry/divisions.json',roster)
        log=[]
        save(ready/self.scene,log)
        data=self.transfer(ready)
        require(changed(geo_b,signatures(data))==sorted(roster['parents']) and
                data['materials']==base['materials'] and data['instances']==base['instances'],
                'Out-of-scope change')
        stats=dict(ids=len(geo_b),triangles=sum(len(m['faces']) for m in data['meshes']),
                   batches=len(data['meshes']),parents=len(ids),
                   sections=sum(len(p['children']) for p in roster['parents'].values()))
        report=dict(phase='final',source_sha256=sha(path),manifest_sha256=stamp(manifest),log=log,
                    registry=self.registry,stats=stats,origin=origin,original_transfer=base_sha,
                    screen=screen,review_sha256=review_sha)
        self.verify(run,data,report,path)

    def install(self,label,approval):
        run=self.run(label)
        ready=run/'ready'
        report=read(run/'report.json')
        require(approval==sha(run/'checked.json') and read(run/'checked.json')['report']==sha(run/'report.json')
                and report['phase']=='final' and report['scripts']==scripts(), 'Stale approval')
        path,manifest=self.inputs('final')
        require(report['source_sha256']==sha(path) and report['manifest_sha256']==stamp(manifest)
                and report['pilot_transfer']==check_pilot() and report['files']==files(ready,self.scene),
                'Changed geography, neighbor or artist files')
        require(report['base_sha256']==stamp(self.transfer(ready))==sha(run/'publish/current.json'),
                'Staged export changed')
        require(not self.folder.exists() and not self.folder.is_symlink() and
                not (self.work/'publish').exists(),'Existing area or publish')
        # Install only reviewed bytes, ignoring any unrelated Blender backup or temp files.
        self.folder.mkdir(exist_ok=False)
        for f in report['files']:
            dest=self.folder/f
            dest.parent.mkdir(exist_ok=True)
            with (ready/f).open('rb') as src,dest.open('xb') as dst:
                shutil.copyfileobj(src,dst)
        require(files(self.folder,self.scene)==report['files'],'Installation failed')
        data=self.transfer(self.folder)
        require(stamp(data)==report['base_sha256'],'Installed scene differs')
        commit(data,self.work/'publish')
        require(not any(commit(self.transfer(self.folder),self.work/'publish').values()),'Repeat changed')
        write_new(run/'installed.json',dict(review=approval,files=report['files'],transfer=stamp(data)))
        print('Installed',self.tile,stamp(data))

    def verify(self,run,base,report,path):
        ready=run/'ready'
        report.update(files=files(ready,self.scene),scripts=scripts(),base_sha256=stamp(base))
        target=run/'publish'
        commit(base,target)
        times={p:p.stat().st_mtime_ns for p in target.rglob('*') if p.is_file()}
        repeated=self.transfer(ready)
        require(repeated==base and not any(commit(repeated,target).values()) and
                all(p.stat().st_mtime_ns==t for p,t in times.items()),'Unstable repeat or changed files')
        report['unchanged_repeat']=True
        report['pilot_transfer']=check_pilot()
        prior=read(C1_WORK/'publish/current.json')['materials']
        require(all(prior.get(k,v)==v for k,v in base['materials'].items()),'Conflicting shared finishes')
        owners=neighbors(self.tile)
        current={o['id'] for m in base['meshes'] for o in m['objects']}
        require(not current.intersection(owners),'Duplicate area object')
        report['neighbor_ids']=len(owners)
        report['minimum_area_xy_m2']=check_surfaces(base)
        # Keep edited data separate from the verified scene. Exercise a real shape edit.
        scratch=run/'scratch'
        shutil.copytree(ready,scratch)
        reopen(scratch/self.scene,report['log'])
        root=min((o for o in bpy.context.scene.objects if o.get('kind')=='building' and
                  o.get('collision') and len(o.children)==1),key=lambda o:o['project_id'])
        oid=root['project_id']
        root.name='Local roof edit'
        mesh=root.children[0].data
        top=max(v.co.z for v in mesh.vertices)
        for v in mesh.vertices:
            if abs(v.co.z-top)<.0001:
                v.co.z+=.25
        mesh.update()
        save(scratch/self.scene,report['log'])
        prior_sha=sha(scratch/self.scene)
        try:
            seed(path,scratch/'Renamed.blend',[],scratch)
        except FileExistsError as exc:
            require('already registered' in str(exc) and prior_sha==sha(scratch/self.scene),exc)
        else:
            raise RuntimeError('Allowed reseed of edited assembly')
        edit=self.transfer(scratch)
        require(changed(signatures(base),signatures(edit))==[oid],'Edited unrelated IDs')
        dest=run/'edit_publish'
        shutil.copytree(target,dest)
        old_index=read(dest/'index/dependencies.json')
        # Simulate interruption between replacing the index and the transfer. No live files touched.
        new_index=dependencies(edit)
        atomic_file(dest/'index/pending.json',dict(before=stamp(base),after=stamp(edit),
                    old_index=stamp(old_index),new_index=stamp(new_index)))
        atomic_file(dest/'index/dependencies.json',new_index)
        delta=commit(edit,dest)
        require(delta['objects']==[oid] and len(delta['meshes'])==1 and
                not delta['materials'] and not delta['instances'] and sha(dest/'current.json')==stamp(edit)
                and read(dest/'index/dependencies.json')==new_index,'Unrelated dependency or recovery failure')
        report.update(edit_sha256=stamp(edit),changed_id=oid,delta=delta,refused_reseed=True,
                      interrupted_publish_recovered=True)
        require(files(ready,self.scene)==report['files'] and sha(path)==report['source_sha256'],
                'Inputs changed while testing')
        write_new(run/'report.json',report)
        print('Staged',run.name,report['stats'],report['base_sha256'])


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('action',choices=('whole','dry','trial1','final','divide','install','export'))
    parser.add_argument('--area',default='C2')
    parser.add_argument('--name',default='WilliamRing')
    parser.add_argument('--label',default='Trial')
    parser.add_argument('--origin',default='Base1')
    parser.add_argument('--screen',default='Whole1')
    parser.add_argument('--ids',nargs='+')
    parser.add_argument('--approved-sha')
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    require(bpy.app.version[:2]==(5,2),'Use Blender 5.2')
    area=Area(args.area,args.name)
    if args.action=='export':
        print(commit(area.transfer(area.folder),area.work/'publish'))
    elif args.action=='divide':
        area.divide(args.label,args.origin,args.screen,args.ids)
    elif args.action=='install':
        area.install(args.label,args.approved_sha)
    else:
        area.stage(args.action,args.label)


if __name__=='__main__':
    main()
