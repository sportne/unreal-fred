"""Sample a common bounded world field independently on each overlapping page."""
from landscape6_ground import *
from landscape_ground_finish import grain,KEY

N=1024
PITCH=6
CORE=128*PITCH
PAD=(N-CORE)//2
SEAM=SITES['North']['bounds'][1]
BOUNDS=[*SITES['South']['bounds'][:2],*SITES['North']['bounds'][2:]]
BLEND=4.

def domain(name):
    l,b,r,t=SITES[name]['bounds']
    pad=PAD/PITCH
    return [l-pad,b-pad,r+pad,t+pad]

def field(ix,iy,freq,seed):
    # Bounded, integer-addressed 2D value noise. No rolling RNG, per-tile
    # normalization, wrapping or arbitrary angular offsets at an inner edge.
    def sample(x,y):
        v=(x*1619+y*31337+seed*1013).astype('i8')&0x7fffffff
        v=((v>>13)^v)*1274126177&0x7fffffff
        v=((v>>17)^v)*1103515245&0x7fffffff
        return v.astype('f')/1073741824.-1
    q,x=np.divmod(ix,freq)
    p,y=np.divmod(iy,freq)
    u=(x/freq).astype('f')
    v=(y/freq).astype('f')
    u=u*u*(3-2*u)
    v=v*v*(3-2*v)
    return ((1-u)*sample(q,p)+u*sample(q+1,p))*(1-v)+((1-u)*sample(q,p+1)+u*sample(q+1,p+1))*v

def bake(name,target,d,vetoes):
    wl,wb,wr,wt=BOUNDS
    own=SITES[name]['bounds']
    # A 25 m source margin covers the 21 1/3 m texture border and the full
    # 3 m Gaussian footprint at the far end. Clip only at the trial exterior.
    high=min(wt,own[3]+25)
    low=max(wb,own[1]-25)
    k=(d['y']>low)&(d['y']<high)
    idx=(high-d['y'][k]).astype(int)
    jdx=(d['x'][k]-wl).astype(int)
    assert np.unique(idx*128+jdx).size==(high-low)*128==k.sum()
    def input_grid(key):
        a=np.zeros((high-low,128),dtype=d[key].dtype)
        a[idx,jdx]=d[key][k]
        return a
    labels=input_grid('class_id')
    raw=input_grid('lulc')
    # This bounded test has no pavement or unknown/held cells. Refuse an
    # unvalidated urban run until the same shared-edge ownership tests exist.
    assert input_grid('ground').all() and np.isin(labels,[2,3]).all()
    ix=own[0]*PITCH-PAD+np.arange(N)[None,:]
    iy=own[3]*PITCH+PAD-1-np.arange(N)[:,None]
    x=(ix+.5)/PITCH
    y=(iy+.5)/PITCH
    def interpolate(a):
        # Explicit integer pixel origins prevent a local floating-point
        # phase change between north and south windows.
        i=(high*PITCH-iy-.5)/PITCH-.5
        j=(ix-wl*PITCH+.5)/PITCH-.5
        src=nd.gaussian_filter(a.astype('f'),.81,radius=3,mode='nearest')
        return nd.map_coordinates(src,np.broadcast_arrays(i,j),order=1,mode='nearest')
    trees=interpolate(labels==2)
    wet=interpolate(np.isin(raw,[50,51,52,53,54]))
    delta=sum(field(ix,iy,freq,seed)*scale for freq,seed,scale in
              [(1,201,4.2),(3,202,3.),(12,203,4.),(39,204,6.),(94,205,4.)])
    rgba=np.zeros((N,N,4),np.uint8)
    for c,(a,b) in enumerate([(109,87),(115,83),(79,61)]):
        color=a+(b-a)*trees+[1.,.9,.73][c]*delta-[7.,3.,4.][c]*wet
        rgba[:,:,c]=np.clip(color,0,255).astype('u1')
    blocked=sh.union_all([sh.geometry.shape(shape) for page in vetoes.values() for cat,shape in page.items()
                          if cat in ('building','water','deck','rail','walk','road')])
    safe=sh.box(*BOUNDS).buffer(-.71/PITCH).difference(blocked.buffer(.71/PITCH))
    sh.prepare(safe)
    protected=~sh.contains_xy(safe,x,y)
    # Only the perimeter of the two-page preview fades. Across the internal
    # edge BOTH textures retain full alpha through their entire shared border.
    rim=np.minimum(np.minimum(x-wl,wr-x),np.minimum(y-wb,wt-y))
    alpha=np.clip((rim-.5)/5.5,0,1)
    alpha[protected]=0
    rgba[:,:,3]=np.rint(255*alpha*alpha*(3-2*alpha)).astype('u1')
    f=target/f'T_Ground_{name}.png'
    Image.fromarray(rgba).save(f,compress_level=2)
    crop=rgba[PAD:-PAD,PAD:-PAD]
    a=crop[:,:,3:]/255.
    rgb=crop[:,:,:3]*a+(1-a)*np.array([152,161,139])
    Image.fromarray(np.uint8(rgb)).resize((512,512),Image.Resampling.LANCZOS).save(target/f'{name}_finish.png')
    src=d['site']==name
    Image.fromarray(KEY[d['class_id'][src].reshape(128,128)]).resize((512,512),Image.Resampling.NEAREST).save(target/f'{name}_map.png')
    return dict(physical_pixels=N,core_pixels=CORE,guard_pixels=PAD,pixels_per_m=PITCH,
                alpha_texels=int((crop[:,:,3]>0).sum()),source_rows=high-low)

def finish(target=OUT,source=OUT,order=('North','South')):
    meta=read(source/'ground.json')
    assert all(digest(source/f)==h for f,h in meta['hashes'].items())
    d=dict(np.load(source/'ground.npz'))
    vetoes=read(source/'vetoes.json')
    results={name:bake(name,target,d,vetoes) for name in order}
    grain(target)
    names=[f'T_Ground_{n}.png' for n in [*SITES,'Grain']]
    info=dict(mask=results,bounds={n:domain(n) for n in SITES},core_bounds=BOUNDS,
        owners={k:row['area'] for k,row in SITES.items()},inputs=meta['hashes'],
        hashes={f:digest(target/f) for f in names},seam_n=SEAM,half_blend_m=BLEND,
        review_palette=dict(zip(CLASS,KEY.tolist())),source='Procedural world-coordinate colors. NAIP is review only.')
    save(target/'textures.json',info)
    print(results,info['hashes'])
if __name__=='__main__':finish()
