"""Offline two-page seam audit, including mip and float32 world UV emulation.
Box-filter mips model a reference sampler. Actual compressed UE samples require
the integrated captures. Run from project root after the 06 ground and finish.
"""
from landscape6_ground_finish import *
from pathlib import Path
from tempfile import TemporaryDirectory

def bilinear(mip,x,y,bounds):
    # The importer offsets local EN metres after the UE centimetre Y flip.
    l,b,r,t=bounds
    def q(a):return np.asarray(a,dtype=np.float32)
    north=(q(-100*y)+q(100*t))*q(1/(100*(r-l)))
    east=(q(100*x)+q(-100*l))*q(1/(100*(r-l)))
    rc=np.broadcast_arrays(north*len(mip)-.5,east*len(mip)-.5)
    return np.stack([nd.map_coordinates(channel,rc,order=1,mode='nearest')
                     for channel in np.moveaxis(mip,-1,0)],axis=-1)

def mip_test(pages,info):
    l,b,r,t=BOUNDS
    # Include quarter-pixel offsets over 128 m of seam, plus both blend ends.
    x=l+(np.arange(CORE*2)[None,:]+.5)/(2*PITCH)
    y=np.r_[np.linspace(-BLEND,BLEND,49),-.0001,.0001][:,None]+SEAM
    w=np.clip((SEAM+BLEND-y)/(2*BLEND),0,1)[:,:,None]
    assert np.max(w)==1 and np.min(w)==0
    a,b=[p.astype('f') for p in pages]
    stats=[]
    for level in range(11):
        shared=(2*PAD)>>level
        if shared:
            assert np.array_equal(a[-shared:],b[:shared]),level
        values=[bilinear(image,x,y,info['bounds'][name]) for name,image in zip(['North','South'],[a,b])]
        merged=values[0]*(1-w)+values[1]*w
        difference=float(abs(values[0]-values[1]).max())
        jump=float(abs(merged[-2]-merged[-1]).max())
        if level<=7:assert difference<.2,(level,difference)
        assert jump<.25,(level,jump)
        stats.append(dict(mip=level,identical_rows=shared,max_page_delta_8bit=round(difference,5),
                          max_cross_seam_delta_8bit=round(jump,5)))
        if level==10:break
        size=len(a)//2
        a,b=[img.reshape(size,2,size,2,4).mean(axis=(1,3)) for img in (a,b)]
    return stats

def audit():
    meta=read(OUT/'ground.json')
    info=read(OUT/'textures.json')
    src=meta['inputs']
    assert src['sites']==read(BASE/'sites/sites.json')==SITES
    assert all(digest(OUT/f)==h for f,h in {**info['hashes'],**info['inputs']}.items())
    assert digest(ROADS/'geo/region/C320.json')==src['owners']['C320']['grades']
    assert digest(ROOT/read(PLAN)['areas']['C320']['input'])==src['owners']['C320']['publication']
    data=dict(np.load(OUT/'ground.npz'))
    assert data['x'].size==np.unique(np.stack((data['x'],data['y']),axis=1),axis=0).shape[0]==2*128**2
    assert np.logical_not(data['eligible']&np.isin(data['lulc'],[27,51])).all()
    x=np.linspace(BOUNDS[0],BOUNDS[2],2049)
    y=np.full_like(x,SEAM)
    heights=[]
    pages=[]
    obstacles=[]
    for name in SITES:
        cache=BASE/f'sites/{name}.npz'
        assert digest(cache)==src['clips'][name]
        tri=dict(np.load(cache))
        heights.append(terrain_z(tri['soil'],x,y))
        obstacles.extend(union(v) for k,v in tri.items() if k!='soil')
        inputs=BASE/f'trees/inputs/{name}.npz'
        assert digest(inputs)==meta['sites'][name]['extra_sha']
        obstacles.append(union(np.load(inputs).get('building',np.empty((0,3,3)))))
        pages.append(np.asarray(Image.open(OUT/f'T_Ground_{name}.png')))
    assert np.isfinite(heights).all()
    dz=float(np.max(abs(heights[0]-heights[1])))
    assert dz<1.e-7
    exclusion=sh.union_all(obstacles)
    overlap=0.
    for name,a in zip(SITES,pages):
        l,b,r,t=domain(name)
        j,i=np.where(a[:,:,3]>0)
        x=l+(i+.5)/PITCH
        y=t-(j+.5)/PITCH
        q=.5/PITCH
        assert x.min()-q>=BOUNDS[0] and x.max()+q<=BOUNDS[2]
        assert y.min()-q>=BOUNDS[1] and y.max()+q<=BOUNDS[3]
        near=sh.intersects_xy(exclusion.buffer(.32),x,y)
        cells=sh.box(x[near]-q,y[near]-q,x[near]+q,y[near]+q)
        overlap+=float(sh.area(sh.intersection(cells,exclusion)).sum())
    assert overlap==0
    # Common interior remains opaque. Exterior preview fade only applies at
    # side limits and world Y endpoints, six metres from the outer edges.
    assert np.array_equal(pages[0][CORE:],pages[1][:2*PAD])
    assert (pages[1][:2*PAD,PAD+6*PITCH:-PAD-6*PITCH,3]==255).all()
    physical=mip_test(pages,info)
    print(physical,flush=True)
    with TemporaryDirectory(dir=OUT) as tmp:
        folder=Path(tmp)
        build(folder)
        finish(folder,folder,order=('South','North'))
        assert read(folder/'textures.json')==info
        assert read(folder/'ground.json')==meta
        for name in SITES:
            for suffix in ['map','finish']:
                file=f'{name}_{suffix}.png'
                assert digest(folder/file)==digest(OUT/file)
    strip=np.vstack([tex[PAD:-PAD,PAD:-PAD] for tex in pages])
    Image.fromarray(strip).save(OUT/'joined.png')
    Image.fromarray(strip[CORE-108:CORE+108]).save(OUT/'seam.png')
    result=dict(hashes=info['hashes'],source_hashes=info['inputs'],overlap_m2=overlap,
       shared_rgba_pixels=N*2*PAD,identical_shared_rows=2*PAD,samples_across_mip=CORE*2,
       seam_n=SEAM,shared_seam_grade_samples=2049,height_delta_m=dz,fully_opaque_intersection=True,
       mask_repeat=True,reverse_order_texture_repeat=True,bounded_source_rows_per_page=153,
       eligible_boundary_centers=int(np.sum(data['eligible']&(abs(data['y']-SEAM)<1))),
       mips=physical,method='Box mips, float32 UE centimetre UV, bilinear clamp across 8 m blend. RGBA8 units, no BC7. Crossing comparison spans 0.2mm.')
    save(OUT/'ground_check.json',result)
    print('PASS')
if __name__=='__main__':audit()
