"""Landscape 03, Charles Street. Keep 02 trunks and bank, fit to remaining canopy.

Run landscape3_ground.py, then this script for a new tree transfer. For a
ground-only update to an installed transfer, run landscape3_tree_recheck.py
instead. It validates the locked crowns and writes current clearance metadata
to recheck/ while keeping the installed placements hash. Edit authored.json
only (generated once). Rerun this script after tree edits. Only yaw, mesh,
scale, IDs of new trees and their supported 1 m XY samples are editable. The
pilot locks 02 bases and all C1 properties. Existing seeds regenerate only to
candidates.json. No transfers to Unreal until the vector check passes.
"""
from collections import Counter
from copy import deepcopy
import hashlib
import math

import landscape2_tree as base
from landscape2_tree import (ROOT, ROADS, ASSETS, PHOTO_ONLY, CODES, np, sh,
    cKDTree, read, save, digest, triangles, hull, obstacles, clearance,
    dimensions, make_tree)
from landscape2_tree_publish import checked

OUT=ROOT/'Saved/landscape3/trees'
PREV=ROOT/'Saved/landscape2/trees'
GROUND=OUT.parent/'ground'


def hard_edges(area):
    return sh.union_all([sh.geometry.shape(c['polygon'])
        for folder in (GROUND,PREV.parent/'ground')
        for c in read(folder/'decisions.json')['controls'][area]])


def ground():
    # Check both sets separately before intersecting their planting rights.
    prior=dict(np.load(PREV.parent/'ground/ground.npz'))
    d=dict(np.load(GROUND/'ground.npz'))
    for field in ('x','y','z','area','lulc','ground','initial_eligible'):
        assert np.array_equal(prior[field],d[field],equal_nan=field=='z')
    assert (d['area']=='C2').sum()==34063
    meta=read(GROUND/'ground.json')
    old=read(PREV/'placements.json')
    for area in ('C1','C2'):
        assert old['grades'][area]==meta['areas'][area]['grade_revision']==digest(ROADS/f'geo/region/{area}.json')
    assert digest(PREV/'placements.json')==read(PREV/'audit.json')['authored']
    assert digest(PREV/'proxy.json')==digest(base.PREV/'proxy.json')
    k=(d['area']=='C2')&d['ground']
    for arr,path in [(d,GROUND),(prior,PREV.parent/'ground')]:
        controls=read(path/'decisions.json')['controls']['C2']
        poly=sh.union_all([sh.geometry.shape(r['polygon']) for r in controls])
        dist=sh.distance(sh.points(arr['x'][k],arr['y'][k]),poly)
        assert not poly.is_empty and poly.is_valid
        assert np.array_equal(dist==0,arr['hardscape'][k])
        assert np.array_equal(arr['eligible'][k],arr['initial_eligible'][k]&(dist>=1.5))
        assert np.allclose(arr['clearance'][k],np.minimum(dist,arr['initial_clearance'][k]),rtol=0,atol=1e-6)
    d['eligible'] &= prior['eligible']
    d['hardscape'] |= prior['hardscape']
    d['clearance']=np.minimum(d['clearance'],prior['clearance'])
    return d,old


def supports(d):
    # All experimental 4.5 m stand-edge additions failed independent peak
    # review. Use the established 2.7 m support for every C2 point.
    return base.supports(d)


def variants(t,old):
    """Offer spread and heading independently. Cap proportions before scoring."""
    h=t['p85_m']
    r=hashlib.sha256(t['id'].encode()).digest()
    if old:
        yield old['mesh'],old['scale'],old['yaw_deg']
    for name in ['BroadTree','StreetTree']:
        radius,height,trunk=ASSETS[name]
        # Match local upper return height with slight deterministic variation.
        # Keep the narrow street habit for tighter sites.
        cap=2.71 if name=='BroadTree' else 2.03
        peak=min(cap,(t['clearance_m']-1.181)/trunk,h*(.70 if name=='BroadTree' else .44)/radius)
        for frac in [1.,.87,.735,.58,.44,.33]:
            w=round(peak*frac,3)
            if w<.69:continue
            z=round(min(2.8,w*1.75,max(.92,w*.77,h/height*(.96+r[3]/3000))),3)
            for j in range(16):
                yaw=(r[0]+j*22.5)%360
                v=round(max(.61,w*(.70 if j%2 else .88+r[2]/2350)),3)
                yield 'SM_Fred_'+name,[w,v,z],yaw


