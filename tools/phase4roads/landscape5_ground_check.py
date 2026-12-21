"""Independent audit of five clips plus deterministic replay into temporary storage."""
from landscape5_ground_finish import *
from tempfile import TemporaryDirectory
from pathlib import Path
import landscape5_ground as gen

def check():
    meta=read(OUT/'ground.json')
    pins=meta['inputs']
    labels=dict(np.load(OUT/'ground.npz'))
    plan=read(PLAN)
    textures=read(OUT/'textures.json')
    for f,h in textures['hashes'].items():assert digest(OUT/f)==h
    for owner,pin in pins['owners'].items():
        assert digest(ROADS/f'geo/region/{owner}.json')==pin['grades']
        assert digest(ROOT/plan['areas'][owner]['input'])==pin['publication']
    result=dict(sites={},orientation={})
    test=sh.box(-40,-40,40,40)
    for degrees in [0,25,55]:
        line=rotate(sh.LineString([(-25,0),(25,0)]),degrees,origin=(0,0))
        theta,w,_=street_frame([('test',line)],test)
        error=(np.degrees(theta)-degrees+45)%90-45
        assert abs(error)<.001 and w>.999
        result['orientation'][degrees]=round(float(np.degrees(theta)),4)
    _,confidence,median=street_frame([],test)
    assert confidence==0 and median.is_empty and not supports_lots(confidence)
    result['no_road_hold']=True
    straight=sh.LineString([(-25,0),(25,0)])
    for angle in [40,45,90]:
        # Equal support at 45 degrees cancels in the modulo-90 model. A
        # perpendicular pair is a coherent street grid and should pass.
        pair=[('a',straight),('b',rotate(straight,angle,origin=(0,0)))]
        _,weight,_=street_frame(pair,test)
        accept=supports_lots(weight)
        assert accept==(angle==90)
        result.setdefault('conflict',{})[angle]=dict(strength=round(weight,4),allow_lots=accept)
    groups=read(SAVED/'phase4c/c3/blender/publish/manifest.json')['groups']
    global_pub=read(SAVED/'phase4c/c3/blender/publish/C399/current.json')
    geo=read(OUT/'vetoes.json')
    for name,row in SITES.items():
        use=labels['site']==name
        site=sh.box(*row['bounds'])
        expanded=site.buffer(15,join_style=2)
        neighbors=[n for n,v in groups.items() if n!=row['area'] and n!='C399' and expanded.intersects(sh.box(*v['bounds']))]
        assert not neighbors,(name,neighbors)
        assert expanded.distance(sh.box(-500,-500,500,500))>0
        foreign={}
        for m in global_pub['meshes']:
            xyz=next(i['position'] for i in global_pub['instances'] if i['mesh']==m['name'])
            foreign[m['kind']]=len(clipped(triangles(m)+xyz,expanded))
        assert not foreign.get('bridge_structure',0)
        base=dict(np.load(BASE/f'sites/{name}.npz'))
        extra=BASE/f'trees/inputs/{name}.npz'
        assert digest(extra)==meta['sites'][name]['extra_sha']
        from_geo={k:sh.geometry.shape(v) for k,v in geo[name].items()}
        danger=sh.union_all([union(base[k]) for k in ['building','deck','water','rail']]+
                            [union(np.load(extra).get('building',np.empty((0,3,3))))])
        hard=from_geo['hard']
        excluded=sh.union_all([danger,union(base['road']),union(base['walk']),from_geo['median']])
        assert hard.intersection(excluded).area<1.e-6
        assert not np.any(use&labels['eligible']&(labels['median']|labels['hardscape']|~labels['ground']))
        assert not np.any(use&labels['eligible']&(labels['clearance']<1.5))
        alpha=np.asarray(Image.open(OUT/f'T_Ground_{name}.png'))[:,:,3]
        j,i=np.where(alpha>0)
        l,b,r,t=row['bounds']
        x,y=l+(i+.5)/PIX,t-(j+.5)/PIX
        close=danger.buffer(.2)
        sh.prepare(close)
        near=sh.intersects_xy(close,x,y)
        a=.5/PIX
        cells=sh.box(x[near]-a,y[near]-a,x[near]+a,y[near]+a)
        sh.prepare(danger)
        touch=cells[sh.intersects(danger,cells)]
        overlap=float(sh.area(sh.intersection(touch,danger)).sum())
        assert overlap<1.e-7
        assert not np.any(np.isin(labels['lulc'][use].reshape(128,128)[j//PIX,i//PIX],[0,10,11,12,13,14]))
        assert not np.any(alpha[:5]) and not np.any(alpha[-5:]) and not np.any(alpha[:,:5]) and not np.any(alpha[:,-5:])
        stats=dict(overlay_overlap_m2=overlap,road_median_lot_overlap_m2=hard.intersection(excluded).area,
            foreign_owners=neighbors,global_context_faces=foreign,painted_texels=len(i),
            median_eligible=int(np.sum(use&labels['eligible']&labels['median'])),
            median_ground=int(np.sum(use&labels['ground']&labels['median'])))
        result['sites'][name]=stats
        print(name,stats,flush=True)
    with TemporaryDirectory(dir=OUT) as temp:
        try:
            gen.OUT=Path(temp)
            gen.build()
            for f in ['ground.npz','decisions.json','vetoes.json']:
                assert digest(OUT/f)==digest(gen.OUT/f),f
            finish(gen.OUT)
            assert read(gen.OUT/'textures.json')==textures
        finally:gen.OUT=OUT
    result.update(repeated_masks=True,repeated_textures=True,hashes=textures['hashes'])
    save(OUT/'ground_check.json',result)
    print('PASS',flush=True)
if __name__=='__main__':check()

