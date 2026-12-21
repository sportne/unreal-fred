"""Bake the proposed surface colors and a separate review key. No imagery enters the material."""
from landscape_ground import OUT, ROOT, ROADS, CLASS, read, save, digest, np, nd, Image, sh, sites, triangles
from landscape_ground_reference import EXTENTS

BOUNDS = dict(C2=(-640,-24,-128,488), C1=(72,100,136,164))
COLORS = np.array([[151,161,139],[82,108,76],[91,88,68],[105,117,81],[115,114,112],[151,137,112]],np.float32)
KEY = np.array([[234,168,80],[153,195,111],[53,107,80],[179,180,76],[136,143,158],[194,164,131]],np.uint8)


def noise(rng,h,w,scale):
    # Tile smoothly across the shared detail texture.
    n = rng.standard_normal((h,w),dtype=np.float32)
    if scale:
        n = nd.gaussian_filter(n,scale,mode='wrap')
    return n/n.std()


def grain(target):
    rng = np.random.default_rng(207)
    n = 512
    a = noise(rng,n,n,0)*6 + noise(rng,n,n,.8)*4 + noise(rng,n,n,3)*2
    # Short flecks of different lengths break up repeated noise.
    for dx,dy in [(1,2),(-2,1),(1,0)]:
        pulse = rng.standard_normal((n,n))*(rng.random((n,n))<.025)
        for i in range(3):
            a += np.roll(pulse,(dx*i,dy*i),axis=(0,1))*(9-i)
    im = Image.fromarray(np.uint8(np.clip(187+a,100,245)))
    im.convert('RGB').save(target/'T_Ground_Grain.png')


def footprint(area, site):
    """Projected buildings screen the ground independently from installed road slots."""
    report = read(ROADS/'geo/region'/(area+'_report.json'))
    pub = ROOT/report['source']
    assert digest(pub) == read(ROADS/'plan/region.json')['areas'][area]['sha256']
    source = read(pub)
    pos = {i['mesh']:i['position'] for i in source['instances']}
    parts = []
    for mesh in source['meshes']:
        if mesh['kind'].startswith('building'):
            polys = sh.polygons((triangles(mesh)+pos[mesh['name']])[:,:,:2])
            valid = polys[sh.area(polys)>1e-5]
            parts.extend(valid[sh.intersects(site,valid)])
    return sh.union_all(parts)


def edge_finish(area,d,use,rows,cols,grid,pix):
    """A rendered transition does not change class evidence or tree eligibility."""
    base = grid.repeat(pix,0).repeat(pix,1)
    if area!='C2':
        return base,0,0,np.zeros_like(base,dtype=bool)
    terrain = read(ROADS/'geo/region/C2.json')['terrain']
    walks = np.isin(terrain['material'],['SiteSlab','SiteBrick'])
    paving = sh.polygons(triangles(terrain)[walks,:,:2])
    points = sh.points(d['x'][use],d['y'][use])
    dist = np.full(len(points),np.inf)
    (ii,_),dd = sh.STRtree(paving).query_nearest(points,all_matches=False,max_distance=1.,return_distance=True)
    dist[ii] = dd
    # A 2021 road label can reach past the actual back of a newer walk.
    # Only infer on exposed ground next to a classified cell and within 1m
    # of a walk. Never scatter there or revise the surveyed class.
    road = d['ground'][use] & np.isin(d['lulc'][use],[20,23]) & (dist<=1)
    touch = nd.binary_dilation(grid>0)[rows,cols]
    extension = np.zeros_like(grid)
    extension[rows[road & touch],cols[road & touch]]=1
    # On cells centered inside a walk the soil can still occupy a triangle
    # behind the modeled edge. Paving has its own slot, so let the soil
    # texture end under it. A hole at the center of each covered cell
    # makes the bilinear sampler draw pale spots along the exposed edge.
    walk = (dist==0) & ~d['ground'][use]
    extension[rows[walk],cols[walk]]=2
    ex = extension.repeat(pix,0).repeat(pix,1)
    distance, indices = nd.distance_transform_edt(base==0,return_indices=True)
    add = (ex>0)&(distance<=pix)
    base[add]=base[indices[0][add],indices[1][add]]
    return base,int((add&(ex==1)).sum()),int((add&(ex==2)).sum()),ex==2


