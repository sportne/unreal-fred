"""Automatic C2 surface inference. No Landscape 02 C2 edge guides or classifications.

From project root, run landscape3_ground.py, landscape3_ground_map.py,
landscape3_ground_finish.py and landscape3_ground_check.py in that order.
Only the last step invokes landscape3_ground_compare.py against the 02 estimates.
Keep the 02 bank and locked tree locations fixed. C2_auto.png is the old baseline.
"""
from pathlib import Path
from landscape_ground import (ROOT,SAVED,ROADS,OUT as INITIAL,SOURCE,DIGEST,ORIGIN,
    np,sh,nd,pyproj,CLASS,read,save,digest,Image,sites,triangles,sample_lulc)
from landscape_ground_finish import footprint
from scipy.spatial import cKDTree
from shapely.affinity import rotate
import shutil

OUT=SAVED/'landscape3/ground'
PRIOR=SAVED/'landscape2/ground'
TREE=PRIOR.parent/'trees/placements.json'
AERIAL=INITIAL/'C2_naip.jpg'
PILOT=ROADS/'plan/pilot.json'
GEO=ROADS/'geo/region/C2.json'
PUB=SAVED/'phase4c/c2/blender/publish/current.json'
PINS={
    SOURCE:DIGEST,
    INITIAL/'ground.npz':'b42ab547e87cc7236995948e77e0387049b8b4f7dc145cbc901b18aca592f035',
    AERIAL:'3a4b84ba57c43c8df2f8043ab66328411e7b180c1af5c956749ca4222937a4b3',
    TREE:'30d7c23bb440707183311bad2e60d7ca359fb1457f41eba5a0db30c78959453c',
    PILOT:'ed2b4e747aa9f31cc9af5917ae738e916de69ae4c577d9d5abfc8d83090bdaaa',
    GEO:'f8ab8e6f85212b47c8a18fede3df78c3210a6162bb9f0948c71f04f4e1f39863',
    PUB:'adc0fefbd9afa551927a0d4039875919b2e5e0bc0b34f4cee5677cd67cb60864',
}
STEP=.5
CLEAR=1.5
REFERENCE_PINS={
    AERIAL.with_suffix('.json'):'9150b22bf5b3bd89d02b1627663bf206c85de815e4de3f1f4fcedfcd57e46d0e',
    PRIOR/'ground.npz':'8d9c1e91d6a104c1713ab093d7614cfe015a4f8036eb9d2b6a35ba680f0babf1',
    PRIOR/'decisions.json':'a90b26a9a0bd5596f458a3e7b2333160b1362937d05af112ca72806d570c0f31',
}


def validate(pins=None):
    if pins is None:pins={**PINS,**REFERENCE_PINS}
    for path,h in pins.items():
        if digest(path)!=h: raise ValueError('Refresh inputs first: '+str(path))


def heading():
    """Length-weighted circular mean of the participating block edges modulo 90 degrees."""
    d=read(PILOT)
    ids=sorted(set(sum(d['pilot_blocks'],[])))
    v=np.concatenate([np.diff(d['links'][str(i)]['xy'],axis=0) for i in ids])
    z=v[:,0]+1j*v[:,1]
    return float(np.angle((abs(z)*np.exp(4j*np.angle(z))).sum())/4)


def nearby(a,metres):
    return nd.distance_transform_edt(~a)*STEP<=metres


def fill(x,h,w):
    return nd.minimum_filter(nd.maximum_filter(x,(h,w)),(h,w))


def opening(x,h,w):
    return nd.maximum_filter(nd.minimum_filter(x,(h,w)),(h,w))


def bridge(mask,target,cells):
    """Fill between a supported patch and a target, never target to target."""
    gaps=np.zeros_like(mask)
    for axis in (0,1):
        for sign in (-1,1):
            front=mask
            for gap in range(1,cells+1):
                front=np.roll(front,sign,axis)&~target
                far=np.roll(target,-sign,axis)
                gap_end=front&far
                for i in range(gap):gaps|=np.roll(gap_end,-i*sign,axis)
    return gaps


