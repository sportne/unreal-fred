"""Landscape 02. Fit the same trunks to supported crowns and seed new gap and bank trees.

Run landscape2_ground_edges.py first. It loads the initial surface and applies the
reviewed edges. Running landscape2_ground.py afterwards resets the ground mask.
Then run landscape2_tree.py, landscape2_tree_publish.py, landscape2_tree_edges_check.py
and landscape2_tree_coverage.py. Repeat the edges check on any ground revision before
import. Stop if it flags a stem, branch or outdated mask. It checks actual mesh
triangles on conservative crown-hull warnings.
Revisions start in Saved/landscape2/trees/authored.json.
Keep IDs while editing XY (supported half-integer sample centers), yaw_deg, mesh or scale.
The generated fields are recalculated and all geometry is checked again. Do not edit
placements.json or instance order. Cached NAIP is a private visual cross-check only.
"""
import hashlib
import math
import sys
from collections import Counter
from copy import deepcopy
from functools import lru_cache

from landscape_tree import (ASSETS, ROOT, ROADS, WOODS, cKDTree, np, sh, read, save,
                            digest, evidence)
from landscape_ground import triangles

OUT=ROOT/'Saved/landscape2/trees'
PREV=ROOT/'Saved/landscape1/trees/overhang'
GROUND=OUT.parent/'ground'
CODES=[23,24,25,26]+WOODS
# October 2023 NAIP parking edge, grass and shrub line, checked against 2022
# unclassified returns and exposed C1 terrain. The individual stems are inferred.
BANK=[
    (93.5,153.5,'BroadTree',.94,.91,18,'Upper lawn, dark crown away from parking'),
    (97.5,143.5,'StreetTree',.85,.79,214,'Narrow crown at the upper bend'),
    (108.5,129.5,'BroadTree',.89,.87,84,'Upper edge of the bank thicket'),
    (106.5,125.5,'BroadTree',1.23,1.07,179,'Spreading crown along upper slope'),
    (109.5,123.5,'BroadTree',1.19,1.02,93,'Clump at the lower bend'),
    (99.5,121.5,'StreetTree',.78,.76,114,'Small parking fringe group, inland'),
    (101.5,116.5,'BroadTree',.92,.84,239,'Small parking fringe group, southern end'),
    (109.5,119.5,'BroadTree',1.12,1.04,67,'Estimated western limit of visible foliage'),
    (109.5,115.5,'BroadTree',1.31,1.13,168,'Estimated central mass above grass'),
    (110.5,110.5,'BroadTree',1.09,.94,32,'Estimated southern end of thicket')]
PHOTO_ONLY={(109.5,119.5),(109.5,115.5),(110.5,110.5)}


def ground():
    d=dict(np.load(GROUND/'ground.npz'))
    meta=read(GROUND/'ground.json')
    assert len(d['x'][d['area']=='C2'])==34063
    verify_edges(d)
    for k,v in meta['areas'].items():
        assert v['grade_revision']==digest(ROADS/f'geo/region/{k}.json')
    prev=read(PREV/'placements.json')
    assert prev['grades']=={k:v['grade_revision'] for k,v in meta['areas'].items()}
    assert digest(PREV/'placements.json')==read(PREV/'audit.json')['authored']
    return d,prev


def hard_edges(area):
    controls=read(GROUND/'decisions.json')['controls'][area]
    return sh.union_all([sh.geometry.shape(c['polygon']) for c in controls])


def verify_edges(d):
    k=(d['area']=='C2')&d['ground']
    hard=hard_edges('C2')
    assert not hard.is_empty and hard.is_valid
    dist=sh.distance(sh.points(d['x'][k],d['y'][k]),hard)
    msg='Mask and reviewed polygons disagree. Run landscape2_ground_edges.py last.'
    assert np.array_equal(dist==0,d['hardscape'][k]),msg
    assert np.array_equal(d['eligible'][k],d['initial_eligible'][k]&(dist>=1.5)),msg
    assert np.allclose(d['clearance'][k],np.minimum(dist,d['initial_clearance'][k]),rtol=0,atol=1e-6),msg


