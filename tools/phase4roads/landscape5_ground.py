"""Generate only the five Roads06 windows. Run landscape5_sites, landscape5_ground_clip,
then this script with the corresponding tree input clips, finish and check. The separate
NAIP review fetch does not inform classification. Coordinates in local EN/NAVD88 m.
"""
from landscape5_ground_clip import *
from landscape_ground import CODES
from landscape3_ground import boxes,opening,fill,nearby
from collections import Counter
from shapely.affinity import rotate

STEP=.5
def supports_lots(heading_strength):
    return heading_strength>.25

def union(tri):
    p=sh.polygons(tri[:,:,:2])
    return sh.union_all(p[sh.area(p)>1.e-5])

def terrain_z(t,x,y):
    points=sh.points(x,y)
    z=np.full(len(points),np.nan)
    i,j=sh.STRtree(sh.polygons(t[:,:,:2])).query(points,predicate='intersects')
    a,b,c=t[j].transpose(1,0,2)
    n=np.cross(b-a,c-a)
    z[i]=a[:,2]-(n[:,:2]*(np.stack((x[i],y[i]),axis=1)-a[:,:2])).sum(1)/n[:,2]
    return z

def street_frame(links,site):
    vs=[]
    reserve=[]
    for i,(name,path) in enumerate(links):
        for part in sh.get_parts(path.intersection(site.buffer(12))):
            if part.geom_type!='LineString':continue
            vs.extend(np.diff(np.array(part.coords),axis=0))
        # Median reservation: pair nearest points on separate, parallel,
        # same-named carriageways. Never infer a traversable crossover.
        for other,q in links[i+1:]:
            if not name or other!=name or path.distance(q)<10 or path.distance(q)>48:continue
            def tangent(line,s):
                p=np.array(line.interpolate(max(0,s-2)).coords[0])
                v=np.array(line.interpolate(s+2).coords[0])-p
                return v/(np.linalg.norm(v)+1e-8)
            for s in np.arange(0,path.length,.8):
                a=path.interpolate(s)
                if not site.buffer(24).contains(a):continue
                u=q.project(a)
                b=q.interpolate(u)
                v=np.array(b.coords[0])-np.array(a.coords[0])
                if abs(tangent(path,s)@tangent(q,u))<.94:continue
                if abs(v@tangent(path,s))>4 or a.distance(b)>48:continue
                reserve.append(sh.LineString([a,b]).buffer(1.,quad_segs=2))
    z=np.array([u+1j*v for u,v in vs])
    vec=(abs(z)*np.exp(4j*np.angle(z))).sum()
    quality=float(abs(vec)/(np.abs(z).sum()+1e-8))
    return float(np.angle(vec)/4),quality,sh.union_all(reserve).simplify(.15)

def paving(site,theta,land,source,T):
    l,b,r,t=rotate(site,-theta,origin=(0,0),use_radians=True).bounds
    x0,y0=np.floor([l-9,b-9])
    a,c=np.meshgrid(np.arange(x0+.25,r+9,.5),np.arange(y0+.25,t+9,.5))
    x,y=np.cos(theta)*a-np.sin(theta)*c,np.sin(theta)*a+np.cos(theta)*c
    allow=sh.contains_xy(land,x,y)
    raw=np.isin(sample_lulc(source,*T.transform(x,y)),[22,25])&allow
    # Short internal gaps only. Shelve domestic path extension and require
    # both a 4 m core and a majority of original hard-cover support.
    closed=(fill(raw,3,5)|fill(raw,5,3))&allow
    core=opening(closed,9,9)
    support=opening(closed,5,5)&nearby(core,2.5)
    ids,n=nd.label(support)
    rows=[]
    for i,sl in enumerate(nd.find_objects(ids),1):
        mask=ids[sl]==i
        strength=float(raw[sl][mask].mean())
        if mask.sum()*STEP**2<40 or strength<.63:continue
        shape=boxes(mask,x0+sl[1].start*STEP,y0+sl[0].start*STEP,theta)
        shape=shape.simplify(.62).intersection(land).intersection(site)
        for p in sh.get_parts(shape):
            if p.geom_type!='Polygon' or p.area<28:continue
            rows.append(dict(id=f'lot_{len(rows)+1:02d}',finish='asphalt',polygon=sh.geometry.mapping(p),
                        support=round(strength,3)))
    return rows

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
    print(name,info,flush=True)
    return pts,info,rows,{k:sh.geometry.mapping(v) for k,v in geo.items()}

def build():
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
    np.savez_compressed(OUT/'ground.npz',**data)
    save(OUT/'decisions.json',dict(controls=controls,classes=CLASS,scope='Offline provisional large lots only'))
    save(OUT/'vetoes.json',vetoes)
    save(OUT/'ground.json',dict(sites=meta,inputs=pins,source=SOURCE.name,sha256=DIGEST,
        rights='USGS Chesapeake Bay 2024 edition, 2021 CC0. VGIN Q3 2026 CC0. 3DEP 2022 public domain. Modeled grades and finishes estimated.',
        hashes={p:digest(OUT/p) for p in ['ground.npz','decisions.json','vetoes.json']}))
if __name__=='__main__':build()