def boxes(rows,x0,y0,theta):
    # First merge runs along each row, then dissolve their shared boundaries.
    dr,dc=np.where(np.diff(np.pad(rows,((0,0),(1,1))).astype('i1'),axis=1))
    if not len(dr):return sh.Polygon()
    y=y0+STEP*dr[::2]
    parts=sh.box(x0+STEP*dc[::2],y,x0+STEP*dc[1::2],y+STEP)
    shape=sh.union_all(parts).simplify(.01)
    return rotate(shape,theta,origin=(0,0),use_radians=True)


def classify():
    validate()
    theta=heading()
    site=sites()['C2']
    walls=footprint('C2',site)
    mesh=read(GEO)['terrain']
    tri=triangles(mesh)
    material=np.array(mesh['material'])
    def union(mask):
        p=sh.polygons(tri[mask,:,:2])
        return sh.union_all(p[sh.intersects(p,site)])
    soil=union(material=='Terrain')
    walks=union(np.isin(material,['SiteSlab','SiteBrick']))
    x0,y0,x1,y1=rotate(site,-theta,origin=(0,0),use_radians=True).bounds
    x0,y0=np.floor([x0-8,y0-8])
    a,b=np.meshgrid(np.arange(x0+STEP/2,x1+8,STEP),np.arange(y0+STEP/2,y1+8,STEP))
    x,y=np.cos(theta)*a-np.sin(theta)*b,np.sin(theta)*a+np.cos(theta)*b
    for g in [site,soil,walks,walls]:sh.prepare(g)
    block=sh.contains_xy(site,x,y)
    walk=sh.contains_xy(walks,x,y)&block
    roof=sh.contains_xy(walls,x,y)
    land=sh.contains_xy(soil,x,y)&block&~roof
    stems=[t for t in read(TREE)['placements'] if t['area']=='C2']
    assert len(stems)==116
    # Square reservations aligned to street axes avoid circular holes in pavement.
    stems_uv=np.array([(t['x'],t['y']) for t in stems])@np.array([
        [np.cos(theta),-np.sin(theta)],[np.sin(theta),np.cos(theta)]])
    distance=cKDTree(stems_uv).query(np.column_stack([a.ravel(),b.ravel()]),p=np.inf)[0].reshape(x.shape)
    allowed=distance>CLEAR+STEP/2
    u,v=pyproj.Transformer.from_crs(ORIGIN,5070,always_xy=True).transform(x,y)
    code=sample_lulc(np.asarray(Image.open(SOURCE)),u,v)
    # 2023 NAIP chroma can reinforce a candidate, never identify a driveway by itself.
    # Treat the shaded parts as inconclusive. Use the logged comparison frame.
    meta=read(AERIAL.with_suffix('.json'))
    assert meta['sha256']==PINS[AERIAL]
    west,south,east,north=meta['bounds_en_m']
    photo=np.asarray(Image.open(AERIAL),dtype=np.float32)
    h,w=photo.shape[:2]
    coords=np.stack(((north-y)*h/(north-south)-.5,(x-west)*w/(east-west)-.5))
    r,g,blue=[nd.map_coordinates(photo[:,:,i],coords,order=1,mode='nearest') for i in range(3)]
    valid=(x>west)&(x<east)&(y>south)&(y<north)
    gray=valid&(g>93)&(g-r<9)&(g-blue<12)
    green=valid&(g-r>9)&(g-blue>10)
    hard=np.isin(code,[22,25])&land
    # Distinguish visible vacant road margins and canopy conflicts from hard interiors.
    enhanced=land&allowed&((hard&~green) | (hard&nearby(hard&~green,1.2)) |
              (gray&nearby(hard,1.25)&~np.isin(code,[40,41])))
    # Close short gaps with directional filters. An uncovered active wall can never
    # join two yards: split at the true wall projection before component analysis.
    candidate=(fill(enhanced,3,7)|fill(enhanced,7,3))&land&allowed
    # Snap to the back of walks and nearby walls. Padding inside a walk is hidden
    # by its own geometry. Road openings, curb cuts and grade remain unchanged.
    candidate|=bridge(candidate,walk|roof,2)&land&allowed&~green
    # Sidewalk and class-grid registration errors frequently leave parallel
    # strips behind the walk. Require transverse support from the yard or
    # a substantial run of original, unshaded hard surface at a short setback.
    frontage=nearby(walk,4.)
    inward=candidate&~frontage
    supported=np.zeros_like(land)
    for h,w in [(3,1),(1,3)]:
        crossing=opening(inward,h,w)
        support=bridge(crossing,walk,10)
        aligned=opening(hard&gray,h*2+1,w*2+1)
        supported|=support|aligned
    candidate&=~frontage|supported
    # Remove isolated chips. Keep broad areas or a long straight axis with
    # plausible endpoints. Widths refer to visible ground after clipping.
    wide=opening(candidate,7,7)
    slim=opening(candidate,3,13)|opening(candidate,13,3)
    patch=(wide|slim)&land&allowed
    label,n=nd.label(patch)
    result=[]
    stats=dict(theta_deg=float(np.degrees(theta)),grid_m=STEP,components=int(n),dropped=0)
    for i,sl in enumerate(nd.find_objects(label),1):
        hits=label[sl]==i
        m2=hits.sum()*STEP**2
        strong=float(hard[sl][hits].mean())
        # Street-facing and wall-facing support count independently.
        clip=tuple(slice(max(0,j.start-7),j.stop+7) for j in sl)
        rim=nearby(label[clip]==i,2.)
        access=bool(np.any(walk[clip]&rim))
        wall=bool(np.any(roof[clip]&rim))
        if (m2<12 or strong<.25 or (m2<36 and not (access and wall))
                or (not access and m2<90)):
            stats['dropped']+=1
            continue
        # Reach modeled walk and wall edges across short model-to-image gaps.
        p=label[clip]==i
        # Bridge a narrow frontage gap at right angles to the paved boundary.
        # Larger lots tolerate a longer wall-to-walk gap than domestic paths.
        target=walk[clip]|roof[clip]
        snap=3.25 if m2>=350 else 1.75
        ext=bridge(p,target,int(snap/STEP))&allowed[clip]&land[clip]
        shape=fill(p|ext,3,3)&allowed[clip]&land[clip]
        # Remove whiskers from residuals before hidden walk padding.
        shape=opening(shape,3,3)&allowed[clip]
        if m2>=350:
            # A substantial parking area can reach its own edge through
            # a car-width run of neutral aerial tone. Retain green verges.
            lip=bridge(opening(shape,9,9),walk[clip],10)&gray[clip]
            shape|=opening(lip,3,3)&land[clip]&allowed[clip]
            shape=fill(shape,5,5)&land[clip]&allowed[clip]
            shape|=bridge(shape,walk[clip],2)&land[clip]&allowed[clip]
            # Only repair small enclosed voids and short bays flanked by the
            # same large lot. Respect continuous vegetation, walls and stems.
            free=land[clip]&allowed[clip]
            protect=nd.binary_propagation(opening(green[clip],5,5),mask=green[clip])
            holes,_=nd.label(nd.binary_fill_holes(shape)&~shape)
            for h,s in enumerate(nd.find_objects(holes),1):
                zone=holes[s]==h
                if zone.sum()*STEP**2<=16 and (free[s]&~protect[s])[zone].all():
                    shape[s]|=zone
            padded=shape|(walk[clip]&nearby(shape,.75)&allowed[clip])
            bays=(fill(padded,1,15)|fill(padded,15,1))&~shape
            bays&=nearby(walk[clip],4.)&~walk[clip]
            pieces,_=nd.label(bays)
            for h,s in enumerate(nd.find_objects(pieces),1):
                zone=pieces[s]==h
                if zone.sum()*STEP**2<=24 and (free[s]&~protect[s])[zone].all():
                    shape[s]|=zone
        # Fit narrow, elongated features using the dominant street orientation.
        if m2<90 and shape.sum()/shape.size>.08:
            rr,cc=np.where(shape)
            rect=np.zeros_like(shape)
            rect[rr.min():rr.max()+1,cc.min():cc.max()+1]=True
            if shape.sum()/rect.sum()>.74:shape=rect&allowed[clip]&land[clip]
        shape|=walk[clip]&nearby(shape,.75)&allowed[clip]
        poly=boxes(shape,x0+clip[1].start*STEP,y0+clip[0].start*STEP,theta)
        # Straighten shallow raster steps only when the replacement retains
        # the full stem setback and does not reintroduce a disconnected piece.
        simple=poly.simplify(.58)
        if np.min(sh.distance(sh.points([(t['x'],t['y']) for t in stems]),simple))>=CLEAR:
            poly=simple
        kind='asphalt' if m2>=68 else 'concrete'
        for j,part in enumerate(sh.get_parts(poly)):
            if part.area<10:continue
            result.append(dict(id=f'auto_{i:03d}_{j}',finish=kind,polygon=sh.geometry.mapping(part),
                            original_hard_fraction=round(strong,4),adjacent_walk=access,adjacent_wall=wall))
    stats['accepted']=len(result)
    return result,stats


