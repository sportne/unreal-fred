"""Render the automatic C2 estimate with the installed terrain material contract."""
import json
from landscape3_ground import *
from landscape_ground_finish import BOUNDS,noise

PIX=8


def field(a):
    return np.asarray(Image.fromarray(a.astype(np.float32)).resize(
        (a.shape[1]*PIX,a.shape[0]*PIX),Image.Resampling.BICUBIC))


def finish(target=OUT):
    validate()
    data=dict(np.load(OUT/'ground.npz'))
    meta=read(OUT/'decisions.json')
    west,south,east,north=read(AERIAL.with_suffix('.json'))['bounds_en_m']
    l,b,r,t=BOUNDS['C2']
    dims=(north-south,east-west)
    H,W=(v*PIX for v in dims)
    x=west+(np.arange(W,dtype=np.float32)[None,:]+.5)/PIX
    y=north-(np.arange(H,dtype=np.float32)[:,None]+.5)/PIX
    site=sites()['C2']
    walls=footprint('C2',site)
    terrain=read(GEO)['terrain']
    p=sh.polygons(triangles(terrain)[np.array(terrain['material'])=='Terrain',:,:2])
    ground=sh.union_all(p[sh.intersects(p,site)])
    # Pad only at the separate street material. Actual walls are independently protected.
    safe=site.buffer(-.71/PIX).difference(walls.buffer(.71/PIX))
    safe=safe.intersection(ground.buffer(.45,quad_segs=3))
    sh.prepare(safe)
    cover=sh.contains_xy(safe,x,y)
    is_c2=data['area']=='C2'
    row=np.int32(north-data['y'][is_c2])
    col=np.int32(data['x'][is_c2]-west)
    labels=np.zeros(dims,np.uint8)
    labels[row,col]=data['class_id'][is_c2]
    _,nearest=nd.distance_transform_edt(labels==0,return_indices=True)
    labels=labels[tuple(nearest)]
    old=np.zeros(dims,np.uint8)
    old[row,col]=data['initial_class_id'][is_c2]
    base=np.zeros((H,W,3),np.float32)
    for k,color in [(1,[80,105,74]),(2,[87,84,64]),(3,[103,113,79]),(4,[82,103,74])]:
        weight=field(nd.gaussian_filter((labels==k).astype(np.float32),.78))
        for i,c in enumerate(color):base[:,:,i]+=weight*c
    seed=np.random.default_rng(109)
    rng=noise(seed,H,W,0)*2+noise(seed,H,W,PIX*.24)*2.3
    patches=field(noise(seed,*dims,2.8))
    wear=field(nd.gaussian_filter(np.isin(old,[0,4]).astype(np.float32),.75))
    base[:,:,0]+=wear*8
    base[:,:,1]-=wear*2
    for k,gain in enumerate([5.5,4.7,3.7]):base[:,:,k]+=patches*gain+rng
    # Smooth a half-metre inference grid, then threshold it again to preserve a
    # crisp finish. The softened band is <0.2m at a straight exposed edge.
    def weight(kind):
        polys=[sh.geometry.shape(e['polygon']) for e in meta['controls']['C2'] if e['finish']==kind]
        mask=sh.union_all(polys)
        sh.prepare(mask)
        raw=sh.contains_xy(mask,x,y).astype(np.float32)
        smooth=nd.gaussian_filter(raw,PIX*(.47 if kind=='asphalt' else .32))
        return np.clip((smooth-.5)*7+.5,0,1)
    road=weight('asphalt')
    walk=weight('concrete')
    paved=np.maximum(road,walk)
    shoulder=nd.maximum_filter(paved,size=3)-paved
    theta=np.radians(meta['algorithm']['theta_deg'])
    u=x*np.cos(theta)+y*np.sin(theta)
    v=y*np.cos(theta)-x*np.sin(theta)
    seam=7*np.clip(1-np.minimum(np.abs(u%2.25-1.125),np.abs(v%1.8-.9))/.095,0,1)
    for k in range(3):
        channel=base[:,:,k]
        channel+=road*([98,98,97][k]+2.9*patches+.9*rng-channel)
        channel+=walk*([137,133,124][k]+1.8*patches+.65*rng-seam-channel)
        channel-=shoulder*10
    # Counter light fallback filtering on the ground side only, leaving all
    # wall texels at zero alpha. No displacement, geometry or collision edits.
    sh.prepare(walls)
    contact=nd.gaussian_filter(sh.contains_xy(walls,x,y).astype(np.float32),PIX*.22)
    for k in range(3):base[:,:,k]-=contact*54
    tile=np.empty(((t-b)*PIX,(r-l)*PIX,4),np.uint8)
    tile[:]=[151,161,139,0]
    win=tile[(t-north)*PIX:(t-south)*PIX,(west-l)*PIX:(east-l)*PIX]
    win[:,:,:3]=np.clip(base,0,255).astype(np.uint8)
    win[:,:,3]=cover.astype(np.uint8)*255
    assert not np.any(tile[[0,-1],:,3]) and not np.any(tile[:,[0,-1],3])
    Image.fromarray(tile).save(target/'T_Ground_C2.png',compress_level=2)
    rgb=np.where(cover[:,:,None],win[:,:,:3],np.array([151,161,139],np.uint8))
    im=Image.fromarray(rgb)
    im.thumbnail((1024,1280))
    im.save(target/'C2_finish.png')
    info=read(PRIOR/'textures.json')
    info['mask']['C2']=dict(pixels_per_m=PIX,painted_m2=float(cover.sum()/PIX**2),
            source_points=int((is_c2&data['ground']).sum()),guarded_m2=walls.area)
    info['source']='Procedural C2 colors, automatic footprints. C1 retained from Landscape 02.'
    info['hashes']['T_Ground_C2.png']=digest(target/'T_Ground_C2.png')
    info['control_hash']=digest(OUT/'decisions.json')
    info['ground_hash']=digest(OUT/'ground.npz')
    save(target/'textures.json',info)
    print(info['hashes'])


if __name__=='__main__':finish()