def supports(d):
    points=evidence(d)
    ids={(x,y):i for i,(x,y) in enumerate(zip(d['x'],d['y']))}
    for x,y,*_,note in BANK:
        i=ids[x,y]
        assert d['eligible'][i] and not d['hardscape'][i]
        assert d['bank_support'][i] or ((x,y) in PHOTO_ONLY and d['class_id'][i]==2 and d['z'][i]>3.)
        points[x,y]=dict(area='C1',z=round(float(d['z'][i]),5),
            class_2021=int(d['lulc'][i]),clearance_m=round(float(d['clearance'][i]),3),
            hits=int(d['high_returns_2p5'][i]),p85_m=None,placement='bank',reference=note,
            slope=round(float(d['slope'][i]),4))
    return {p:v for p,v in points.items() if not d['hardscape'][ids[p]]}


@lru_cache(None)
def shape(name):
    mesh=read(ROOT/f'Saved/phase4a1/transfer/{name}.json')['meshes'][0]
    v=np.array(mesh['vertices'])
    f=v[mesh['faces']]
    # Upper bounds include every triangle starting below the indicated elevation.
    index=f[:,:,2].min(1)
    rings=[]
    for z in [1.,2.,2.5,3.,3.5,4.,4.5,5.,5.5,6.,7.,20.]:
        used=np.unique(np.asarray(mesh['faces'])[index<=z])
        rings.append(sh.get_coordinates(sh.MultiPoint(v[used,:2]).convex_hull))
    return np.array([1.,2.,2.5,3.,3.5,4.,4.5,5.,5.5,6.,7.,20.]),rings,v


def objects(d):
    """An obstacle is a plan polygon with an upper bound in NAVD88."""
    geom=[]
    tops=[]
    layers=[]
    def add(tris,clear,kind):
        if not len(tris):return
        tri=tris[:,:,:2]
        mask=np.zeros(len(tri),bool)
        for l,b,r,t in [(-500,70,-230,390),(68,98,139,166)]:
            mask |= ((tri.max(1)>[l,b]) & (tri.min(1)<[r,t])).all(1)
        if not mask.any():return
        geom.extend(sh.convex_hull(sh.polygons(tri[mask])))
        tops.extend(tris[mask,:,2].max(1)+clear)
        layers.extend([kind]*int(mask.sum()))
    proxies=read(PREV/'proxy.json')
    removed={o['id'] for o in proxies['old'] if o['removed']}
    footprints=[]
    for area in ['C1','C2']:
        pub=read(ROOT/f'Saved/phase4c/{area.lower()}/blender/publish/current.json')
        offsets={i['mesh']:i['position'] for i in pub['instances']}
        for m in pub['meshes']:
            f=triangles(m)+offsets[m['name']]
            if m['kind'].startswith('building') or m['kind'] in ('bridge_structure','rail'):
                add(f,.55,'building')
            if m['kind'] in ('water','riverbed'):
                add(f,1000,'water')
            if m['kind']=='trees':
                for o in m['objects']:
                    if o['id'] in removed:continue
                    pts=f[o['start']:o['start']+o['count'],:,:2].reshape(-1,2)
                    p=sh.MultiPoint(pts).convex_hull
                    footprints.append(p)
                    geom.append(p);tops.append(1000);layers.append('proxy')
        g=read(ROADS/f'geo/region/{area}.json')
        add(triangles(g['road']),4.6,'road')
        sidewalk=np.asarray(g['terrain']['material'])!='Terrain'
        add(triangles(g['terrain'])[sidewalk],2.4,'walk')
    folder=ROOT/'Saved/phase4b/procedural/ue02/export'
    for b in read(folder/'manifest.json')['batches']:
        x,y,_=b['pivot']
        if not (-80000<=x<48000 and -71000<y<23000):continue
        raw=np.fromfile(folder/b['file'],np.float32,count=b['count']*9).reshape(-1,3,3)
        add((raw+b['pivot'])/[100,-100,100]+[0,0,10],.55,'building')
    drive=d['hardscape']&np.isfinite(d['z'])
    x,y=d['x'][drive],d['y'][drive]
    geom.extend(sh.box(x-.5,y-.5,x+.5,y+.5))
    tops.extend(d['z'][drive]+3.4)
    layers.extend(['drive']*len(x))
    return sh.STRtree(geom),np.array(tops),np.array(layers),sh.union_all(footprints)


