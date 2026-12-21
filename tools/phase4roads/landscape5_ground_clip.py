"""Extract only the five interior windows, each with 15 m of context. No UE changes."""
from landscape5_sites import *
import json
OUT=BASE/'ground'
PLAN=ROADS/'plan/region.json'
def clipped(arr,box):
    l,b,r,t=box.bounds
    xy=arr[:,:,:2]
    return arr[((xy.max(axis=1)>[l,b])&(xy.min(axis=1)<[r,t])).all(1)]
def extract():
    OUT.mkdir(exist_ok=True,parents=True)
    plan=read(PLAN)
    hashes={}
    for area in sorted(set(row['area'] for row in SITES.values())):
        file=ROADS/f'geo/region/{area}.json'
        pub=ROOT/plan['areas'][area]['input']
        assert digest(pub)==plan['areas'][area]['sha256']
        assert digest(file)==read(file.with_name(area+'_report.json'))['sha256']
        hashes[area]=dict(publication=digest(pub),grades=digest(file))
        m=read(file)
        mesh=m['terrain']
        faces=triangles(mesh)
        mat=np.array(mesh['material'])
        original=read(pub)
        shifts={i['mesh']:i['position'] for i in original['instances']}
        src=dict(soil=[faces[mat=='Terrain']],walk=[faces[np.isin(mat,['SiteBrick','SiteSlab'])]],
                 road=[triangles(m['road']),faces[np.isin(mat,['Curb','Gutter'])]],
                 water=[],rail=[],building=[],deck=[])
        for x in original['meshes']:
            tag=x['kind']
            if tag.startswith('building'):tag='building'
            if tag=='riverbed':tag='water'
            if tag=='bridge_structure':tag='deck'
            if tag in ['water','rail','building','deck']:src[tag].append(triangles(x)+shifts[x['name']])
        for name,row in SITES.items():
            if row['area']!=area:continue
            box=sh.box(*row['bounds']).buffer(15,join_style=2)
            assert sh.box(*np.r_[faces[:,:,:2].min((0,1)),faces[:,:,:2].max((0,1))]).contains(box)
            data={k:np.vstack([clipped(f,box) for f in groups]) if groups else np.empty((0,3,3)) for k,groups in src.items()}
            np.savez_compressed(BASE/f'sites/{name}.npz',**data)
            print(name,{k:len(v) for k,v in data.items()},flush=True)
    save(BASE/'sites/source.json',dict(plan=digest(PLAN),owners=hashes,sites=SITES,
       clips={n:digest(BASE/f'sites/{n}.npz') for n in SITES}))
if __name__=='__main__':extract()
