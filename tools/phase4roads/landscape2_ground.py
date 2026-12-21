"""Landscape 02 shared inputs. This module alone never publishes a ground plan.

Run landscape2_ground_edges.py once for ground.npz, ground.json and decisions.json.
Then run landscape2_ground_map.py, landscape2_ground_finish.py and landscape2_ground_check.py.
The tree author consumes the frozen ground plan, rechecks positions and publishes
placements.json before the final check. Never regenerate Landscape 01 for this run.
"""
from landscape_ground import (OUT as BASE, ROOT, ROADS, digest, np, sh, nd,
                              sites, triangles, read, save, CLASS, Image)
from landscape_ground_reference import EXTENTS
from scipy.spatial import cKDTree
import shutil

OUT = ROOT/'Saved/landscape2/ground'
# Interior edge of the lot as interpreted from the 2023 NAIP reference.
# Coordinates are local metres. The north row turns into a southern row
# with a planted break. End caps lie beyond the test extent.
LOT = sh.Polygon([(74,164),(78.9,164),(98.0,130.0),(98.0,126.8),(95.5,123.5),
                  (94.0,122.2),(93.2,118.0),(74,107.5),(70,107.5),(70,164)])
# Areas of foliage inferred from the same image. Ground and stem locations
# remain estimates. Neither isolated cars nor shadows certify a trunk.
BIRCH = sh.Polygon([(100,137),(104,141),(115,136),(118,109),(109,105),
                    (104,109),(101.5,117),(99,122),(101,129)])
NORTH = sh.Polygon([(87,156),(94.5,158),(102,145),(103,133),(98,131),(91,143)])


def reference():
    OUT.mkdir(parents=True,exist_ok=True)
    for area in EXTENTS:
        im = BASE/(area+'_naip.jpg')
        meta = read(im.with_suffix('.json'))
        assert digest(im)==meta['sha256'] and list(EXTENTS[area])==meta['bounds_en_m']
        shutil.copyfile(im,OUT/im.name)
        save(OUT/im.with_suffix('.json').name,meta)


def evidence(d):
    for name in ('class_id','eligible','clearance'):
        d['initial_'+name] = d[name].copy()
    d['hardscape'] = d['class_id']==4
    d['bank_support'] = np.zeros_like(d['ground'])
    d['slope'] = np.full_like(d['x'],np.nan)
    d['high_returns_2p5'] = np.zeros(len(d['x']),np.int32)
    bank = (d['area']=='C1') & d['ground']
    q = np.column_stack((d['x'][bank],d['y'][bank]))
    z = d['z'][bank]
    geom = read(ROADS/'geo/region/C1.json')['terrain']
    tri = triangles(geom)[np.array(geom['material'])=='Terrain']
    i,j = sh.STRtree(sh.polygons(tri[:,:,:2])).query(sh.points(q),predicate='intersects')
    assert len(set(i))==len(q)
    normals = np.cross(tri[j,1]-tri[j,0],tri[j,2]-tri[j,0])
    slopes = np.zeros(len(q))
    np.maximum.at(slopes,i,np.linalg.norm(normals[:,:2],axis=1)/normals[:,2])
    d['slope'][bank] = slopes
    batches=[]
    for tag, depths in [(2,'9_0'),(3,'0_9')]:
        a=np.load(ROOT/f'Saved/phase4c/work/ept_d{depths}_play.npy',mmap_mode='r')
        keep = (a[:,4]==tag)&(a[:,3]==1)&(a[:,0]>74)&(a[:,0]<134)&(a[:,1]>104)&(a[:,1]<160)
        batches.append(a[keep,:3])
    pts = np.unique(np.vstack(batches),axis=0)
    near = cKDTree(pts[:,:2]).query_ball_point(q,2.5)
    heights = [pts[ii,2]-zz for ii,zz in zip(near,z)]
    count = np.asarray([np.sum((h>4)&(h<36)) for h in heights])
    d['high_returns_2p5'][bank]=count
    hard_dist = sh.distance(sh.points(q),LOT)
    canopy = sh.contains_xy(BIRCH,*q.T) | sh.contains_xy(NORTH,*q.T)
    hard = hard_dist==0
    # The steep, low margin remains unplanted. Identify litter beneath
    # vegetated stands and rough herbs along the eroding edge separately.
    cover = np.where(hard,4,np.where(z<1.65,5,np.where((z<4.5)&~canopy,3,
                     np.where(canopy & ((count>=3)|(q[:,0]>103)),2,1))))
    d['class_id'][bank]=cover
    d['hardscape'][bank]=hard
    limit = np.minimum(hard_dist,d['clearance'][bank])
    d['clearance'][bank] = limit
    allowed = (limit>=1.5)&(z>2.2)&(slopes<=.65)&~hard
    d['eligible'][bank]=allowed
    d['bank_support'][bank]=allowed & (count>=2)
    print('C1',np.unique(cover,return_counts=True),'soft interior',allowed.sum(),
          'supported cells',d['bank_support'].sum())


def load_data():
    d=dict(np.load(BASE/'ground.npz'))
    meta=read(BASE/'ground.json')
    for name,conf in meta['areas'].items():
        assert digest(ROADS/f'geo/region/{name}.json')==conf['grade_revision']
    evidence(d)
    return d,meta


def publish(d,meta):
    assert not (d['eligible'] & (d['hardscape']|~d['ground'])).any()
    for name,conf in meta['areas'].items():
        k = d['area']==name
        conf['classes'] = {c:int((k&d['ground']&(d['class_id']==i)).sum()) for i,c in enumerate(CLASS)}
        conf['eligible'] = int((k&d['eligible']).sum())
        conf['changed'] = int((k&(d['class_id']!=d['initial_class_id'])).sum())
    meta.update(evidence='Landscape 02 estimates on pinned Roads 06. See decisions.json. LULC is the original 2021 code.',
                comparison='USDA FSA NAIP via USGS, public domain, matching 0.6m tile dated 11 Oct 2023. Reference only.',
                terrain='USGS 3DEP public domain, 2022. Depth-9 class 1 returns indicate height, not species or confirmed stems.')
    save(OUT/'ground.json',meta)
    np.savez_compressed(OUT/'ground.npz',**d)


if __name__=='__main__':
    print(__doc__)