def rotation(yaw):
    c,s=math.cos(math.radians(yaw)),math.sin(math.radians(yaw))
    return np.array([[c,-s],[s,c]])


def hull(t):
    name=t['mesh'].removeprefix('SM_Fred_')
    ring=shape(name)[1][-1]
    return sh.Polygon((ring*t['scale'][:2])@rotation(t['yaw_deg'])+[t['x'],t['y']])


def obstacles(t,world):
    tree,z,kind,_=world
    q=sh.Point(t['x'],t['y'])
    ids=tree.query(q,predicate='dwithin',distance=10.5)
    return tree.geometries[ids],z[ids]-t['z']+t.get('sink_m',0),kind[ids]


def clearance(t,local,report=False):
    poly,top,kind=local
    name=t['mesh'].removeprefix('SM_Fred_')
    levels,rings,_=shape(name)
    xy=[t['x'],t['y']]
    sx,sy,up=t['scale']
    mat=np.diag([sx,sy])@rotation(t['yaw_deg'])
    outer=sh.Polygon(rings[-1]@mat+xy)
    close=sh.dwithin(poly,outer,.22)
    by={}
    # Test the entire lower hull through the top of each obstacle, including
    # triangles whose third vertex lies above the obstacle. Never crop a house.
    idx=np.searchsorted(levels,np.maximum(0,top[close])/up)
    idx=idx.clip(max=len(rings)-1)
    for key in np.unique(idx):
        sel=idx==key
        ring=sh.Polygon(rings[key]@mat+xy)
        if sh.dwithin(poly[close][sel],ring,.22).any():return None
        if report:
            for k in np.unique(kind[close][sel]):
                by[str(k)]=True
    return by


def dimensions(t):
    name=t['mesh'].removeprefix('SM_Fred_')
    rad,height,stem=ASSETS[name]
    sx,sy,up=t['scale']
    assert .6<=min(sx,sy) and max(sx,sy)<=2.8 and .68<=up<=2.85
    assert max(sx,sy)/min(sx,sy)<1.48 and max(sx,sy)<up*1.52
    t.update(radius_m=round(rad*max(sx,sy),3),trunk_m=round(stem*max(sx,sy),3),
             height_m=round(height*up,2))
    t['sink_m']=round(.41*max(sx,sy)*t['slope']+.015,3) if t['area']=='C1' else 0
    assert t['clearance_m']-t['trunk_m']>=1.18,t


def make_tree(p,key,grid):
    return dict(id=key,x=p[0],y=p[1],**grid[p],confidence='Estimated base, species, spread and height')


