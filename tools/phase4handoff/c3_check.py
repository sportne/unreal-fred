"""Independent C3 audit. Compare every exported corner and verify both ends of expected joins."""
import argparse
import json
import re
from collections import defaultdict
from pathlib import Path
from uuid import uuid4

from division_check import ROOT, check, check_parent, read, sha, np
from c3_decisions import approved

BASE=ROOT/'Saved/phase4c/c3'
GROUND={'terrain','terrain_far','road','rail','riverbed'}
HORIZONTAL=GROUND|{'water'}


def emit(path,doc):
    if path.exists():
        check(read(path)==doc,'Recorded manifest differs. Use a fresh label.')
        return
    temp=path.with_suffix('.'+uuid4().hex+'.tmp')
    with temp.open('x',encoding='utf-8') as f:
        json.dump(doc,f,indent=1,sort_keys=True,allow_nan=False)
    temp.rename(path)


def planar_id(xyz):
    # Match independent XY millimetre grid keys, never the measured elevation.
    q=np.rint(xyz[...,:2]*1000).astype(np.int64)
    return q[...,0]*20000000+q[...,1]


class Joins:
    def __init__(self,path,tags):
        self.expected=defaultdict(dict)
        self.observed=defaultdict(dict)
        self.pairs={}
        for row in read(path):
            pair=tuple(row['groups'])
            if not set(pair)<=tags:continue
            check(pair not in self.pairs and len(pair)==2 and row['edges'],pair)
            self.pairs[pair]=[]
            edges=np.asarray(row['edges'],float)
            for (a,b),edge in zip(planar_id(edges),edges):
                key=min(a,b),max(a,b)
                check(a!=b,key)
                self.pairs[pair].append(key)
                for tag in pair:
                    check(key not in self.expected[tag],(tag,key))
                    self.expected[tag][key]=edge if a<b else edge[::-1]
        self.endpoints={t:np.unique(list(d)) for t,d in self.expected.items()}

    def inspect(self,tag,batch,ue,faces):
        if tag not in self.endpoints or batch['kind'] not in GROUND:return
        ids=planar_id(ue)
        use=np.isin(ids,self.endpoints[tag])
        valid=np.ones(len(faces),bool)
        for o in batch['objects']:
            end=o['start']+o['count']
            valid[end-o.get('elevated_faces_at_end',0):end]=False
        near=faces[valid & (use[faces].sum(axis=1)>=2)]
        for a,b,c in near:
            for i,j in ((a,b),(b,c),(c,a)):
                x,y=ids[i],ids[j]
                key=min(x,y),max(x,y)
                if key not in self.expected[tag]:continue
                check(key not in self.observed[tag],('duplicate shared edge',tag,key))
                edge=ue[[i,j]] if x<y else ue[[j,i]]
                self.observed[tag][key]=(edge,x<y)

    def report(self):
        result={}
        for (a,b),keys in self.pairs.items():
            worst=0.
            for key in keys:
                check(key in self.observed[a] and key in self.observed[b],('Missing seam',a,b,key))
                left,u=self.observed[a][key]
                right,v=self.observed[b][key]
                check(u!=v,('Reversed face',a,b,key))
                expected=self.expected[a][key]
                for residual in (left-right,left-expected,right-expected):
                    worst=max(worst,float(np.linalg.norm(residual,axis=1).max())*1000)
            check(worst<.5,('Shared endpoint drift mm',a,b,worst))
            result[a+'-'+b]=[len(keys),worst]
        return result


def expected_object(m,o):
    # Derive the target contract from raw B2 records, independent of the exporter.
    expected=dict(o,source_id=o['id'],source_start=o['face_start'],source_count=o['face_count'],
                  source_collision=m['collision'],yaw=0,parts=[dict(id=o['id']+'/body')])
    del expected['face_start'],expected['face_count']
    return expected


