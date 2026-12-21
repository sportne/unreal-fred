"""World-aligned colors on an independently sampled 2x2 block of pages."""
from landscape7_ground import *
from landscape_ground_finish import grain,KEY
from landscape6_ground_finish import N,PITCH,CORE,PAD,BLEND,field

def domain(name):
    l,b,r,t=SITES[name]['bounds']
    pad=PAD/PITCH
    return [l-pad,b-pad,r+pad,t+pad]

def bake(name,target,d,vetoes):
    wl,wb,wr,wt=BOUNDS
    own=SITES[name]['bounds']
    # Integer sample centers and fixed halos. The 25m bound includes 128/6 m
    # texture guard plus 3m filter support and a half-metre interpolation step.
    left=max(wl,own[0]-25)
    low=max(wb,own[1]-25)
    right=min(wr,own[2]+25)
    high=min(wt,own[3]+25)
    k=(d['y']>low)&(d['y']<high)&(d['x']>left)&(d['x']<right)
    idx=(high-d['y'][k]).astype(int)
    jdx=(d['x'][k]-left).astype(int)
    assert np.unique(idx*(right-left)+jdx).size==(high-low)*(right-left)==k.sum()
    def input_grid(key):
        a=np.zeros((high-low,right-left),dtype=d[key].dtype)
        a[idx,jdx]=d[key][k]
        return a
    labels=input_grid('class_id')
    raw=input_grid('lulc')
    hold=(input_grid('ground')&(labels==0))|np.isin(raw,[0,10,11,12,13,14])
    ix=own[0]*PITCH-PAD+np.arange(N)[None,:]
    iy=own[3]*PITCH+PAD-1-np.arange(N)[:,None]
    x=(ix+.5)/PITCH
    y=(iy+.5)/PITCH
    # Explicit bilinear interpolation using world-aligned integer offsets keeps
    # fractional phases bit-identical at all four borders and the corner.
    i,fy=np.divmod(2*(high*PITCH-iy)-1-PITCH,2*PITCH)
    j,fx=np.divmod(2*(ix-left*PITCH)+1-PITCH,2*PITCH)
    u=fx.astype('f')/(2*PITCH)
    v=fy.astype('f')/(2*PITCH)
    ii=lambda a:np.clip(a,0,high-low-1)
    jj=lambda a:np.clip(a,0,right-left-1)
    def interpolate(a):
        src=nd.gaussian_filter(a.astype('f'),.73,radius=3,mode='nearest')
        return ((1-u)*src[ii(i),jj(j)]+u*src[ii(i),jj(j+1)])*(1-v)+(
                (1-u)*src[ii(i+1),jj(j)]+u*src[ii(i+1),jj(j+1)])*v
    def inside(g):
        sh.prepare(g)
        return sh.contains_xy(g,x,y)
    def collect(owners):
        return sh.union_all([sh.geometry.shape(shape) for page in vetoes.values()
                             for cat,shape in page.items() if cat in owners])
    trees=interpolate(labels==2)
    rough=interpolate(labels==3)
    wet=interpolate(np.isin(raw,[50,51,52,53,54]))
    delta=sum(field(ix,iy,freq,seed)*scale for freq,seed,scale in
              [(1,201,4.2),(3,202,3.),(12,203,4.),(39,204,6.),(94,205,4.)])
    rgba=np.zeros((N,N,4),np.uint8)
    hard=collect(['hard'])
    paved=sum(inside(hard.buffer(a,quad_segs=2)).astype('f') for a in [-.12,-.055,0.,.055,.12])/5
    for c,(grass,leaf,herb) in enumerate([(80,87,109),(106,83,115),(74,61,79)]):
        color=grass+(leaf-grass)*trees+(herb-grass)*rough+[1.,.9,.73][c]*delta-[7.,3.,4.][c]*wet
        color+=paved*(98+.74*delta-color)
        rgba[:,:,c]=np.clip(color,0,255).astype('u1')
    veto=collect(PROTECTED)
    safe=sh.box(*BOUNDS).buffer(-.71/PITCH).difference(veto.buffer(.71/PITCH))
    # Keep full ground cells held where the source is ambiguous. Interpolate
    # the exposed side so unconfirmed historical strips have no hard steps.
    held=hold[ii(high-iy//PITCH-1),jj(ix//PITCH-left)]
    confidence=np.clip(1-interpolate(hold)*6,0,1)
    confidence[held|~inside(safe)]=0
    rim=np.minimum(np.minimum(x-wl,wr-x),np.minimum(y-wb,wt-y))
    alpha=np.clip((rim-.5)/5.5,0,1)
    alpha=np.minimum(alpha,confidence)
    rgba[:,:,3]=np.rint(255*alpha*alpha*(3-2*alpha)).astype('u1')
    Image.fromarray(rgba).save(target/f'T_Ground_{name}.png',compress_level=2)
    crop=rgba[PAD:-PAD,PAD:-PAD]
    a=crop[:,:,3:]/255.
    rgb=crop[:,:,:3]*a+(1-a)*np.array([152,161,139])
    Image.fromarray(np.uint8(rgb)).resize((512,512),Image.Resampling.LANCZOS).save(target/f'{name}_finish.png')
    src=d['site']==name
    chart=KEY[d['class_id'][src].reshape(128,128)]
    chart[~d['ground'][src].reshape(128,128)]=(54,63,70)
    Image.fromarray(chart).resize((512,512),Image.Resampling.NEAREST).save(target/f'{name}_map.png')
    return dict(physical_pixels=N,core_pixels=CORE,guard_pixels=PAD,pixels_per_m=PITCH,
          alpha_texels=int((crop[:,:,3]>0).sum()),source_rows=high-low,source_columns=right-left)

def finish(target=OUT,source=OUT,order=tuple(SITES)):
    meta=read(source/'ground.json')
    assert all(digest(source/f)==h for f,h in meta['hashes'].items())
    d=dict(np.load(source/'ground.npz'))
    vetoes=read(source/'vetoes.json')
    results={name:bake(name,target,d,vetoes) for name in order}
    grain(target)
    names=[f'T_Ground_{n}.png' for n in [*SITES,'Grain']]
    info=dict(mask=results,bounds={n:domain(n) for n in SITES},core_bounds=BOUNDS,
        owners={k:row['area'] for k,row in SITES.items()},inputs=meta['hashes'],
        hashes={f:digest(target/f) for f in names},seam_n=SEAM[1],seam_e=SEAM[0],half_blend_m=BLEND,
        review_palette=dict(zip(CLASS,KEY.tolist()),excluded=[54,63,70]),source='Procedural world-coordinate colors. NAIP is review only.')
    save(target/'textures.json',info)
    print(results,info['hashes'])
if __name__=='__main__':finish()
