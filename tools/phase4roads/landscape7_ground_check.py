"""Check four ground pages without opening Unreal. CPU box mips are a reference,
not the engine's BC7, temporal filtering or streaming behavior."""
from landscape7_ground_finish import *
from landscape6_ground_check import bilinear
from tempfile import TemporaryDirectory
from pathlib import Path

PAIRS=[('NW','NE','x'),('SW','SE','x'),('NW','SW','y'),('NE','SE','y')]
KEYS=['NW','NE','SW','SE']

def line(a,axis,count):
    l,b,r,t=SITES[a]['bounds']
    if axis=='x':return np.full(count,r,dtype=float),np.linspace(b,t,count)
    return np.linspace(l,r,count),np.full(count,b,dtype=float)

def mips(pages,info):
    out=[]
    images={k:v.astype('f') for k,v in pages.items()}
    for lev in range(11):
        width=2*PAD>>lev
        delta=jump=corner=0.
        def sample(x,y):
            def f(v):return np.asarray(v,dtype='f')
            w=np.clip((f(x*100)+f(100*(BLEND-SEAM[0])))*f(1/(2*BLEND*100)),0,1)[...,None]
            s=np.clip((f(-y*100)+f(100*(BLEND+SEAM[1])))*f(1/(2*BLEND*100)),0,1)[...,None]
            samples={n:bilinear(images[n],x,y,info['bounds'][n]) for n in KEYS}
            north=samples['NW']*(1-w)+samples['NE']*w
            south=samples['SW']*(1-w)+samples['SE']*w
            return samples,north*(1-s)+south*s
        for a,b,axis in PAIRS:
            p,q=images[a],images[b]
            if axis=='x':p,q=p.swapaxes(0,1),q.swapaxes(0,1)
            if width:assert np.array_equal(p[-width:],q[:width]),(a,b,lev)
            x,y=line(a,axis,1537)
            # Include both edges of each blend, oblique subpixel probes and
            # a 0.2 mm crossing to distinguish color texture from a step.
            s=np.r_[np.linspace(-BLEND,BLEND,17),-.0001,.0001][:,None]
            x,y=(x+s,y[None,:]) if axis=='x' else (x[None,:],y+s)
            samples,merge=sample(x,y)
            delta=max(delta,float(np.max(abs(samples[a]-samples[b]))))
            jump=max(jump,float(np.max(abs(merge[-2]-merge[-1]))))
        samples,_=sample(*np.meshgrid(np.linspace(-4,4,41)+SEAM[0],np.linspace(-4,4,41)+SEAM[1]))
        corner=float(np.max(np.ptp(np.stack(list(samples.values())),axis=0)))
        _,c=sample(*np.meshgrid(SEAM[0]+np.array([-.0001,.0001]),SEAM[1]+np.array([-.0001,.0001])))
        cj=float(np.ptp(c.reshape(-1,4),axis=0).max())
        if lev<=7:assert delta<.25 and corner<.25,(lev,delta,corner)
        # A 0.2mm crossing of even an abrupt veto edge should change less
        # than one 8-bit step at this texture pitch.
        assert jump<1 and cj<1,(lev,jump,cj)
        out.append(dict(level=lev,equal_rows=width,max_raw_delta=round(delta,5),
              corner_raw_delta=round(corner,5),max_seam_jump=round(jump,5),corner_jump=round(cj,5)))
        if lev<10:
            size=N>>(lev+1)
            images={n:z.reshape(size,2,size,2,4).mean(axis=(1,3)) for n,z in images.items()}
    return out

