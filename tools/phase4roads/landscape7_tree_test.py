"""Repeat generation, reconstruct retained triangles, and exercise a real XY edit."""
from copy import deepcopy
import math

import landscape7_tree as module
from landscape7_tree import (OUT,BASE,CACHE,AREAS,contexts,validate,read,np,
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
    joined=sites['Joined']
    seam=module.SEAM
    assert len(set((t['x'],t['y']) for t in rows))==len(rows)
    assert len(set(tuple(t['peak_xy']) for t in rows))==len(rows)
    # Published seam decisions include crossing crowns but never duplicate
    # trunks, or any retained proxy touching a replacement.
    coverage=read(OUT/'coverage.json')['Joined']
    assert coverage['seam_crowns']
    union=sh.union_all([hull(t) for t in rows])
    assert not any(joined.old[k].intersects(union) for k in coverage['retained_ids'])
    assert all(joined.bounds.boundary.distance(sh.Point(t['peak_xy']))>=3.
               and joined.bounds.boundary.distance(sh.Point(t['x'],t['y']))>=2.7 for t in rows)
    # Delete one interior northern tree away from old proxies. Move another
    # near the join without invalidating the neighboring tile.
    revised=deepcopy(rows)
    old_cover=sh.union_all(list(joined.old.values()))
    deleted=next(t for t in revised if t['site']=='NE' and t['y']>seam+15 and not hull(t).intersects(old_cover))
    revised.remove(deleted)
    moved=False
    for t in sorted(revised,key=lambda r:r['y']):
        if t['site']!='NE':continue
        start=t.copy()
        s=joined
        for p,r in s.grid.items():
            if r['site']!='NE' or r['peak_xy']!=t['peak_xy'] or math.dist(p,(t['x'],t['y']))!=1.:continue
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
    save(scratch/'authored.json',dict(placements=revised))
    outputs=[]
    south=lambda group:[t for t in group if t['site']!='NE']
    assert south(rows)
    for _ in range(2):
        # Rebake fresh candidates then reload the edited file on disk.
        module.generate(sites)
        module.publish(sites,ground)
        test=read(scratch/'placements.json')['placements']
        final=next(t for t in test if t['id']==changed)
        assert all(final[k]==v for k,v in s.grid[final['x'],final['y']].items())
        assert [t for t in test if t['id']!=changed]==[t for t in rows if t['id'] not in (changed,deleted['id'])]
        assert south(test)==south(rows)
        outputs.append(digest(scratch/'placements.json'))
    assert len(set(outputs))==1
    duplicate=deepcopy(test)
    duplicate.append(dict(duplicate[0],id='fake_duplicate'))
    try:validate(duplicate,sites)
    except AssertionError:pass
    else:raise AssertionError('duplicate accepted')
    assert all(digest(OUT/(k+'.json'))==v for k,v in pins.items())
    result=dict(repeat=pins,proxy_faces=audit,deleted=deleted['id'],edit_before=start,edit_after=final,
                repeat_move=outputs,duplicate_rejected=True,neighbor_tiles_unchanged=len(south(test)),
                crossing_crowns=coverage['seam_crowns'],crossing_proxies=coverage['seam_proxies'])
    save(scratch/'result.json',result)
    print(result)


if __name__=='__main__':run()
