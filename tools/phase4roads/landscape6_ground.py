"""Two adjacent 128 m pages. Reserve plants across the seam, never a strip at its edge."""
from landscape6_ground_clip import *
from landscape_ground import CODES
from landscape5_ground import supports_lots,union,terrain_z,street_frame,paving
from collections import Counter

def generate(name,row,lines,source,T):
    area=row['area']
    l,b,r,t=row['bounds']
    site=sh.box(l,b,r,t)
    clip=site.buffer(12,join_style=2)
    data=dict(np.load(BASE/f'sites/{name}.npz'))
    geo={k:union(f).intersection(clip) for k,f in data.items()}
    extras=BASE/f'trees/inputs/{name}.npz'
    ext=union(np.load(extras).get('building',np.empty((0,3,3)))).intersection(clip)
    diff=ext.difference(geo['building']).intersection(site).area
    geo['building']=geo['building'].union(ext)
    theta,quality,geo['median']=street_frame([(v,g) for v,g in lines if g.intersects(clip)],site)
    veto=sh.union_all([geo[k] for k in ('building','road','walk','rail','deck','water')])
    terrain=geo.pop('soil')
    ground=terrain.difference(veto)
    land=ground.difference(geo['median'])
    sh.prepare(land)
    rows=paving(site,theta,land,source,T) if supports_lots(quality) else []
    geo['hard']=sh.union_all([sh.geometry.shape(e['polygon']) for e in rows])
    x,y=np.meshgrid(np.arange(l+.5,r),np.arange(t-.5,b,-1))
    x,y=x.flatten(),y.flatten()
    z=terrain_z(data['soil'],x,y)
    pts=sh.points(x,y)
    code=sample_lulc(source,*T.transform(x,y))
    valid=np.isfinite(z)&sh.contains_xy(ground,x,y)
    reserve=sh.intersects_xy(geo['median'],x,y)
    init=np.zeros(len(x),np.uint8)
    for i,grp in enumerate(CODES):init[valid&np.isin(code,grp)]=i
    hard=(init==4)|sh.intersects_xy(geo['hard'],x,y)
    cls=init.copy()
    cls[init==4]=0
    cls[valid&sh.contains_xy(geo['hard'],x,y)]=4
    # Below 1.5 m of a walk, wall, water, median or hard evidence, hold planting.
    veto2=sh.union_all([veto,geo['median']])
    def clearance(poly):
        if poly.is_empty:return np.full(len(x),100.)
        return sh.distance(pts,poly)
    start=clearance(veto2)
    clear=np.minimum(start,clearance(geo['hard']))
    soft=valid&np.isin(cls,[1,2,3])&~reserve&~hard
    safe=nd.binary_erosion(soft.reshape(128,128),np.ones((3,3),bool)).flatten()
    eligible=safe&(clear>=1.5)
    z[~valid]=np.nan
    pts=dict(x=x,y=y,z=z,lulc=code,ground=valid,site=np.full(len(x),name),
        area=np.full(len(x),area),initial_class_id=init,class_id=cls,hardscape=hard,
        initial_clearance=start,clearance=clear,eligible=eligible,median=reserve)
    info=dict(area=area,bounds=row['bounds'],theta_deg=round(float(np.degrees(theta)),2),
        heading_strength=round(quality,3),extended_wall_m2=round(diff,3),
        extra_sha=digest(extras),height_m=[round(float(np.nanmin(z)),3),round(float(np.nanmax(z)),3)],
        ground=int(valid.sum()),eligible=int(eligible.sum()),median=int((valid&reserve).sum()),
        water=int(sh.contains_xy(geo['water'],x,y).sum()),lots=len(rows),
        classes={k:int((valid&(cls==i)).sum()) for i,k in enumerate(CLASS)},
        raw_codes={str(int(k)):v for k,v in Counter(code[valid]).items()})
    return pts,info,rows,{k:sh.geometry.mapping(v) for k,v in geo.items()}

def build(out=OUT):
    pins=read(BASE/'sites/source.json')
    assert pins['sites']==SITES and digest(PLAN)==pins['plan'] and digest(SOURCE)==DIGEST
    lines=[(v['name'],sh.LineString(v['xy'])) for v in read(PLAN)['links'].values()]
    source=np.asarray(Image.open(SOURCE))
    T=pyproj.Transformer.from_crs(ORIGIN,5070,always_xy=True)
    part=[]
    meta,controls,vetoes={},{},{}
    for name,row in SITES.items():
        assert digest(BASE/f'sites/{name}.npz')==pins['clips'][name]
        d,meta[name],controls[name],vetoes[name]=generate(name,row,lines,source,T)
        part.append(d)
    data={k:np.concatenate([p[k] for p in part]) for k in part[0]}
    # Compute the morphological reserve over both sides of the seam, equivalent
    # to a one-cell ghost row from the neighbor. Do not erode the interior edge.
    assert SITES['North']['bounds'][1]==SITES['South']['bounds'][3]
    assert np.all(data['site'][:128**2]=='North')
    soft=data['ground']&np.isin(data['class_id'],[1,2,3])&~data['median']&~data['hardscape']
    good=nd.binary_erosion(soft.reshape(256,128),np.ones((3,3),bool))
    data['eligible']=good.ravel()&(data['clearance']>=1.5)&~np.isin(data['lulc'],[27,51])
    for name in SITES:
        meta[name]['eligible']=int(np.sum(data['eligible']&(data['site']==name)))
        print(name,meta[name],flush=True)
    np.savez_compressed(out/'ground.npz',**data)
    save(out/'decisions.json',dict(controls=controls,classes=CLASS,scope='Offline provisional large lots only'))
    save(out/'vetoes.json',vetoes)
    save(out/'ground.json',dict(sites=meta,inputs=pins,source=SOURCE.name,sha256=DIGEST,
        rights='USGS Chesapeake Bay 2024 edition, 2021 CC0. VGIN Q3 2026 CC0. 3DEP 2022 public domain. Modeled grades and finishes estimated.',
        hashes={p:digest(out/p) for p in ['ground.npz','decisions.json','vetoes.json']}))
if __name__=='__main__':build()
