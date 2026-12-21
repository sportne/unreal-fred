"""Repeat generation, reconstruct retained triangles, and exercise a real XY edit."""
from copy import deepcopy
import math

import landscape5_tree as module
from landscape5_tree import (OUT,BASE,CACHE,AREAS,contexts,validate,read,np,
                              digest,save,sh,hull,seat)


def run():
    scratch=OUT/'test_edits'
    scratch.mkdir(exist_ok=True)
    inputs=['authored','placements','candidates','audit','coverage','clearances']
    pins={k:digest(OUT/(k+'.json')) for k in inputs}
    sites,ground=contexts()
    source=read(OUT/'authored.json')
    rows=read(OUT/'placements.json')['placements']
    original=read(OUT/'audit.json')
    assert pins['placements']==original['placements_sha']
    assert all(digest(BASE/p)==h for p,h in original['inputs'].items())
    audit={}
    for area in AREAS:
        item=original['proxies'][area]
        spec=read(OUT/(area+'_proxy.json'))
        assert digest(OUT/(area+'_proxy.json'))==item['sha']
        baseline=np.load(CACHE/(area+'.npy'))
        keep=np.ones(len(baseline),bool)
        for o in read(CACHE/(area+'.json'))['objects']:
            if o['id'] in spec['retired']:
                assert any(s.bounds.covers(sh.Polygon(o['outline'])) and o['id'] not in s.median for s in sites.values())
                keep[o['lo']:o['hi']]=False
        assert np.array_equal(baseline[keep],np.asarray(spec['vertices']).reshape(-1,3,3))
        audit[area]=dict(retained=int(keep.sum()),retired=int((~keep).sum()))
    # Rerun against the same pinned masks and confirm the actual authored hold
    # survives. All writes here use a separate temporary directory.
    module.OUT=scratch
    proposals=module.generate(sites)
    assert digest(scratch/'candidates.json')==pins['candidates']
    save(scratch/'authored.json',source)
    module.publish(sites,ground)
    assert all(digest(scratch/(k+'.json'))==v for k,v in pins.items())
    held={r['id'] for r in source.get('holds',[])}
    assert held and held<={t['id'] for t in proposals}
    assert held.isdisjoint(t['id'] for t in rows)
    assert all(t['class_2021'] not in [0,23,24,25,27,51] for t in rows)
    revised=deepcopy(rows)
    moved=False
    for t in sorted(revised,key=lambda r:-r['clearance_m']):
        start=t.copy()
        s=sites[t['site']]
        for p,r in s.grid.items():
            if r['peak_xy']!=t['peak_xy'] or math.dist(p,(t['x'],t['y']))!=1.:continue
            t.update(x=p[0],y=p[1],hits=-1,z=-1,p85_m=-1,clearance_m=-1)
            try:
                validate(revised,sites)
            except AssertionError:
                t.update(start)
                continue
            moved=True
            break
        if moved:break
    assert moved
    changed=t['id']
    t.update(hits=-1,z=-1,p85_m=-1,clearance_m=-1)
    save(scratch/'move.json',revised)
    outputs=[]
    for _ in range(2):
        test=read(scratch/'move.json')
        validate(test,sites)
        final=next(t for t in test if t['id']==changed)
        assert all(final[k]==v for k,v in s.grid[final['x'],final['y']].items())
        assert [t for t in test if t['id']!=changed]==[t for t in rows if t['id']!=changed]
        outputs.append(save(scratch/'moved.json',test))
    assert len(set(outputs))==1
    # A median move must fail, even with all earlier metadata attached.
    div=sites['Divided']
    p=div.xy[div.d['median']][0]
    assert tuple(p) not in div.grid
    next(t for t in test if t['site']=='Divided').update(x=float(p[0]),y=float(p[1]))
    try:validate(test,sites)
    except AssertionError:pass
    else:raise AssertionError('median move accepted')
    assert all(digest(OUT/(k+'.json'))==v for k,v in pins.items())
    result=dict(repeat=pins,proxy_faces=audit,held=sorted(held),edit_before=start,edit_after=final,
                repeat_move=outputs,median_move_rejected=True)
    save(scratch/'result.json',result)
    print(result)


if __name__=='__main__':run()
