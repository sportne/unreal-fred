"""Classify the Roads 06 trial in local metres. Does not modify a Blender or UE asset.

Follow ground-cover.md to cache the 2021 city TIFF and release crosswalk CSV
as Saved/ground-study/<original TIFF name> and Saved/ground-study/crosswalk.csv.
With the Phase 4C dependencies run landscape_ground.py, landscape_ground_finish.py
and landscape_ground_check.py. Only landscape_ground_reference.py uses the network.
The optional NAIP visual comparison does not feed the material or the tree masks.
"""
import hashlib
import sys
from geometry import ROOT, read, save, sh, np, pyproj
sys.path.append(str(ROOT / 'Saved/phase2a/packages'))
from PIL import Image
from scipy import ndimage as nd

SAVED = ROOT / 'Saved'
OUT = SAVED / 'landscape1/ground'
ROADS = SAVED / 'roads6'
SOURCE = SAVED / 'ground-study/fred_51630_lulc_2021_2024-Edition.tif'
DIGEST = '96e1a64b2201ace55a0dd59b54170a450ec4dd471977218aa7bde7097a947f7c'
ORIGIN = '+proj=tmerc +lat_0=38.30369769 +lon_0=-77.45962408 +k=1 +ellps=WGS84 +units=m'
CLASS = ['hold', 'turf', 'woodland', 'rough', 'hard', 'bank']
# Rough herb cover is a finish estimate. Crosswalk 51 (riverine wetland
# herbaceous, four bank samples) keeps its original code in the handoff.
CODES = [[], [26, 27], [40, 41, 53, 54, 63, 64, 73, 74],
         [37, 38, 43, 44, 51, 52, 61, 62, 71, 72], [22, 25], [15, 50, 60, 70]]
EXCLUDE = {'water', 'riverbed', 'rail', 'bridge_structure', 'building', 'building_provisional'}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def sites():
    d = read(ROADS / 'plan/pilot.json')
    lines = [sh.LineString(d['links'][str(i)]['xy']) for i in sorted(set(sum(d['pilot_blocks'], [])))]
    rings = sh.get_parts(sh.polygonize(lines))
    assert len(rings) == 3
    return {'C2':sh.union_all(rings), 'C1':sh.box(78,108,130,156)}


def triangles(m):
    return np.asarray(m['vertices'])[m['faces']]


def faces(area, site):
    folder = ROADS/'geo/region'
    report = read(folder/(area+'_report.json'))
    path = folder/(area+'.json')
    assert digest(path) == report['sha256']
    m = read(path)
    terr = m['terrain']
    keep = np.array(terr['material']) == 'Terrain'
    faces = triangles(terr)
    obstacles = [triangles(m['road']), faces[~keep]]
    pub = ROOT / report['source']
    assert digest(pub) == read(ROADS/'plan/region.json')['areas'][area]['sha256']
    source = read(pub)
    offsets = {i['mesh']:i['position'] for i in source['instances']}
    for mesh in source['meshes']:
        if mesh['kind'] in EXCLUDE:
            obstacles.append(triangles(mesh)+offsets[mesh['name']])
    def local(arr):
        tri = arr[:,:,:2]
        l,b,r,t = site.bounds
        return arr[((tri.max(1)>[l-5,b-5]) & (tri.min(1)<[r+5,t+5])).all(1)]
    return local(faces[keep]), local(np.vstack(obstacles)), report['sha256']


def sample_lulc(raster,u,v):
    # File coordinates refer to the NW corner, so lower and right bounds
    # are exclusive. Never allow negative NumPy indices to wrap to the far edge.
    row,col = np.floor(1854793-v),np.floor(u-1589535)
    valid = (row>=0)&(row<raster.shape[0])&(col>=0)&(col<raster.shape[1])
    if not valid.all():
        raise ValueError(f'{int((~valid).sum())} samples outside the Fredericksburg TIFF')
    return raster[row.astype(int),col.astype(int)]


def samples(area, site, raster):
    soil, obstacles, revision = faces(area, site)
    l,b,r,t = site.bounds
    x,y = np.meshgrid(np.arange(np.floor(l),np.ceil(r))+.5, np.arange(np.floor(b),np.ceil(t))+.5)
    inside = sh.contains_xy(site,x,y)
    x,y = x[inside],y[inside]
    pts = sh.points(x,y)
    u,v = pyproj.Transformer.from_crs(ORIGIN,5070,always_xy=True).transform(x,y)
    lulc = sample_lulc(raster,u,v)
    blocked = sh.polygons(obstacles[:,:,:2])
    blocked = blocked[sh.area(blocked)>1e-5]
    tree = sh.STRtree(blocked)
    distance = tree.query_nearest(pts, return_distance=True, all_matches=False)
    clearance = np.zeros(len(x))
    clearance[distance[0][0]] = distance[1]
    i,j = sh.STRtree(sh.polygons(soil[:,:,:2])).query(pts,predicate='intersects')
    a,bb,c = soil[j].transpose(1,0,2)
    normal = np.cross(bb-a,c-a)
    assert (normal[:,2]>0).all()
    z = np.full_like(x,np.nan)
    z[i] = a[:,2] - np.sum(normal[:,:2]*(np.column_stack([x[i],y[i]])-a[:,:2]),1)/normal[:,2]
    ground = np.isfinite(z) & (clearance>0)
    classes = np.zeros_like(lulc)
    for k,codes in enumerate(CODES):
        classes[ground & np.isin(lulc,codes)] = k
    soft = np.isin(classes,[1,2,3])
    field = np.zeros_like(inside)
    field[inside] = soft
    interior = nd.binary_erosion(field,structure=np.ones((3,3)))[inside]
    eligible = interior & (clearance>=1.5)
    assert not (eligible & ~ground).any()
    print(area, site.bounds, len(x), 'ground', ground.sum(), 'eligible', eligible.sum(),
          np.unique(lulc[ground],return_counts=True), flush=True)
    arr = dict(x=x,y=y,z=z,lulc=lulc,ground=ground,eligible=eligible,class_id=classes,
               clearance=clearance,area=np.full(len(x),area))
    meta = dict(bounds=site.bounds, grade_revision=revision, all=len(x), excluded=int((~ground).sum()),
                open=int(ground.sum()), eligible=int(eligible.sum()),
                classes={name:int(((classes==i)&ground).sum()) for i,name in enumerate(CLASS)},
                codes={str(int(k)):int(v) for k,v in zip(*np.unique(lulc[ground],return_counts=True))})
    return arr, meta


def build():
    OUT.mkdir(exist_ok=True,parents=True)
    assert digest(SOURCE)==DIGEST
    raster = np.asarray(Image.open(SOURCE))
    result = {k:samples(k,g,raster) for k,g in sites().items()}
    data = {k:np.concatenate([r[0][k] for r in result.values()]) for k in result['C2'][0]}
    np.savez_compressed(OUT/'ground.npz',**data)
    save(OUT/'ground.json',dict(areas={k:r[1] for k,r in result.items()}, classes=CLASS,
              code_map=CODES,source=SOURCE.name,sha256=DIGEST,source_year=2021,rights='USGS Chesapeake Bay 2024 edition CC0',
              evidence='Proposed finishes on Roads 06. All inferred. No trunk or driveway verification.',
              units='local east north and NAVD88 metres, half integer sample centers, NaN z off terrain'))
    return result


if __name__=='__main__':
    build()