def apply(rows,stats):
    initial=dict(np.load(INITIAL/'ground.npz'))
    # Copy the previous bank without feeding any 02 C2 interpretations to prediction.
    d=dict(np.load(PRIOR/'ground.npz'))
    c2=d['area']=='C2'
    for name,values in initial.items():
        d[name][c2]=values[c2]
    for name in ['class_id','eligible','clearance']:
        d['initial_'+name][c2]=initial[name][c2]
    q=c2&d['ground']
    union=sh.union_all([sh.geometry.shape(r['polygon']) for r in rows])
    dist=sh.distance(sh.points(d['x'][q],d['y'][q]),union)
    d['clearance'][q]=np.minimum(d['initial_clearance'][q],dist)
    d['hardscape'][c2]=False
    d['hardscape'][q]=dist==0
    d['eligible'][q]&=dist>=CLEAR
    labels=d['initial_class_id'][q]
    d['class_id'][q]=np.where(dist==0,4,np.where(np.isin(labels,[0,4]),1,labels))
    locked=read(TREE)['placements']
    for tree in locked:
        idx=np.flatnonzero((d['x']==tree['x'])&(d['y']==tree['y']))
        assert len(idx)==1 and d['eligible'][idx[0]],tree['id']
    controls=dict(C2=rows,C1=read(PRIOR/'decisions.json')['controls']['C1'])
    save(OUT/'decisions.json',dict(controls=controls,algorithm=stats,
        inputs={f.relative_to(ROOT).as_posix():v for f,v in PINS.items()},
        source='USGS Chesapeake Bay 2024 edition 2021 CC0, Roads 06, 116 locked C2 stems. USDA NAIP 2023 public domain for chroma only. No inferred curb cuts.'))
    np.savez_compressed(OUT/'ground.npz',**d)
    meta=read(INITIAL/'ground.json')
    meta['areas']['C1']=read(PRIOR/'ground.json')['areas']['C1']
    meta['areas']['C2'].update(eligible=int(d['eligible'][q].sum()),
        classes={name:int((d['class_id'][q]==i).sum()) for i,name in enumerate(CLASS)})
    meta['evidence']='Automated C2 estimates. A road, canopy or wall conflict never enables planting. C1 retained from Landscape 02.'
    save(OUT/'ground.json',meta)
    for filename in ['C2_naip.jpg','C2_naip.json','C1_naip.jpg','C1_naip.json','T_Ground_C1.png','T_Ground_Grain.png','C1_map.png','C1_auto.png','C2_auto.png']:
        shutil.copyfile(PRIOR/filename,OUT/filename)
    print(stats,meta['areas']['C2']['classes'])


if __name__=='__main__':
    OUT.mkdir(parents=True,exist_ok=True)
    apply(*classify())

