"""Terrain evidence for the four 128 m pages straddling E -600, N 1200.

Run landscape7_sites.py, landscape7_ground_clip.py, the corresponding vegetation
input extraction, this script, landscape7_ground_finish.py and landscape7_ground_check.py.
"""
from landscape7_ground_clip import *
from landscape_ground import CODES
from landscape5_ground import supports_lots,union,terrain_z,street_frame,paving
from collections import Counter

BOUNDS=[SEAM[0]-128,SEAM[1]-128,SEAM[0]+128,SEAM[1]+128]
PROTECTED=('building','road','walk','rail','deck','water')

def build(out=OUT,order=tuple(SITES)):
    pins=read(BASE/'sites/source.json')
    assert pins['sites']==SITES and digest(PLAN)==pins['plan'] and digest(SOURCE)==DIGEST
    assert set(order)==set(SITES)
    mesh={}
    extra={}
    for name in order:
        file=BASE/f'sites/{name}.npz'
        assert digest(file)==pins['clips'][name]
        mesh[name]=dict(np.load(file))
        extra[name]=BASE/f'trees/inputs/{name}.npz'
    full=sh.box(*BOUNDS)
    clip=full.buffer(12,join_style=2)
    # Shared source triangles overlap by 15m. Deduplicate in coordinate order
    # before union to avoid edge-dependent topology or rounding.
    def combined(kind):
        tri=np.vstack([mesh[n][kind] for n in SITES])
        return union(np.unique(tri,axis=0)).intersection(clip)
    geo={k:combined(k) for k in PROTECTED}
    extras=np.vstack([np.load(extra[n]).get('building',np.empty((0,3,3))) for n in SITES])
    added=union(np.unique(extras,axis=0)).intersection(clip).difference(geo['building'])
    geo['building']=geo['building'].union(added)
    terrain=combined('soil')
    veto=sh.union_all(list(geo.values()))
    lines=[(v['name'],sh.LineString(v['xy'])) for v in read(PLAN)['links'].values()]
    theta,quality,geo['median']=street_frame([(v,g) for v,g in lines if g.intersects(clip)],full)
    ground=terrain.difference(veto)
    land=ground.difference(geo['median'])
    sh.prepare(land)
    source=np.asarray(Image.open(SOURCE))
    T=pyproj.Transformer.from_crs(ORIGIN,5070,always_xy=True)
    lots=paving(full,theta,land,source,T) if supports_lots(quality) else []
    geo['hard']=sh.union_all([sh.geometry.shape(e['polygon']) for e in lots])
    l,b,r,t=BOUNDS
    x,y=np.meshgrid(np.arange(l+.5,r),np.arange(t-.5,b,-1))
    x,y=x.ravel(),y.ravel()
    pts=sh.points(x,y)
    z=np.full(len(x),np.nan)
    sites=np.full(len(x),'',dtype='U2')
    for n in order:
        k=sh.contains_xy(sh.box(*SITES[n]['bounds']),x,y)
        assert np.all(sites[k]=='')
        sites[k]=n
        z[k]=terrain_z(mesh[n]['soil'],x[k],y[k])
    assert np.all(sites!='')
    valid=np.isfinite(z)&sh.contains_xy(ground,x,y)
    reserve=sh.intersects_xy(geo['median'],x,y)
    code=sample_lulc(source,*T.transform(x,y))
    init=np.zeros(len(x),np.uint8)
    for i,grp in enumerate(CODES):init[valid&np.isin(code,grp)]=i
    hard=(init==4)|sh.intersects_xy(geo['hard'],x,y)
    cls=init.copy()
    cls[init==4]=0
    # An uncertain historical road, wall, water, or missing cell stays held.
    cls[valid&(init!=0)&sh.contains_xy(geo['hard'],x,y)]=4
    def distance(poly):
        if poly.is_empty:return np.full(len(x),100.)
        return sh.distance(pts,poly)
    start=distance(veto.union(geo['median']))
    clear=np.minimum(start,distance(geo['hard']))
    # Apply the erosion once, including diagonal neighbors at the junction.
    soft=valid&np.isin(cls,[1,2,3])&~reserve&~hard
    good=nd.binary_erosion(soft.reshape(256,256),np.ones((3,3),bool)).ravel()
    eligible=good&(clear>=1.5)&~np.isin(code,[27,51])
    z[~valid]=np.nan
    raw=dict(x=x,y=y,z=z,lulc=code,ground=valid,site=sites,area=np.full(len(x),'C320'),
       initial_class_id=init,class_id=cls,hardscape=hard,initial_clearance=start,
       clearance=clear,eligible=eligible,median=reserve)
    # Match legacy grouped sample order, north to south within each page.
    data={key:np.concatenate([arr[sites==n] for n in SITES]) for key,arr in raw.items()}
    meta,controls,vetoes={},{},{}
    for name,row in SITES.items():
        site=sh.box(*row['bounds'])
        frame=site.buffer(12,join_style=2)
        controls[name]=[e for e in lots if sh.geometry.shape(e['polygon']).intersects(site)]
        vetoes[name]={k:sh.geometry.mapping(v.intersection(frame)) for k,v in geo.items()}
        use=(sites==name)&valid
        info=dict(area=row['area'],bounds=row['bounds'],theta_deg=round(float(np.degrees(theta)),2),
           heading_strength=round(quality,3),extended_wall_m2=round(added.intersection(site).area,3),
           extra_sha=digest(extra[name]),height_m=[round(float(z[use].min()),3),round(float(z[use].max()),3)],
           ground=int(use.sum()),eligible=int(eligible[use].sum()),median=int(reserve[use].sum()),
           water=int(sh.contains_xy(geo['water'],x[sites==name],y[sites==name]).sum()),lots=len(controls[name]),
           classes={v:int((cls[use]==i).sum()) for i,v in enumerate(CLASS)},
           raw_codes={str(int(k)):v for k,v in Counter(code[use]).items()})
        meta[name]=info
        print(name,info,flush=True)
    np.savez_compressed(out/'ground.npz',**data)
    save(out/'decisions.json',dict(controls=controls,classes=CLASS,scope='Four shared pages. Unconfirmed candidates held.'))
    save(out/'vetoes.json',vetoes)
    save(out/'ground.json',dict(sites=meta,inputs=pins,source=SOURCE.name,sha256=DIGEST,
        rights='USGS Chesapeake Bay 2024 edition 2021 CC0. VGIN Q3 2026 CC0. 3DEP 2022 public domain. Modeled grades and surface estimates.',
        hashes={p:digest(out/p) for p in ['ground.npz','decisions.json','vetoes.json']}))
if __name__=='__main__':build()