def paint(area,d,target):
    l,b,r,t = BOUNDS[area]
    use = d['area']==area
    x,y = d['x'][use],d['y'][use]
    c = d['class_id'][use]
    j,i = np.int32(t-y),np.int32(x-l)
    pix = 4 if area=='C2' else 8
    context = np.full((t-b,r-l,3),[232,235,232],np.uint8)
    context[j,i] = np.where(d['ground'][use,None],KEY[c],[54,63,70])
    x0,y0,x1,y1=EXTENTS[area]
    context = context[t-y1:t-y0,x0-l:x1-l]
    Image.fromarray(context).resize(((x1-x0)*4,(y1-y0)*4),Image.Resampling.NEAREST).save(target/(area+'_map.png'))
    h,w = (y1-y0)*pix,(x1-x0)*pix
    rng = np.random.default_rng(851+int(area[1]))
    spots = noise(rng,h,w,pix*1.25)*5 + noise(rng,h,w,pix*.38)*3 + noise(rng,h,w,0)*2
    macro = noise(rng,h,w,pix*3.5)
    shade = np.tile(COLORS[0],(h,w,1))
    alpha = np.zeros((h,w),np.uint8)
    cols = np.int32(x-x0)
    rows = np.int32(y1-y)
    grid = np.zeros((y1-y0,x1-x0),np.uint8)
    grid[rows,cols] = c
    # Color transitions preserve hard boundaries. The stock road and walk
    # sections already have distinct slots and never sample this material.
    active,road_added,walk_added,walk = edge_finish(area,d,use,rows,cols,grid,pix)
    site = sites()[area]
    walls = footprint(area,site)
    # Reserve the diagonal from a sample to the far corner of its texel.
    margin = .71/pix
    safe = site.buffer(-margin).difference(walls.buffer(margin))
    sh.prepare(safe)
    row,col = np.where(active>0)
    inside = sh.contains_xy(safe,x0+(col+.5)/pix,y1-(row+.5)/pix)
    active[row[~inside],col[~inside]] = 0
    # Smooth normalized class weights in metres, including across differently
    # colored organic and hard surfaces. Gate coverage after interpolation.
    shade.fill(0)
    density = np.zeros((h,w),np.float32)
    amplitude = np.zeros_like(density)
    for idx in np.unique(active[active>0]):
        weight = nd.gaussian_filter((active==idx).astype(np.float32),pix*.53)
        density += weight
        amplitude += weight*(.38 if idx==4 else .86)
        shade += weight[:,:,None]*COLORS[idx]
    shade += amplitude[:,:,None]*(spots[:,:,None]+macro[:,:,None]*np.array([5,4,3],np.float32))
    shade /= np.maximum(density[:,:,None],1e-6)
    shade[density<.002] = COLORS[0]
    # Feather toward the original terrain on unresolved margins. Avoid
    # drawing cream islands at the edge of separately rendered walk slots.
    confidence = np.clip((density-.26)/.53,0,1)
    if walk_added:
        confidence[nd.maximum_filter(walk,size=pix+1)] = 1
    alpha[active>0] = np.uint8(255*(.18+.82*confidence[active>0]))
    tile = np.empty(((t-b)*pix,(r-l)*pix,4),np.uint8)
    tile[:]=[151,161,139,0]
    window = tile[(t-y1)*pix:(t-y0)*pix,(x0-l)*pix:(x1-l)*pix]
    window[:,:,:3]=np.clip(shade,0,255)
    window[:,:,3]=alpha
    held = (c==0)&~(d['ground'][use]&np.isin(d['lulc'][use],[20,23]))&~walk[rows*pix,cols*pix]
    assert np.all(window[rows[held]*pix+pix//2,cols[held]*pix+pix//2,3]==0)
    assert not np.any(tile[[0,-1],:,3]) and not np.any(tile[:,[0,-1],3])
    Image.fromarray(tile).save(target/('T_Ground_'+area+'.png'))
    return dict(pixels_per_m=pix, guarded_m2=float((~inside).sum()/pix**2),
                road_transition_before_guards_m2=road_added/pix**2,
                walk_edge_before_guards_m2=walk_added/pix**2,
                painted_m2=int(inside.sum())/pix**2, source_points=int((c>0).sum()))


def bake(target=OUT):
    target.mkdir(exist_ok=True,parents=True)
    grain(target)
    data = dict(np.load(OUT/'ground.npz'))
    stats = {area:paint(area,data,target) for area in BOUNDS}
    hashes = {f.name:digest(f) for f in target.glob('T_Ground_*.png')}
    save(target/'textures.json',dict(bounds=BOUNDS,hashes=hashes,mask=stats,review_palette=dict(zip(CLASS,KEY.tolist())),
        excluded=[54,63,70],outside=[232,235,232],source='Original procedural detail and inferred USGS LULC finishes. See ground.json.'))
    print(hashes)

if __name__=='__main__':
    bake()