def audit():
    info=read(OUT/'textures.json')
    meta=read(OUT/'ground.json')
    src=meta['inputs']
    assert src['sites']==read(BASE/'sites/sites.json')==SITES
    assert all(digest(OUT/f)==h for f,h in {**info['hashes'],**info['inputs']}.items())
    assert digest(ROADS/'geo/region/C320.json')==src['owners']['C320']['grades']
    assert digest(ROOT/read(PLAN)['areas']['C320']['input'])==src['owners']['C320']['publication']
    assets=read(SAVED/'phase4c/c3/blender/publish/manifest.json')['groups']
    test=sh.box(*BOUNDS).buffer(15,join_style=2)
    assert not [k for k,g in assets.items() if k not in ('C320','C399') and sh.box(*g['bounds']).intersects(test)]
    data=dict(np.load(OUT/'ground.npz'))
    assert data['x'].size==np.unique(np.stack((data['x'],data['y']),axis=1),axis=0).shape[0]==256**2
    assert not np.any(data['eligible']&(np.isin(data['lulc'],[27,51])|data['hardscape']|~data['ground']))
    assert not np.any(data['eligible']&(data['clearance']<1.5))
    hold=np.zeros((256,256),bool)
    wl,wb,wr,wt=BOUNDS
    hold[np.int32(wt-data['y']),np.int32(data['x']-wl)]=data['ground']&(data['class_id']==0)
    clips,pages,exclude={},{},[]
    for name in KEYS:
        cache=BASE/f'sites/{name}.npz'
        assert digest(cache)==src['clips'][name]
        tri=clips[name]=dict(np.load(cache))
        exclude.extend(union(v) for k,v in tri.items() if k in PROTECTED)
        inputs=BASE/f'trees/inputs/{name}.npz'
        assert digest(inputs)==meta['sites'][name]['extra_sha']
        exclude.append(union(np.load(inputs).get('building',np.empty((0,3,3)))))
        pages[name]=np.asarray(Image.open(OUT/f'T_Ground_{name}.png'))
    veto=sh.union_all(exclude)
    near=veto.buffer(.3)
    sh.prepare(near)
    sh.prepare(veto)
    edges={}
    for a,b,axis in PAIRS:
        x,y=line(a,axis,2049)
        h,g=[terrain_z(clips[n]['soil'],x,y) for n in (a,b)]
        assert np.array_equal(np.isnan(h),np.isnan(g))
        dz=float(np.nanmax(abs(h-g)))
        assert dz<1.e-6
        unavailable=sh.intersects_xy(veto,x,y)
        assert not np.any(~np.isfinite(h)&~unavailable)
        edges[a+'-'+b]=dict(samples=len(x),blocked=int(unavailable.sum()),height_gap=dz)
    print(edges,flush=True)
    overlap=0.
    for name,z in pages.items():
        l,b,r,t=domain(name)
        j,i=np.where(z[:,:,3]>0)
        x=l+(i+.5)/PITCH
        y=t-(j+.5)/PITCH
        q=.5/PITCH
        assert x.min()-q>=wl and x.max()+q<=wr
        assert y.min()-q>=wb and y.max()+q<=wt
        assert not hold[np.int32(wt-y),np.int32(x-wl)].any()
        candidate=sh.intersects_xy(near,x,y)
        cells=sh.box(x[candidate]-q,y[candidate]-q,x[candidate]+q,y[candidate]+q)
        hits=cells[sh.intersects(veto,cells)]
        overlap+=float(sh.area(sh.intersection(hits,veto)).sum())
    assert overlap<1.e-8
    # Interior masks share byte-identical data. Check opacity specifically
    # in the 8 x 8 m corner and along all four exposed seams away from guards.
    corners=[pages['NW'][CORE:,CORE:],pages['NE'][CORE:,:2*PAD],
             pages['SW'][:2*PAD,CORE:],pages['SE'][:2*PAD,:2*PAD]]
    assert all(np.array_equal(p,corners[0]) for p in corners)
    radius=int(BLEND*PITCH)
    mid=corners[0][PAD-radius:PAD+radius,PAD-radius:PAD+radius,3]
    assert np.min(mid)==255
    level=mips(pages,info)
    print(level,flush=True)
    joined=np.vstack([np.hstack([pages[a][PAD:-PAD,PAD:-PAD],pages[b][PAD:-PAD,PAD:-PAD]]) for a,b in [('NW','NE'),('SW','SE')]])
    # Exposed samples farther than four cells from any hold or geometry
    # must not accidentally receive the exterior fade at an internal seam.
    guard=nd.binary_dilation(hold,iterations=6)
    for a,b,axis in PAIRS:
        x,y=line(a,axis,769)
        x,y=x[:-1]+.5/PITCH,y[:-1]-.5/PITCH
        x=np.clip(x,wl+.1,wr-.1)
        y=np.clip(y,wb+.1,wt-.1)
        row,col=((wt-y)*PITCH).astype(int),((x-wl)*PITCH).astype(int)
        free=~guard[row//PITCH,col//PITCH]&~sh.intersects_xy(near,x,y)
        free&=(x>=wl+6)&(x<=wr-6)&(y>=wb+6)&(y<=wt-6)
        assert np.all(joined[row[free],col[free],3]==255)
        edges[a+'-'+b]['opaque_samples']=int(free.sum())
    with TemporaryDirectory(dir=OUT) as tmp:
        folder=Path(tmp)
        build(folder,order=KEYS[::-1])
        finish(folder,folder,order=KEYS[::-1])
        assert read(folder/'textures.json')==info
        assert read(folder/'ground.json')==meta
    Image.fromarray(joined).save(OUT/'joined.png')
    Image.fromarray(corners[0]).save(OUT/'corner.png')
    Image.fromarray(joined[CORE-144:CORE+144]).save(OUT/'seam.png')
    result=dict(hashes=info['hashes'],source_hashes=info['inputs'],overlap_m2=overlap,
       shared_rgba_per_pair=N*2*PAD,shared_corner_rgba=4*PAD*PAD,corner_alpha_min=int(mid.min()),
       edges=edges,held_centers=int(hold.sum()),held_hits=0,four_way_center=SEAM,
       reversed_mask_repeat=True,reversed_texture_repeat=True,bounded_input_shape=[153,153],
       mip_probes_per_edge=1537,mips=level,method='Box mips and float32 UE centimetre UV. RGBA8 units without BC7. 8m linear blends. Crossing probes span 0.2mm.')
    save(OUT/'ground_check.json',result)
    print('PASS')
if __name__=='__main__':audit()
