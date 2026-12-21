"""Bake sharp estimated paving over soft 2021 cover. World-space coordinates stay fixed."""
from landscape2_ground_edges import *
from landscape2_ground_map import PALETTE,EXCLUDED,OUTSIDE
from landscape_ground_finish import BOUNDS, noise
from landscape_ground_reference import EXTENTS
from landscape2_ground import digest, nd
from PIL import ImageDraw
import shutil

# Texture control, not an independent observation.
RES = dict(C2=8,C1=16)


def signed_raster(poly,w,h,x0,y1,pix):
    """Supersample original vector edges. A narrow transition hides grid aliasing."""
    im = Image.new('L',(2*w,2*h))
    pen = ImageDraw.Draw(im)
    def xy(ring):
        return [(round((x-x0)*pix*2),round((y1-y)*pix*2)) for x,y in ring.coords]
    for p in sorted(sh.get_parts(poly),key=lambda part:-part.area):
        if p.geom_type!='Polygon': continue
        pen.polygon(xy(p.exterior),fill=255)
        for ring in p.interiors:pen.polygon(xy(ring),fill=0)
    m=np.asarray(im.resize((w,h),Image.Resampling.BOX)).astype(np.float32)/255
    return m


def edge(mask,r):
    """Return anti-aliased boundary after local rounding of sub-metre slivers."""
    v = nd.gaussian_filter(mask,r)
    return np.clip((v-.5)*max(1,r*1.8)+.5,0,1)


def values(a,pix):
    return np.asarray(Image.fromarray(a.astype(np.float32)).resize(
        (a.shape[1]*pix,a.shape[0]*pix),Image.Resampling.BICUBIC))