def audit_group(folder,phase,record,reserved,joins,decisions):
    doc=read(folder/'report.json')
    tag=folder.name
    ready=folder/'ready'
    input_path=BASE/'geo'/phase/'tiles'/('T_'+tag+'.json')
    check(doc['tile']==tag and doc['phase']==phase and
          sha(input_path)==doc['source_sha256']==record['sha256'],tag)
    for path,digest in doc['files'].items():
        check(sha(ready/path)==digest,path)
    for path,digest in doc['scripts'].items():
        check(sha(Path(__file__).with_name(path))==digest,path)
    publish=folder/'publish'
    source=read(input_path)
    index=read(publish/'index/dependencies.json')
    check(sha(publish/'current.json')==doc['transfer_sha256']==index['transfer_sha256'],tag)
    data=read(publish/'current.json')
    registry=ready/'registry'/(tag+'.json')
    reg=read(registry)['ids']
    check(read(ready/'source.json')['identity_sha256']==sha(registry),'Registry mismatch '+tag)
    check(data['inputs']=={tag:doc['source_sha256']} and not data['missing'],tag)
    originals={o['id']:(m,o) for m in source['meshes'] for o in m['objects']}
    arrays={m['name']:(np.asarray(m['vertices']),np.asarray(m['faces'])) for m in source['meshes']}
    check(index['objects'].keys()==reg.keys()==originals.keys() and len(reg)==record['objects']==doc['ids'],tag)
    check(reserved.isdisjoint(reg), 'Duplicate owner '+tag)
    reserved.update(reg)
    pivots={i['mesh']:i['position'] for i in data['instances'] if not i['yaw']}
    check(len(pivots)==len(data['meshes'])==len(data['instances'])==doc['batches'],tag)
    seen=set()
    checks={}
    worst=0.
    guard_count=0
    roster=read(ready/'registry/divisions.json')['parents'] if doc['decisions'] else {}
    check(roster.keys()==doc['decisions'].keys(),tag)
    for batch in data['meshes']:
        name=batch['name']
        pivot=pivots[name]
        check(pivot==record['pivot']==source['pivot']==doc['pivot'],name)
        digest=index['meshes'][name]['sha256']
        exported=publish/'batches'/(digest+'.json')
        check(sha(exported)==digest and read(exported)==batch,name)
        xyz=np.asarray(batch['vertices'],dtype=float)
        world=xyz+pivot
        faces=np.asarray(batch['faces'])
        kind=batch['kind']
        check(len(batch['slots'])==len(faces) and set(batch['slots'])=={0},name)
        if kind in HORIZONTAL:
            ue=(xyz*100).astype('f').astype(float)/100
            for v in (xyz,ue):
                a,b,c=v[faces].transpose(1,0,2)
                check((np.cross(b-a,c-a)[:,2]>0).all(), 'Folded upward sheet '+name)
            joins.inspect(tag,batch,ue+pivot,faces)
        if kind=='barrier':
            check(not batch['visible'] and batch['collision'],name)
            guard_count+=len(batch['objects'])
        cursor=0
        for item in batch['objects']:
            oid=item['id']
            m,o=originals[oid]
            check(oid not in seen and item['start']==cursor and item['count']>0,oid)
            check(all(m[k]==batch[k] for k in ('kind','visible','collision')),oid)
            target='SM_WP_'+tag+'_'+m['kind']+('_block' if m['collision'] else '_pass')
            target+='' if m['visible'] else '_hidden'
            material='M_WP_'+m['kind']
            check(name==target and batch['materials']==[material] and
                  data['materials'][material]==[*m['color'],.87,0], ('Finish or batch',oid))
            expected=expected_object(m,o)
            check({k:v for k,v in item.items() if k not in ('pivot','start','count','parts')}==
                  {k:v for k,v in expected.items() if k!='parts'}, ('Metadata',oid))
            seen.add(oid)
            end=cursor+item['count']
            a=o['face_start']
            vertices,faces0=arrays[m['name']]
            prior=vertices[faces0[a:a+o['face_count']]].reshape(-1,3)
            lo,hi=prior.min(axis=0),prior.max(axis=0)
            origin=np.array([*(.5*(lo+hi)[:2]),lo[2]],dtype='f').astype(float)
            check(np.max(np.abs(origin-item['pivot']))<.000001,(oid,'pivot'))
            if oid in roster:
                plan=folder/'decisions'/(oid[5:]+'.json')
                check(sha(plan)==roster[oid]['decision_sha256']==decisions[oid],oid)
                check(read(plan)['source_sha256']==record['sha256'],oid)
                old=(dict(m,name=target,materials=[material]),expected,prior)
                current=(dict(batch,vertices=world),item,[])
                checks[oid]=check_parent(roster[oid],old,current,read(plan))
            else:
                check(item['count']==o['face_count'] and
                      item['parts']==[dict(id=oid+'/body',start=cursor,count=o['face_count'])],oid)
                measured=world[faces[cursor:end]].reshape(-1,3)
                error=float(np.linalg.norm(measured-prior,axis=1).max())*1000
                long_rail=(tag,kind,oid)==('C316','rail','NTAD_NARN:391895:0')
                limit=.5 if tag=='C399' else .15 if long_rail else .1
                check(error<limit,(tag,oid,error))
                worst=max(worst,error)
            cursor=end
        check(cursor==len(faces),name)
    check(seen==reg.keys(), tag)
    return dict(doc,verified_error_mm=worst,divisions=checks,barriers=guard_count,report_sha256=sha(folder/'report.json'))


