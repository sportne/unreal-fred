"""Inspect an area rehearsal or candidate using desktop Python and the cached geometry libraries."""
import argparse
import json
from division_check import ROOT, check, check_parent, point_data, read, sha


def main():
    p=argparse.ArgumentParser()
    p.add_argument('label')
    p.add_argument('--area',default='C2')
    args=p.parse_args()
    check(args.area.isalnum() and args.label.isalnum(),args)
    work=ROOT/'Saved/phase4c'/args.area.lower()/'blender/checks'
    run=work/args.label
    check(run.resolve()==run,run)
    report=read(run/'report.json')
    result=dict(report=sha(run/'report.json'),parents={})
    for key in ('interrupted_publish_recovered','unchanged_repeat','refused_reseed'):
        check(report[key],key)
    for f,h in report['files'].items():
        check(sha(run/'ready'/f)==h,f)
    for f,h in report['scripts'].items():
        check(sha(ROOT/'tools/phase4handoff'/f)==h,f)
    for path,key in [('publish','base_sha256'),('edit_publish','edit_sha256')]:
        publish=run/path
        index=read(publish/'index/dependencies.json')
        check(sha(publish/'current.json')==index['transfer_sha256']==report[key],key)
        for item in index['meshes'].values():
            digest=item['sha256']
            check(sha(publish/'batches'/(digest+'.json'))==digest,digest)
    base=point_data(read(run/'publish/current.json'))
    edited=point_data(read(run/'edit_publish/current.json'))
    check(base.keys()==edited.keys() and [k for k,v in base.items() if v[2]!=edited[k][2]]==
          [report['changed_id']], 'Unexpected edit scope')
    for registry in (ROOT/'Art/World').glob('*/registry/C*.json'):
        check(not set(base).intersection(read(registry)['ids']),'Duplicate owner '+str(registry))
    check(len(base)==report['stats']['ids'], 'Wrong parent count')
    if 'origin' in report:
        path=work/report['origin']/'publish/current.json'
        check(sha(path)==report['original_transfer'],path)
        old=point_data(read(path))
        review_path=work/report['screen']/'publish/current.json'
        check(sha(review_path)==report['review_sha256'],review_path)
        review=point_data(read(review_path))
        roster=read(run/'ready/registry/divisions.json')['parents']
        check(old.keys()==base.keys() and {k for k,v in base.items() if v[2]!=old[k][2]}==set(roster),
              'Incorrect migration scope')
        for oid,item in roster.items():
            path=run/'decisions'/(oid.split(':')[1]+'.json')
            plan=read(path)
            check(sha(path)==item['decision_sha256'] and item['source_sha256']==plan['source_sha256'],oid)
            if item['source_sha256']!=report['original_transfer']:
                check(item['source_sha256']==report['review_sha256'] and
                      review[oid][2]==old[oid][2], 'Stale review '+oid)
            result['parents'][oid]=check_parent(item,old[oid],base[oid],plan)
    path=run/'checked.json'
    with path.open('x',encoding='utf-8') as out:
        json.dump(result,out,indent=2,allow_nan=False)
    print('Checked',len(base),'roots',len(result['parents']),'divisions',sha(path))


if __name__=='__main__':
    main()