def finish(area,d,group):
    l,b,r,t=BOUNDS[area]
    x0,y0,x1,y1=EXTENTS[area]
    pix=RES[area]
    use=d['area']==area
    rows=np.int32(y1-d['y'][use])
    cols=np.int32(d['x'][use]-x0)
    dims=(y1-y0,x1-x0)
    h,w=dims[0]*pix,dims[1]*pix
    x=x0+(np.arange(w,dtype=np.float32)[None,:]+.5)/pix
    y=y1-(np.arange(h,dtype=np.float32)[:,None]+.5)/pix
    site=sites()[area]
    walls=footprint(area,site)
    # Keep every active texel fully outside published building projections.
    safe=site.buffer(-.71/pix).difference(walls.buffer(.71/pix))
    sh.prepare(safe)
    inside=sh.contains_xy(safe,x,y)
    if area=='C1':
        # Render only on exposed land. Water and riverbed have independent slots.
        wet=read(ROOT/'Saved/phase4c/c1/blender/publish/current.json')
        water=next(m for m in wet['meshes'] if m['kind']=='water')
        pos=next(i['position'] for i in wet['instances'] if i['mesh']==water['name'])
        parts=sh.polygons((triangles(water)+pos)[:,:,:2])
        shore=sh.union_all(parts[sh.intersects(parts,site)])
        inside &= ~sh.intersects_xy(shore.buffer(.71/pix),x,y)
    else:
        # Reserve the street interior. A small hidden apron is necessary
        # only at the separate paving slot's join with the ground.
        m=read(ROADS/'geo/region/C2.json')['terrain']
        p=sh.polygons(triangles(m)[np.array(m['material'])=='Terrain',:,:2])
        terrain=sh.union_all(p[sh.intersects(p,site)])
        support=terrain.buffer(.45,quad_segs=3)
        sh.prepare(support)
        inside &= sh.contains_xy(support,x,y)
    alpha=inside.astype(np.float32)
    seed=np.random.default_rng(109 if area=='C2' else 213)
    # Continuous grass and litter. Treat old road/roof conflicts as more
    # worn, provisional ground without granting them planting eligibility.
    labels=np.zeros(dims,np.uint8)
    labels[rows,cols]=d['class_id'][use]
    _,indices=nd.distance_transform_edt(labels==0,return_indices=True)
    labels=labels[tuple(indices)]
    old=np.zeros(dims,np.uint8)
    old[rows,cols]=d['initial_class_id'][use]
    base=np.zeros((h,w,3),np.float32)
    for k,color in [(1,[80,106,74]),(2,[90,82,61]),(3,[105,115,80]),(4,[83,104,75]),(5,[119,107,87])]:
        if not np.any(labels==k):continue
        weight=values(nd.gaussian_filter((labels==k).astype(np.float32),.68),pix)
        for i,c in enumerate(color): base[:,:,i]+=weight*c
    rng=noise(seed,h,w,0)*2+noise(seed,h,w,pix*.24)*2.3
    patches=values(noise(seed,*dims,2.8),pix)
    if area=='C2':
        wear=values(nd.gaussian_filter(np.isin(old,[0,4]).astype(np.float32),.75),pix)
        base[:,:,0]+=wear*8
        base[:,:,1]-=wear*2
    else:
        # Feather only the artificial rectangle of the trial. Water edge
        # and interpreted parking limits are independent from this fade.
        dist=np.minimum(np.minimum(x-78,130-x),np.minimum(y-108,156-y))
        transition=np.clip(dist/(4.7+.65*patches),0,1)
        alpha*=transition**2*(3-2*transition)
    for k,gain in enumerate([5.5,4.7,3.7]):base[:,:,k]+=patches*gain+rng
    # Separate estimated surfaces, using a hard-edge kernel. Do not mix
    # normalized grass weights through asphalt or across parking boundaries.
    asphalt,concrete=surfaces(group)
    prior=sh.union_all([g for n,kind,g in group if kind=='hard'])
    surveyed=sh.union_all([g for n,kind,g in group if kind=='asphalt'])
    a=edge(signed_raster(surveyed,w,h,x0,y1,pix),pix*.10)
    # Cadastral-scale 1m remnants can have jagged sides. Use longer
    # smoothing on this uncertain layer only, with a narrow soft margin.
    previous=np.clip((nd.gaussian_filter(signed_raster(prior,w,h,x0,y1,pix),pix*.61)-.36)*4.8+.5,0,1)
    paving=np.maximum(a,previous)
    c=edge(signed_raster(concrete,w,h,x0,y1,pix),pix*.075)
    seam=nd.maximum_filter(np.maximum(paving,c),size=3)-np.maximum(paving,c)
    # Weathered aggregate and restrained joints. Asphalt is darker than
    # concrete. Use the street grid to orient estimated concrete scoring.
    phase=np.minimum(np.abs(((x*2+y)*.447214)%2.25-1.125),
                     np.abs(((y*2-x)*.447214)%1.8-.90))
    scoring=7*np.clip(1-phase/.095,0,1)
    for k in range(3):
        road=[95,96,95][k]+2.9*patches+rng*.91+previous*(1-a)*12
        slab=[137,133,124][k]+1.8*patches+rng*.65-scoring
        color=base[:,:,k]
        color+=paving*(road-color)
        color+=c*(slab-color)
        color-=seam*11
    # Disable the old low-confidence alpha fade at walls. A short dark
    # contact line sits outside the conservative outline safety margin.
    if area=='C2':
        mask=signed_raster(walls,w,h,x0,y1,pix)
        rim=nd.gaussian_filter(mask,pix*.18)
        for k in range(3):base[:,:,k]-=rim*28
    tile=np.empty(((t-b)*pix,(r-l)*pix,4),np.uint8)
    tile[:]=[151,161,139,0]
    win=tile[(t-y1)*pix:(t-y0)*pix,(x0-l)*pix:(x1-l)*pix]
    win[:,:,:3]=np.clip(base,0,255).astype(np.uint8)
    win[:,:,3]=np.rint(255*alpha).astype(np.uint8)
    assert not np.any(tile[[0,-1],:,3]) and not np.any(tile[:,[0,-1],3])
    Image.fromarray(tile).save(OUT/('T_Ground_'+area+'.png'),compress_level=2)
    preview=Image.fromarray(np.uint8(np.clip(base*alpha[:,:,None]+[151,161,139]*(1-alpha[:,:,None]),0,255)))
    preview.thumbnail((1024,1280))
    preview.save(OUT/(area+'_finish.png'))
    return dict(pixels_per_m=pix, painted_m2=int((alpha>0).sum())/pix**2,
                source_points=int((d['class_id'][use]>0).sum()),guarded_m2=float(walls.area))


def bake():
    data=dict(np.load(OUT/'ground.npz'))
    hand=paths(data)
    stats={area:finish(area,data,hand[area]) for area in BOUNDS}
    shutil.copyfile(BASE/'T_Ground_Grain.png',OUT/'T_Ground_Grain.png')
    hashes={f.name:digest(f) for f in OUT.glob('T_Ground_*.png')}
    save(OUT/'textures.json',dict(bounds=BOUNDS,hashes=hashes,mask=stats,
         review_palette={**dict(zip(CLASS,PALETTE)), 'concrete':[180,176,165]},
         excluded=EXCLUDED,outside=OUTSIDE,source='Original procedural detail and inferred finishes. See decisions.json.'))
    print(hashes,flush=True)


if __name__=='__main__':
    bake()