def fit(d,old,grid,world):
    xy=np.column_stack((d['x'],d['y']))
    sample=cKDTree(xy)
    target=np.isin(d['lulc'],CODES)
    rows={t['id']:deepcopy(t) for t in old['placements']}
    centers=[(t['x'],t['y']) for t in rows.values()]
    fill=np.zeros(len(xy),np.int16)
    def footprint(t):
        i=np.array(sample.query_ball_point((t['x'],t['y']),10.))
        return i[sh.intersects_xy(hull(t),*xy[i].T)]
    for t in rows.values():
        fill[footprint(t)]+=1

    def solve(p,old=None):
        key=old['id'] if old else f'T_C2_W{math.ceil(-p[0])}_{int(p[1])}'
        t=make_tree(p,key,grid)
        local=obstacles(t,world)
        ix=np.array(sample.query_ball_point(p,10.))
        pts=xy[ix]
        wanted=target[ix]
        free=fill[ix]==0
        if old is None and np.sum(wanted&free)<11:return
        def eval_score(mask):
            gain=np.sum(mask&wanted&free)
            spill=np.sum(mask&~wanted&free)
            # Gain only new cover. Penalize spill, discourage stacking
            # the same large silhouettes in the middle of dense stands.
            return gain-1.19*spill-.07*np.sum(mask&~free),gain,spill
        feasible=[]
        options=list(variants(t,old))
        for j,(mesh,scale,yaw) in enumerate(options):
            if t['clearance_m']-round(max(scale[:2])*ASSETS[mesh[8:]][2],3)<1.18:continue
            t.update(mesh=mesh,scale=scale,yaw_deg=yaw)
            hit=sh.intersects_xy(hull(t),*pts.T)
            score,gain,spill=eval_score(hit)
            if old:
                if j==0:
                    score+=2.9
                elif np.sum(hit&wanted)<.72*old_hits:continue
            elif gain<11 or score<8 or gain<spill*2 or np.sum(hit&~free)>gain*1.45:continue
            feasible.append((-score,j,ix[hit]))
        for _,j,hits in sorted(feasible,key=lambda q:q[:2]):
            mesh,scale,yaw=options[j]
            t.update(mesh=mesh,scale=scale,yaw_deg=yaw)
            if clearance(t,local) is None:continue
            # This drive narrows between sample centers. Face-level clearance
            # was 3.28m, so raise the crown on its original base and recheck.
            if key=='T_C2_W330_186' and t['mesh']=='SM_Fred_BroadTree':
                t['scale']=[*t['scale'][:2],max(1.25,t['scale'][2])]
            dimensions(t)
            fill[hits]+=1
            rows[key]=t
            return True
        if old:raise AssertionError(('No safe fit',old))
    for key in sorted(rows,key=lambda k:-(rows[k]['p85_m'] or 0)):
        t=rows[key]
        if t['area']=='C1':continue
        idx=footprint(t)
        old_hits=target[idx].sum()
        fill[idx]-=1
        solve((t['x'],t['y']),t)
    # Rank each opening by its uncovered support, then test every viable
    # proposal against the current union. Reject infill with little unique crown.
    tree=cKDTree(centers)
    missing=cKDTree(xy[target&(fill==0)])
    candidates=[]
    for p,r in grid.items():
        if r['area']!='C2' or r['hits']<6 or r['p85_m']<5.6 or tree.query(p)[0]<5:continue
        clear=min(6,r['clearance_m'])
        count=len(missing.query_ball_point(p,5.))
        candidates.append((-(count+clear+min(30,r['hits'])*.3),p))
    for _,p in sorted(candidates):
        if min(math.dist(p,q) for q in centers)<5.:continue
        if solve(p):centers.append(p)
    return sorted(rows.values(),key=lambda t:t['id'])


def validate(rows,old,grid,world,bank):
    prior={t['id']:t for t in old['placements']}
    by_id={r['id']:r for r in rows}
    assert all(k in by_id and all(by_id[k][f]==t[f] for f in ('x','y','area'))
               for k,t in prior.items())
    for row in rows:
        if row['area']=='C1':
            assert row==prior[row['id']]
        else:
            item=make_tree((row['x'],row['y']),row['id'],grid)
            row.update(item)
    checks=checked(rows,grid,world,bank)
    assert [r for r in rows if r['area']=='C1']==[r for r in old['placements'] if r['area']=='C1']
    assert all(by_id[k]['z']==t['z'] for k,t in prior.items())
    return checks


def publish(old,grid,world):
    mesh=read(ROADS/'geo/region/C1.json')['terrain']
    tri=triangles(mesh)[np.asarray(mesh['material'])=='Terrain']
    bank=(sh.STRtree(sh.polygons(tri[:,:,:2])),tri)
    path=OUT/'authored.json'
    bundle=read(path if path.exists() else OUT/'candidates.json')
    current=bundle['placements']
    evidence=validate(current,old,grid,world,bank)
    if not path.exists():save(path,bundle)
    bundle.update(ground=digest(GROUND/'ground.npz'),grades=old['grades'],
        evidence=old['evidence'],units=old['units'])
    prior={t['id']:t for t in old['placements']}
    proxy=read(PREV/'proxy.json')
    report=dict(placements=len(current),source=digest(path),inherited_unchanged=len(prior),
        fitted=sum(any(t[k]!=prior[t['id']][k] for k in ('scale','mesh','yaw_deg'))
                   for t in current if t['id'] in prior),
        added=[t['id'] for t in current if t['id'] not in prior],
        areas=dict(Counter(r['area'] for r in current)),
        removed=[o['id'] for o in proxy['old'] if o['removed']],
        meshes=dict(Counter(r['mesh'] for r in current)),
        overlaps=dict(Counter(k for item in evidence for k in item['over'])),
        policy='02 and 03 drive veto. Roof +0.55m, walk +2.4m, drive +3.4m, road +4.6m. No water or retained proxy overlap.',
        min_margin_m=min(t['minimum_stem_margin_m'] for t in evidence),
        min_bank_water_m=min(t['water_m'] for t in evidence if 'water_m' in t),
        photo_only=[r['id'] for r in current if (r['x'],r['y']) in PHOTO_ONLY])
    save(OUT/'clearances.json',evidence)
    report['authored']=save(OUT/'placements.json',bundle)
    report['proxy']=save(OUT/'proxy.json',proxy)
    save(OUT/'audit.json',report)
    print(report,flush=True)


if __name__=='__main__':
    OUT.mkdir(exist_ok=True,parents=True)
    d,old=ground()
    grid=supports(d)
    world=base.objects(d)
    rows=fit(d,old,grid,world)
    print(save(OUT/'candidates.json',dict(placements=rows)),Counter(t['mesh'] for t in rows))

    publish(old,grid,world)
    from landscape3_tree_edges_check import check
    from landscape3_tree_coverage import coverage
    check()
    coverage()
    from landscape3_tree_indicators import compare
    compare()