def main():
    p=argparse.ArgumentParser()
    p.add_argument('label')
    p.add_argument('--phase',default='final')
    p.add_argument('--sample',action='store_true')
    p.add_argument('--recheck',action='store_true')
    args=p.parse_args()
    check(all(re.fullmatch(r'[a-zA-Z0-9_]+',s) for s in [args.label,args.phase]),args)
    run=BASE/'blender/checks'/args.label
    marker=run/'manifest.json'
    if marker.exists():
        previous=read(marker)
        check(args.recheck and previous['sample']==args.sample and previous['phase']==args.phase,
              'Manifest already sealed. Use --recheck for an identical audit or a fresh label.')
    geo=BASE/'geo'/args.phase/'manifest.json'
    spec=read(geo)
    groups={n[2:-5]:e for n,e in spec['tiles'].items()}
    incomplete=[p.name for p in run.glob('C3*') if p.is_dir() and
                (p.name.endswith('.working') or p.name in groups and not (p/'report.json').is_file())]
    check(not incomplete,('Incomplete staging groups',incomplete))
    if args.sample:
        groups={t:e for t,e in groups.items() if (run/t/'report.json').exists()}
    missing=[k for k in groups if not (run/k/'report.json').is_file()]
    check(groups and not missing,('Missing groups',missing))
    reserved=set()
    for reg in (ROOT/'Art/World').glob('*/registry/C*.json'):
        if reg.stem in groups:
            staged=run/reg.stem/'ready/registry'/reg.name
            check(reg.parent.parent.name==Path(read(run/reg.stem/'report.json')['scene']).stem and
                  sha(reg)==sha(staged), 'Different installed registry '+str(reg))
            continue
        reserved.update(read(reg)['ids'])
    shared=geo.parent/'shared.json'
    joins=Joins(shared,set(groups)|{'C2'})
    inner=read(BASE.parent/'c2/blender/publish/current.json')
    for m in inner['meshes']:
        v=np.array(m['vertices'])
        joins.inspect('C2',m,(v*100).astype('f').astype(float)/100,np.array(m['faces']))
    source=BASE/'divisions/approved' if args.phase=='final' else BASE/'blender/fixtures'/args.phase
    decisions,pin={},None
    if args.phase=='final':
        decisions,pin=approved(geo,source)
    elif (source/'handoff.json').is_file():
        decisions=read(source/'handoff.json')['exports']
        pin=sha(source/'handoff.json')
    check(all(re.fullmatch(r'VGIN:[0-9]+',k) for k in decisions), 'Bad decision ID')
    result=dict(phase=args.phase,sample=args.sample,source_sha256=sha(geo),shared_sha256=sha(shared),
                checker_sha256=sha(Path(__file__)),handoff_sha256=pin,groups={})
    for tag,record in sorted(groups.items()):
        info=audit_group(run/tag,args.phase,record,reserved,joins,decisions)
        check(info['handoff_sha256']==pin,'Decision handoff changed '+tag)
        result['groups'][tag]=info
        print(tag,info['ids'],info['triangles'],info['transfer_sha256'],flush=True)
    if not args.sample:
        check({k:v for g in result['groups'].values() for k,v in g['decisions'].items()}==decisions,'Decision set')
    result['seams']=joins.report()
    emit(marker,result)
    print('Manifest',sha(marker),'shared edges',sum(n for n,w in result['seams'].values()))


if __name__=='__main__':
    main()

