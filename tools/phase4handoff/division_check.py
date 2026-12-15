"""Independent geometry check after divisions.py stage. Run with desktop Python from the project."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'Saved/research/lidar/packages'))
import numpy as np
import shapely as sh

from audit import check, point_data, read


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_parent(record, original, current, plan, raised=None):
    """Compare outward caps, complete footprint coverage and exact edge pairing after Blender roundtrip."""
    old_mesh, old, xyz = original
    mesh, obj, pts = current
    oid = obj['id']
    check(old['id']==oid==plan['id'] and len(old['parts'])==1 and
          old['parts'][0]['id']==record['retired']==oid+'/body',oid)
    for k in old.keys()-{'start','count','parts'}:
        check(old[k]==obj[k],(oid,k))
    check(mesh['name']==old_mesh['name'] and mesh['materials']==old_mesh['materials'],oid)
    whole = np.asarray(xyz).reshape((-1,3,3))
    roof = sh.polygons(whole[:,:,:2])
    footprint = sh.union_all(roof[sh.area(roof)>0])
    bottom = float(whole[:,:,2].min())
    plans = {p['id']:p for p in plan['children']}
    record_ids = [r['id'] for r in record['children']]
    check(len(record_ids)==len(plans)==len(obj['parts']) and
          sorted(record_ids)==sorted(plans)==[p['id'] for p in obj['parts']],oid)
    vertices = np.asarray(mesh['vertices'])
    caps = {'roof':[], 'base':[]}
    edges = Counter()
    cursor = obj['start']
    max_error = 0
    for p in obj['parts']:
        pid = p['id']
        geometry = plans[pid]
        count = p['count']
        check(p['start']==cursor and count==len(geometry['triangles'])>0,pid)
        faces = mesh['faces'][cursor:cursor+count]
        cursor+=count
        observed = vertices[faces]
        expected = np.asarray(geometry['vertices'],dtype=float)[geometry['triangles']]
        z = geometry['roof_m']
        if raised==pid:
            expected[:,:,2][np.abs(expected[:,:,2]-z)<.0001]+=.25
            z+=.25
        error = float(np.linalg.norm(expected-observed,axis=2).max())
        check(error<.00005,(pid,error))
        max_error = max(max_error,error)
        for a,b,c in faces:
            edges.update([(a,b),(b,c),(c,a)])
        norm = np.cross(observed[:,1]-observed[:,0],observed[:,2]-observed[:,0])
        check(float(np.linalg.norm(norm,axis=1).min())>1e-9,pid)
        for k,sign,height in [('base',-1,bottom),('roof',1,z)]:
            horizontal = observed[sign*norm[:,2]>1e-8]
            check(len(horizontal)>0 and np.abs(horizontal[:,:,2]-height).max()<.00005,(pid,k,height))
            caps[k].extend(sh.polygons(horizontal[:,:,:2]))
    check(cursor==obj['start']+obj['count'] and all(n==1 and edges[j,i]==1 for (i,j),n in edges.items()),oid)
    result = dict(triangles=obj['count'],children=len(plans),max_error_mm=max_error*1000)
    for k,polys in caps.items():
        union = sh.union_all(polys)
        overlap = float(sh.area(polys).sum()-union.area)
        difference = float(union.symmetric_difference(footprint).area)
        check(abs(overlap)<1e-6 and difference<.005,(oid,k,overlap,difference))
        result[k]=dict(overlap_m2=overlap,symmetric_difference_m2=difference)
    return result


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('label')
    args=parser.parse_args()
    run=ROOT/'Saved/phase4c/c1/revision/blender/checks'/args.label
    check(args.label.isalnum() and run.resolve()==run,run)
    report = read(run/'report.json')
    result = dict(report=sha(run/'report.json'),parents={})
    def lookup(path,key):
        check(sha(path)==report[key],path)
        return point_data(read(path))
    old = lookup(run/'backup/current.json','source_sha256')
    base = lookup(run/'publish/current.json','base_sha256')
    edited = lookup(run/'edit_publish/current.json','edit_sha256')
    check(old.keys()==base.keys()==edited.keys(),'Changed root set')
    registry=run/'ready/registry/divisions.json'
    check(sha(registry)==report['files']['registry/divisions.json'],registry)
    roster=read(registry)['parents']
    prior={}
    if 'registry/divisions.json' in report['before']:
        path=run/'backup/registry/divisions.json'
        check(sha(path)==report['before']['registry/divisions.json'],path)
        prior=read(path)['parents']
    check(set(roster)-set(prior)==set(report['delta']['objects']), 'Unexpected new divisions')
    for oid,item in prior.items():
        check(roster.get(oid)==item and old[oid][2]==base[oid][2], 'Prior division changed '+oid)
    result['preserved_parents']=sorted(prior)
    for oid in report['delta']['objects']:
        path=run/'decisions'/(oid.split(':')[1]+'.json')
        item=roster[oid]
        check(sha(path)==item['decision_sha256'],oid)
        plan=read(path)
        result['parents'][oid]=check_parent(item,old[oid],base[oid],plan)
        if report['changed_child'].startswith(oid+'/'):
            result['edit']=check_parent(item,old[oid],edited[oid],plan,report['changed_child'])
    check('edit' in result and report['scripts'][Path(__file__).name]==sha(Path(__file__)), 'Stale checks')
    path=run/'checked.json'
    with path.open('x',encoding='utf-8') as f:
        json.dump(result,f,indent=2,allow_nan=False)
    print('Verified',len(result['parents']),'parents, SHA-256',sha(path))


if __name__=='__main__':
    main()
