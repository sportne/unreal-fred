"""Propose tree positions for an isolated Roads 06 preview. Local east/north/NAVD88 m."""
from collections import Counter
import hashlib
import math
import sys
from pathlib import Path
from geometry import ROOT, np, read, save, sh
from landscape_ground import OUT as GROUND, ROADS, sites, digest
from scipy.spatial import cKDTree
from PIL import Image, ImageDraw, ImageFont

OUT = GROUND.parent / 'trees'
ASSETS = {'BroadTree': (3.481, 8.117, .185), 'StreetTree': (1.949, 7.531, .12)}
WOODS = [40, 41, 53, 54, 63, 64, 73, 74]


def field():
    data = dict(np.load(GROUND/'ground.npz'))
    meta = read(GROUND/'ground.json')
    for area, spec in meta['areas'].items():
        assert digest(ROADS/f'geo/region/{area}.json') == spec['grade_revision']
    return data, meta


def gather():
    """Use only class 1 outside mapped hard surfaces as evidence of height."""
    batches = []
    for tag, depths in [(2,'9_0'), (3,'0_9')]:
        a = np.load(ROOT/f'Saved/phase4c/work/ept_d{depths}_play.npy', mmap_mode='r')
        keep = (a[:,4]==tag) & (a[:,3]==1) & (a[:,0]>-490) & (a[:,0]<145) & (a[:,1]>75) & (a[:,1]<390)
        batches.append(a[keep,:3])
    return np.unique(np.vstack(batches), axis=0)


def rank(d):
    """Cross-check mapped crowns with elevated clusters over eligible bases."""
    cand = np.flatnonzero(d['eligible'] & np.isin(d['lulc'], [26]+WOODS))
    xy = np.column_stack([d['x'], d['y']])
    a = gather()
    # Project each return onto the nearest metre sample to mask likely buildings.
    dist, ix = cKDTree(xy).query(a[:,:2])
    h = a[:,2] - d['z'][ix]
    ok = (dist<.71) & d['ground'][ix] & np.isin(d['lulc'][ix],[26]+WOODS) & (h>4) & (h<36)
    hot = a[ok,:2]
    h = h[ok]
    out = []
    keys = cKDTree(hot).query_ball_point(xy[cand], 2.7)
    for i, rows in zip(cand,keys):
        if len(rows)<5:
            continue
        peak = float(np.percentile(h[rows],85))
        if peak<5:
            continue
        score = peak*.38 + min(len(rows),45)*.09 + min(6,d['clearance'][i])*.8
        out.append((-score,int(i),round(peak,2),len(rows)))
    return sorted(out)


def evidence(d):
    """Rejoin edited XY to the eligible grid. A hidden base or off-grid edit fails closed."""
    result = {}
    for _, i, h, n in rank(d):
        point = (float(d['x'][i]), float(d['y'][i]))
        result[point] = dict(area=str(d['area'][i]), z=round(float(d['z'][i]),5),
                             class_2021=int(d['lulc'][i]), clearance_m=round(float(d['clearance'][i]),3),
                             hits=n,p85_m=h,placement='stand' if d['lulc'][i] in WOODS and d['clearance'][i]>5 else 'individual')
    return result


def refresh(rows, grid):
    """Only ID, XY, mesh, rotation and scale are authored. Recompute dependent fields."""
    assert rows and len({t['id'] for t in rows}) == len(rows)
    for t in rows:
        key = (t['x'], t['y'])
        assert key in grid, ('No eligible supported cell', t['id'],key)
        assert grid[key]['area']=='C2'
        t.update(grid[key])
        radius,height,stem = ASSETS[t['mesh'].removeprefix('SM_Fred_')]
        w,b,up = t['scale']
        assert w==b and .72<w<=2.2 and .97<=up<=2.45 and math.isfinite(t['yaw_deg'])
        t.update(radius_m=round(w*radius,3), height_m=round(up*height,2), trunk_m=round(w*stem,3))


def place(d, ranked):
    trees = []
    for _, i, h, n in ranked:
        x,y,z = (float(d[k][i]) for k in ('x','y','z'))
        key = 'T_'+str(d['area'][i])+'_'+str(math.floor(x)).replace('-','W')+'_'+str(math.floor(y))
        bits = hashlib.sha256(key.encode()).digest()
        clear = float(d['clearance'][i])
        limit = min(5.6, clear-.3, max(2.05,h*.34)*(1+bits[0]/1024))
        if limit<1.65:
            continue
        if any(math.hypot(x-t['x'],y-t['y']) < max(4.7, .91*(limit+t['radius_m'])) for t in trees):
            continue
        mesh = 'BroadTree' if limit>=2.8 and (h>11 or bits[1]>60) else 'StreetTree'
        radius, height, trunk = ASSETS[mesh]
        width = round(min(limit/radius,1.53,.98+bits[2]/400+h*.012),3)
        up = round(np.clip(h/height,max(.99,width*.8),min(width*1.55,1.85)),3)
        row = dict(id=key,area=str(d['area'][i]),x=x,y=y,z=round(z,5),yaw_deg=int.from_bytes(bits[3:5])%360,
                   mesh='SM_Fred_'+mesh,scale=[width,width,up],trunk_m=round(width*trunk,3),
                   radius_m=round(radius*width,3),height_m=round(height*up,2),
                   class_2021=int(d['lulc'][i]),clearance_m=round(clear,3),hits=n,p85_m=h,
                   placement='stand' if d['lulc'][i] in WOODS and clear>5 else 'individual',
                   confidence='estimated base, crown and species')
        trees.append(row)
    return sorted(trees,key=lambda row:row['id'])


def run():
    OUT.mkdir(exist_ok=True,parents=True)
    d, meta = field()
    ranked = rank(d)
    trees = place(d,ranked)
    print(len(trees),Counter((r['area'],r['mesh']) for r in trees),flush=True)
    print([t for t in trees if t['area']=='C1'],flush=True)
    save(OUT/'candidates.json',dict(placements=trees,grades={k:v['grade_revision'] for k,v in meta['areas'].items()},
          ground=meta['sha256'],height='USGS 3DEP 2022 public domain, EPT d9 class 1',
          canopy='USGS Chesapeake Bay 2024 edition CC0 Fredericksburg 2021',
          units='east north NAVD88 metres, yaw clockwise in UE degrees', ranked=len(ranked)))

if __name__=='__main__':
    run()
