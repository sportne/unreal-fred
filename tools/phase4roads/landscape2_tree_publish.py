"""Validate and publish an editable Landscape 02 trial. Rerun after changing authored.json."""
from collections import Counter
from copy import deepcopy
import math
from landscape2_tree import (OUT, PREV, GROUND, ROADS, ASSETS, np, sh, read, save, digest,
                             ground, supports, objects, obstacles, clearance, dimensions,
                             rotation, shape, triangles, cKDTree, PHOTO_ONLY)


def seat(row,terrain):
    tree,tri=terrain
    v=shape(row['mesh'][8:])[-1]
    # Test the buried base ring separately from projecting roots.
    ring=v[v[:,2]<-.058]
    pts=(ring[:,:2]*row['scale'][:2])@rotation(row['yaw_deg'])+[row['x'],row['y']]
    i,j=tree.query(sh.points(pts),predicate='intersects')
    assert len(set(i))==len(pts)
    a,b,c=tri[j].transpose(1,0,2)
    n=np.cross(b-a,c-a)
    z=a[:,2]-(n[:,:2]*(pts[i]-a[:,:2])).sum(1)/n[:,2]
    gap=ring[i,2]*row['scale'][2]+row['z']-row['sink_m']-z
    return round(float(max(gap)),4)


def checked(entries,grid,world,bank):
    checks=[]
    xy=np.array([[t['x'],t['y']] for t in entries])
    assert len({t['id'] for t in entries})==len(entries)
    nearest=cKDTree(xy).query(xy,2)[0][:,1]
    for t,dist in zip(entries,nearest):
        key=(t['x'],t['y'])
        assert key in grid and math.isfinite(t['yaw_deg']),t
        assert t['area']==grid[key]['area']
        t.update(grid[key])
        dimensions(t)
        assert dist>= (3.5 if t['area']=='C1' else 4.99)
        local=obstacles(t,world)
        over=clearance(t,local,True)
        assert over is not None,t
        polygons,tops,kinds=local
        separation=sh.distance(sh.Point(key),polygons)-t['trunk_m']
        assert min(separation,default=1000)>.22,t
        audit=dict(id=t['id'],minimum_stem_margin_m=round(float(min(separation,default=1000)),3),
                   nearest_stem_m=round(float(dist),3),over=sorted(over))
        if t['area']=='C1':
            audit['water_m']=round(float(min(separation[kinds=='water'],default=10)),3)
            audit['base_ring_max_gap_m']=seat(t,bank)
            assert audit['water_m']>1.5 and audit['base_ring_max_gap_m']<0,audit
            assert t['hits']>=2 or key in PHOTO_ONLY
        checks.append(audit)
    return checks


def publish():
    d,prev=ground()
    grid=supports(d)
    world=objects(d)
    mesh=read(ROADS/'geo/region/C1.json')['terrain']
    tri=triangles(mesh)[np.asarray(mesh['material'])=='Terrain']
    bank=(sh.STRtree(sh.polygons(tri[:,:,:2])),tri)
    path=OUT/'authored.json'
    if not path.exists():
        save(path,read(OUT/'candidates.json'))
    bundle=read(path)
    current=bundle['placements']
    evidence=checked(current,grid,world,bank)
    old={t['id']:(t['x'],t['y'],t['z']) for t in prev['placements']}
    coords={t['id']:(t['x'],t['y'],t['z']) for t in current}
    unchanged=[k for k,p in old.items() if coords.get(k)==p]
    bundle.update(ground=digest(GROUND/'ground.npz'),grades=prev['grades'],
        evidence='2021 CC0 Chesapeake Bay cover, USGS 3DEP 2022 public domain, USDA NAIP 11 Oct 2023 visual review. All stems inferred.',
        units='East north and NAVD88 metres. Inset only visual base by sink_m. UE yaw degrees.')
    proxy=read(PREV/'proxy.json')
    assert digest(PREV/'proxy.json')==read(PREV/'audit.json')['proxy']
    report=dict(placements=len(current),source=digest(path),inherited_unchanged=len(unchanged),
                areas=dict(Counter(r['area'] for r in current)),removed=[o['id'] for o in proxy['old'] if o['removed']],
                meshes=dict(Counter(r['mesh'] for r in current)),
                overlaps=dict(Counter(k for item in evidence for k in item['over'])),
                policy='Projected lower shell clearance to roof +0.55m, walk +2.4m, drive +3.4m, asphalt +4.6m. Full footprint clear of water and retained proxies.',
                min_margin_m=min(t['minimum_stem_margin_m'] for t in evidence),
                min_bank_water_m=min(t['water_m'] for t in evidence if 'water_m' in t),
                photo_only=[r['id'] for r in current if (r['x'],r['y']) in PHOTO_ONLY])
    save(OUT/'clearances.json',evidence)
    report['authored']=save(OUT/'placements.json',bundle)
    report['proxy']=save(OUT/'proxy.json',proxy)
    save(OUT/'audit.json',report)
    print(report,flush=True)
    # Move a base and delete a tree on an isolated round trip.
    scratch=OUT/'test_edits'
    scratch.mkdir(exist_ok=True)
    revise=deepcopy(current)
    removed=revise.pop()['id']
    for t in sorted([r for r in revise if r['area']=='C2'],key=lambda item:-item['clearance_m']):
        allow=False
        begin=t.copy()
        for dx,dy in [(1,0),(-1,0),(0,1),(0,-1)]:
            t.update(x=begin['x']+dx,y=begin['y']+dy,z=-999,hits=-999)
            try:
                checked(revise,grid,world,bank)
            except AssertionError:
                continue
            allow=True
            break
        if allow:break
        t.update(begin)
    assert allow
    edited=t['id']
    t.update(hits=-999,z=-999,p85_m=-999,class_2021=-999,clearance_m=-999)
    save(scratch/'authored.json',revise)
    results=[]
    for _ in range(2):
        revised=read(scratch/'authored.json')
        checked(revised,grid,world,bank)
        assert removed not in {t['id'] for t in revised}
        moved=next(t for t in revised if t['id']==edited)
        assert all(moved[k]==v for k,v in grid[moved['x'],moved['y']].items())
        results.append(save(scratch/'placements.json',revised))
    assert len(set(results))==1
    save(scratch/'result.json',dict(before=begin,after=moved,deleted=removed,outputs=results))
    print('Move and deletion checked',edited,removed)


if __name__=='__main__':
    publish()
