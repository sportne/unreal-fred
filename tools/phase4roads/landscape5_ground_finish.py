"""Generate 8 px/m surface masks only, no model geometry or grading changes."""
from landscape5_ground import *
from landscape_ground_finish import KEY,noise,grain
from PIL import ImageDraw

PIX=8
M=128*PIX
def upscale(array):
    return np.asarray(Image.fromarray(array.astype('f')).resize((M,M),Image.Resampling.BICUBIC))


def bake(target,name,row,d,geo):
    l,b,r,t=row['bounds']
    use=d['site']==name
    x=l+(np.arange(M)[None,:]+.5)/PIX
    y=t-(np.arange(M)[:,None]+.5)/PIX
    def cut(g):
        sh.prepare(g)
        return sh.contains_xy(g,x,y)
    def mask(k):return d[k][use].reshape(128,128)
    labels=mask('class_id')
    raw=mask('lulc')
    a=mask('ground')
    # Separate walk/road slots own these surfaces. Do not touch water,
    # buildings, decks or rail even by the corner of a painted pixel.
    veto=sh.union_all([geo[k] for k in ['building','water','deck','rail']])
    area=sh.box(l,b,r,t).buffer(-.71/PIX).difference(veto.buffer(.71/PIX))
    safe=cut(area)
    hard=cut(geo['hard'])
    # Protect true unknowns. Fill only narrow registration offsets at street
    # and roof edges or subcell soil next to a differently owned street slot.
    hold=(labels==0)&a
    dist,nearest=nd.distance_transform_edt(labels==0,return_indices=True)
    infer=hold&np.isin(raw,[20,21,23,24])&(dist<=1.01)&(nd.distance_transform_edt(a)<=1.5)
    # Existing unconfirmed 22/25 cells retain base finish outside the lot.
    active=((labels!=0)|infer|(~a&(dist<=1.45)))&~np.isin(raw,[0,10,11,12,13,14])
    final=labels[tuple(nearest)]
    weights=[]
    for j in [1,2,3,4,5]:
        weights.append(upscale(nd.gaussian_filter((final==j).astype('f'),.79)))
    seed=np.random.default_rng(192+sum(map(ord,name)))
    scatter=noise(seed,M,M,0)*2.7+noise(seed,M,M,1.8)*2.0
    changes=upscale(noise(seed,128,128,2.5))*4+upscale(noise(seed,128,128,6))*3
    base=np.zeros((M,M,3),np.float32)
    for w,rgb in zip(weights,[(80,106,74),(87,83,61),(109,115,79),(86,103,73),(117,107,84)]):
        for i,v in enumerate(rgb):base[:,:,i]+=w*v
    wet=upscale(nd.gaussian_filter(np.isin(raw,[50,51,52,53,54]).astype('f'),1.))
    edge=nd.gaussian_filter(cut(geo['building']).astype('f'),.22*PIX)
    for i,c in enumerate([1,.93,.72]):
        base[:,:,i]+=scatter+changes*c-wet*[7,3,4][i]-52*edge
    lot=np.clip((nd.gaussian_filter(hard.astype('f'),.44*PIX)-.5)*7+.5,0,1)
    for i in range(3):
        base[:,:,i]+=lot*(98+changes*.55+scatter*.72-base[:,:,i])
    evidence=np.clip(upscale(nd.gaussian_filter(active.astype('f'),.68))*1.35,0,1)
    gate=lambda a:a.repeat(PIX,0).repeat(PIX,1)
    confidence=np.maximum(evidence,lot)*safe
    confidence[gate(np.isin(raw,[0,10,11,12,13,14]))]=0
    confidence[gate(hold&~infer)&~hard]=0
    # Paired carriageway centerlines enclose a continuous reserved median.
    # Extend the existing soft finish over registration disagreements only
    # inside its modeled soil. This never changes classification or planting.
    median_count=0
    if not geo['median'].is_empty:
        blocked=sh.union_all([geo[k] for k in ('walk','road','hard')]).buffer(.71/PIX)
        median=cut(geo['median'].difference(blocked))&safe
        supported=np.isin(labels,[1,2,3])&mask('median')
        dist=nd.distance_transform_edt(~supported)
        valid=gate(np.isin(raw,[20,22,23,25,26,27,37,40,41,43,44]))
        if supported.any():
            fill=median&valid
            blend=np.clip((8-upscale(dist))/3,0,1)
            median_count=int((fill&(confidence<blend)).sum())
            confidence[fill]=np.maximum(confidence[fill],blend[fill])
    # Fade the pilot itself, with no hard axis-aligned cut on adjacent land.
    rim=np.minimum(np.minimum(x-l,r-x),np.minimum(y-b,t-y))
    transition=np.clip((rim-.85+.35*changes/5)/6,0,1)
    confidence*=transition**2*(3-2*transition)
    confidence[rim<.65]=0
    rgba=np.empty((M,M,4),np.uint8)
    rgba[:,:,:3]=np.clip(base,0,255).astype(np.uint8)
    rgba[:,:,3]=np.round(255*confidence).astype(np.uint8)
    assert not rgba[[0,-1],:,3].any() and not rgba[:,[0,-1],3].any()
    Image.fromarray(rgba).save(target/f'T_Ground_{name}.png',compress_level=2)
    rgb=base*confidence[:,:,None]+np.array([152,161,139])*(1-confidence[:,:,None])
    im=Image.fromarray(np.clip(rgb,0,255).astype(np.uint8))
    im.resize((512,512),Image.Resampling.LANCZOS).save(target/f'{name}_finish.png')
    chart=KEY[gate(labels)]
    chart[~gate(a)]=(54,63,70)
    chart[hard]=KEY[4]
    chart[cut(geo['water'])]=(87,152,183)
    chart[cut(geo['building'])|cut(geo['road'])|cut(geo['walk'])]=(54,63,70)
    chart[cut(geo['median'])&gate(a)]=(165,131,176)
    Image.fromarray(chart).resize((512,512),Image.Resampling.LANCZOS).save(target/f'{name}_map.png')
    return dict(inferred_edge_centers=int(infer.sum()),inferred_median_texels=median_count,
                alpha_texels=int((rgba[:,:,3]>0).sum()),
                pixels_per_m=PIX,mask_m2=round(float((rgba[:,:,3]>0).sum()/PIX**2),3))

def finish(target=OUT):
    info=read(OUT/'ground.json')
    for f,h in info['hashes'].items():assert digest(OUT/f)==h
    data=dict(np.load(OUT/'ground.npz'))
    clips=read(OUT/'vetoes.json')
    result={}
    for name,row in SITES.items():
        geo={k:sh.geometry.shape(p) for k,p in clips[name].items()}
        result[name]=bake(target,name,row,data,geo)
        print(name,result[name],flush=True)
    grain(target)
    names=[f'T_Ground_{n}.png' for n in [*SITES,'Grain']]
    save(target/'textures.json',dict(mask=result,bounds={n:r['bounds'] for n,r in SITES.items()},
       owners={n:r['area'] for n,r in SITES.items()},inputs=info['hashes'],
       review_palette=dict(zip(CLASS,KEY.tolist()),excluded=[54,63,70],water=[87,152,183],median=[165,131,176]),
       hashes={f:digest(target/f) for f in names},source='Procedural colors. No photo pixels.'))
if __name__=='__main__':finish()
