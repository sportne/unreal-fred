"""Local excerpts for four adjacent C320 windows. Preserve unmodified actor-local proxy triangles."""
from collections import defaultdict
from landscape_ground import ROOT,ROADS,read,save,digest,np,sh,triangles

BASE=ROOT/'Saved/landscape7'
OUT=BASE/'trees'
GROUND=BASE/'ground'
SITES=read(BASE/'sites/sites.json')
assert len(SITES)==4 and {v['area'] for v in SITES.values()}=={'C320'}
assert all((v['bounds'][2]-v['bounds'][0],v['bounds'][3]-v['bounds'][1])==(128,128) for v in SITES.values())


def extract():
    OUT.mkdir(parents=True,exist_ok=True)
    cache=OUT/'inputs'
    cache.mkdir(exist_ok=True)
    by_site={site:defaultdict(list) for site in SITES}
    def keep(data,kind,sites=SITES):
        if not len(data):return
        hi=data[:,:,:2].max(1)
        lo=data[:,:,:2].min(1)
        for site in sites:
            x,y,r,t=SITES[site]['bounds']
            inside=((hi>=[x-13,y-13])&(lo<=[r+13,t+13])).all(axis=1)
            if inside.any():by_site[site][kind].append(data[inside])
    pins={}
    def pin(path):
        key=path.relative_to(ROOT).as_posix()
        pins[key]=digest(path)
        return pins[key]
    pin(BASE/'sites/sites.json')
    plan=read(ROADS/'plan/region.json')['areas']
    owners=sorted({s['area'] for s in SITES.values()})
    for area in owners:
        src=ROADS/f'geo/region/{area}.json'
        report=read(src.with_name(area+'_report.json'))
        source=ROOT/report['source']
        assert pin(src)==report['sha256']
        assert pin(source)==plan[area]['sha256']
        data=read(src)
        terrain=triangles(data['terrain'])
        walk=np.asarray(data['terrain']['material'])!='Terrain'
        keep(terrain[walk],'walk')
        keep(terrain[~walk],'soil')
        keep(triangles(data['road']),'road')
        del terrain,data
        pub=read(source)
        offsets={i['mesh']:i['position'] for i in pub['instances']}
        for m in pub['meshes']:
            kind=m['kind']
            offset=offsets[m['name']]
            if kind=='trees':
                # Store unchanged triangles in local coordinates for UE.
                a=triangles(m)
                np.save(cache/(area+'.npy'),a)
                records=[]
                for o in m['objects']:
                    lo,hi=o['start'],o['start']+o['count']
                    pts=a[lo:hi,:,:2].reshape(-1,2)+offset[:2]
                    p=pts[0]
                    if not any(np.linalg.norm(p-s['center'],ord=np.inf)<110 for s in SITES.values()):continue
                    g=sh.MultiPoint(pts).convex_hull
                    records.append(dict(id=o['id'],lo=lo,hi=hi,outline=list(g.exterior.coords)))
                save(cache/(area+'.json'),dict(area=area,mesh=m['name'],offset=offset,
                     original=len(a),source=report['source'],objects=records))
            elif kind in ('rail','water','riverbed','bridge_structure') or kind.startswith('building'):
                keep(triangles(m)+offset,'building' if kind.startswith('building') else kind)
        del pub
        print('Loaded terrain and proxies',area,flush=True)
    folder=ROOT/'Saved/phase4b/procedural/ue02/export'
    pin(folder/'manifest.json')
    for b in read(folder/'manifest.json')['batches']:
        pivot=np.array(b['pivot'])
        # Regional batches use local pivots. Include wide neighbors.
        if not any(np.linalg.norm(pivot[:2]/[100,-100]-s['center'],ord=np.inf)<600 for s in SITES.values()):continue
        f=folder/b['file']
        a=np.fromfile(f,np.float32,count=b['count']*9).reshape(-1,3,3)
        data=(a+pivot)/[100,-100,100]+[0,0,10]
        lo,hi=data[:,:,:2].min((0,1)),data[:,:,:2].max((0,1))
        if not any(np.all((hi>=np.asarray(s['center'])-77)&(lo<=np.asarray(s['center'])+77)) for s in SITES.values()):continue
        pin(f)
        keep(data,'building')
    for tag,depth in [(2,'9_0'),(3,'0_9')]:
        f=ROOT/f'Saved/phase4c/work/ept_d{depth}_play.npy'
        pin(f)
        a=np.load(f,mmap_mode='r')
        for start in range(0,len(a),500000):
            part=a[start:start+500000]
            v=part[(part[:,4]==tag)&(part[:,3]==1),:3]
            for site,meta in SITES.items():
                x,y,r,t=meta['bounds']
                local=(v[:,0]>=x)&(v[:,0]<r)&(v[:,1]>=y)&(v[:,1]<t)
                if local.any():by_site[site]['high'].append(v[local])
    for site,data in by_site.items():
        merged={k:np.vstack(v) for k,v in data.items()}
        print(site,{k:len(v) for k,v in merged.items()},flush=True)
        np.savez(cache/(site+'.npz'),**merged)
    save(cache/'source.json',dict(pins=pins,files={p.name:digest(p) for p in cache.iterdir() if p.name!='source.json'}))


if __name__=='__main__':
    extract()