def seed(d,prev,grid,world):
    rows=[]
    for x,y,name,w,h,yaw,note in BANK:
        t=make_tree((x,y),f'T_C1_E{int(x)}_{int(y)}',grid)
        t.update(mesh='SM_Fred_'+name,scale=[w,w,h],yaw_deg=yaw)
        if (x,y) in PHOTO_ONLY:
            t['confidence']='Low. Estimated from 2023 NAIP group and exposed modeled slope. No high returns.'
        dimensions(t)
        for angle in (yaw,yaw+90,yaw-90,yaw+180):
            t['yaw_deg']=angle%360
            if clearance(t,obstacles(t,world)) is not None:break
        dimensions(t)
        assert clearance(t,obstacles(t,world)) is not None,t
        rows.append(t)
    pxy=np.column_stack((d['x'],d['y']))
    mapped=np.isin(d['lulc'],CODES)
    old={(t['x'],t['y']):t for t in prev['placements']}
    assert set(old)<=set(grid),set(old)-set(grid)
    sample=cKDTree(pxy)
    xy=list(old)
    covered=np.zeros(len(pxy),bool)

    def candidate(p,original=None):
        key=original['id'] if original else f'T_C2_W{math.ceil(-p[0])}_{int(p[1])}'
        t=make_tree(p,key,grid)
        bits=hashlib.sha256(key.encode()).digest()
        local=obstacles(t,world)
        h=t['p85_m']
        ix=sample.query_ball_point(p,10)
        pts=pxy[ix]
        filled=covered[ix]
        evidence=mapped[ix]
        near=math.sqrt(max(1,mapped[sample.query_ball_point(p,7)].sum())/math.pi)
        best=None
        options=[]
        if original:options.append((original['mesh'][8:],original['scale'],original['yaw_deg']))
        desired=min(8.6,.57*h+bits[12]/150,1.3*near+1.5)
        name='BroadTree' if desired>3.5 or h>9 else 'StreetTree'
        for scale in [1.,.82,.65]:
            for leaf in [name,'StreetTree'] if name=='BroadTree' and scale==.65 else [name]:
                radius,height,_=ASSETS[leaf]
                w=min(2.52 if leaf=='BroadTree' else 1.84,desired/radius)*scale
                w=max(.8,w)
                up=max(.98,w*.79,min(2.8,w*1.69,h/height*(.93+bits[13]/2000)))
                for j in range(8):
                    angle=(bits[11]+45*j)%360
                    options.append((leaf,[round(w,3),round(w*(.8+bits[14]/820),3),round(up,3)],angle))
        if original:
            for w,up in [(1.15,1.54),(.92,1.34),(.72,1.02)]:
                for yaw in range(0,360,45):
                    options.append(('StreetTree',[w,round(w*.91,3),up],yaw))
        for name,scale,yaw in options:
            if t['clearance_m']-round(max(scale[:2])*ASSETS[name][2],3)<1.18:continue
            t.update(mesh='SM_Fred_'+name,scale=scale,yaw_deg=yaw)
            shape2=hull(t)
            hit=sh.intersects_xy(shape2,pts[:,0],pts[:,1])
            count=(hit&evidence&~filled).sum()
            score=count+.15*(hit&evidence&filled).sum()-.75*(hit&~evidence).sum()
            if best and score<=best[0]:continue
            if clearance(t,local) is None:continue
            best=(score,deepcopy(t),hit,count)
        if best is None:
            if original:raise ValueError(('Existing base no fit',p,original))
            return False
        if not original and (best[3]<12 or best[0]<9):
            return False
        t=best[1]
        dimensions(t)
        covered[ix] |=best[2]
        rows.append(t)
        return True

    for p in sorted(old,key=lambda p:-old[p]['p85_m']):
        candidate(p,old[p])
    # Fill only mapped openings with multiple independent high returns. Keep
    # a lower tier of interlocking crowns rather than repeating a uniform row.
    for p in sorted(grid,key=lambda p:-(grid[p]['p85_m'] or 0)):
        v=grid[p]
        if v['area']!='C2' or v['hits']<8 or v['p85_m']<6.2 or v['clearance_m']<2.1:continue
        if min(math.dist(p,q) for q in xy)<5.:continue
        if covered[sample.query(p)[1]]:continue
        if candidate(p):xy.append(p)
    return sorted(rows,key=lambda t:t['id'])


if __name__=='__main__':
    d,prev=ground()
    grid=supports(d)
    world=objects(d)
    trial=seed(d,prev,grid,world)
    save(OUT/'candidates.json',dict(placements=trial))
    print(Counter((r['area'],r['mesh']) for r in trial))
