"""Secondary offline-only divided road stress test. Never a generator input."""
from landscape5_ground import *
from PIL import ImageDraw
def diagnostic():
    dest=BASE/'sites/highway'
    dest.mkdir(exist_ok=True)
    box=sh.box(-1553,-1382,-1425,-1254)
    clip=box.buffer(12)
    area='C314'
    plan=read(PLAN)
    path=ROADS/'geo/region/C314.json'
    assert digest(path)==read(path.with_name('C314_report.json'))['sha256']
    src=read(path)
    pubpath=ROOT/plan['areas'][area]['input']
    assert digest(pubpath)==plan['areas'][area]['sha256']
    raw=read(pubpath)
    meshes={k:[] for k in ['deck','rail','building','road','walk','terrain']}
    for m in raw['meshes']:
        kind=m['kind']
        if kind=='road':
            offset=next(i['position'] for i in raw['instances'] if i['mesh']==m['name'])
            tri=triangles(m)+offset
            for record in m['objects']:
                count=record.get('elevated_faces_at_end',0)
                if not count:continue
                last=record['start']+record['count']
                meshes['deck'].append(union(clipped(tri[last-count:last],clip)))
        if kind.startswith('building'):kind='building'
        if kind=='bridge_structure':kind='deck'
        if kind not in ['rail','deck','building']:continue
        xyz=next(i['position'] for i in raw['instances'] if i['mesh']==m['name'])
        meshes[kind].append(union(clipped(triangles(m)+xyz,clip)))
    meshes['road'].append(union(clipped(triangles(src['road']),clip)))
    adjacent=read(ROADS/'geo/region/C308.json')
    meshes['road'].append(union(clipped(triangles(adjacent['road']),clip)))
    foreign=read(SAVED/'phase4c/c3/blender/publish/C399/current.json')
    for m in foreign['meshes']:
        if m['kind']=='bridge_structure':
            offset=next(i['position'] for i in foreign['instances'] if i['mesh']==m['name'])
            meshes['deck'].append(union(clipped(triangles(m)+offset,clip)))
    terr=src['terrain']
    f=triangles(terr)
    mat=np.array(terr['material'])
    for k,c in [('walk',['SiteBrick','SiteSlab']),('road',['Curb','Gutter']),('terrain',['Terrain'])]:
        meshes[k].append(union(clipped(f[np.isin(mat,c)],clip)))
    shapes={k:sh.union_all(g).intersection(box) for k,g in meshes.items()}
    links=[(i,v,sh.LineString(v['xy'])) for i,v in plan['links'].items() if sh.LineString(v['xy']).intersects(clip)]
    pair=[(i,v,g) for i,v,g in links if v['profile']=='divided' and v['name']=='Blue Gray Pkwy']
    assert len(pair)==2
    theta,quality,reserve=street_frame([(v['name'],g) for i,v,g in links],box)
    shapes['median']=reserve.intersection(box)
    l,b,r,t=box.bounds
    x,y=np.meshgrid(np.arange(l+.125,r,.25),np.arange(t-.125,b,-.25))
    def mask(g):
        sh.prepare(g)
        return sh.intersects_xy(g,x,y)
    blocked=sh.union_all([shapes[k] for k in ['road','deck','walk','rail','building']])
    accessible=shapes['terrain'].difference(blocked)
    road=mask(shapes['road'])
    deck=mask(shapes['deck'])
    median=mask(shapes['median'])
    eligible=mask(accessible.difference(blocked.union(reserve).buffer(1.5)))
    assert not (eligible&(deck|road|median)).any()
    a=pair[0][2].intersection(box.buffer(-16))
    q=pair[1][2]
    samples=[]
    for s in np.arange(0,a.length,1.):
        u=a.interpolate(s)
        v=q.interpolate(q.project(u))
        p=sh.LineString([u,v]).interpolate(.5,normalized=True)
        samples.append([float(u.distance(v)),reserve.contains(p),blocked.contains(p)])
    assert samples and all(r[1] or r[2] for r in samples)
    result=dict(owner=area,location='Blue Gray Pkwy, C314, VGIN divided / elevated',center=[-1489,-1318],
        bounds=list(box.bounds),links=[dict(id=i,name=v['name'],profile=v['profile'],owners=v['owners']) for i,v,g in pair],
        direction_deg=round(float(np.degrees(theta)),2),heading_strength=quality,distances_m=[min(r[0] for r in samples),max(r[0] for r in samples)],
        midpoint_probes=len(samples),median_hits=sum(r[1] for r in samples),median_exposed_m2=round(accessible.intersection(reserve).area,2),
        masks_m2={k:round(g.area,2) for k,g in shapes.items()},trunk_conflicts=int((eligible&(deck|road|median)).sum()),
        date_note='Roads06 estimates, plan VGIN 2026 Q3 CC0. Overpass geometry from Phase 4C.',
        interpretation='Plan-view veto only. Elevated decks and ground below are unresolved. No trunks, finishes or UE delivery.')
    save(dest/'report.json',result)
    chart=np.full((*x.shape,3),[231,231,222],np.uint8)
    for k,col in [('terrain',[172,195,162]),('median',[185,134,192]),('rail',[121,79,65]),
                  ('building',[80,76,70]),('walk',[218,200,170]),('road',[65,79,95]),('deck',[243,165,43])]:
        chart[mask(shapes[k])]=col
    im=Image.fromarray(chart)
    im.save(dest/'plan.png')
    print(result)
if __name__=='__main__':diagnostic()
