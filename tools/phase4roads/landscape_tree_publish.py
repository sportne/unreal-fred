"""Freeze an editable list and replace overlapping whole C2 proxy crowns on the preview only."""
from landscape_tree import (np, sh, math, OUT, ROOT, sites, field, digest, save, read, evidence, refresh,
                            Image, ImageDraw, ImageFont, ASSETS, Counter)


def check(trees,d):
    assert trees and len({t['id'] for t in trees})==len(trees)
    cells={(x,y):i for i,(x,y) in enumerate(zip(d['x'],d['y']))}
    nearest=1e9
    for k,t in enumerate(trees):
        x,y=t['x'],t['y']
        i=cells[(x,y)]
        assert d['eligible'][i] and t['area']==d['area'][i]=='C2'
        assert abs(d['z'][i]-t['z'])<.0001
        radius,h,trunk=ASSETS[t['mesh'].removeprefix('SM_Fred_')]
        w,b,up=t['scale']
        assert w==b and .75<w<=1.55 and .97<=up<=1.86 and math.isfinite(t['yaw_deg'])
        assert abs(radius*w-t['radius_m'])<.001 and abs(trunk*w-t['trunk_m'])<.001
        assert t['radius_m']+.29<d['clearance'][i] and t['hits']>=5
        for other in trees[:k]:
            dist=math.hypot(other['x']-x,other['y']-y)
            assert dist>4.69 and dist > .89*(t['radius_m']+other['radius_m'])
            nearest=min(nearest,dist)
    return dict(nearest_m=round(nearest,3),min_crown_margin_m=round(min(t['clearance_m']-t['radius_m'] for t in trees),3))


def replace(trees):
    src=ROOT/'Saved/phase4c/c2/blender/publish/current.json'
    pub=read(src)
    m,=[m for m in pub['meshes'] if m['kind']=='trees']
    assert m['name']=='SM_WP_C2_trees_pass'
    assert [i['position'] for i in pub['instances'] if i['mesh']==m['name']]==[[0,0,0]]
    site=sites()['C2']
    crowns=sh.union_all([sh.Point(t['x'],t['y']).buffer(t['radius_m']+.1) for t in trees])
    faces=np.asarray(m['vertices'])[m['faces']]
    keep=np.ones(len(faces),bool)
    old=[]
    for o in m['objects']:
        sl=slice(o['start'],o['start']+o['count'])
        geom=sh.MultiPoint(faces[sl,:,:2].reshape(-1,2)).convex_hull
        overlap=geom.intersection(site).area
        if overlap<=0 and not geom.intersects(crowns):
            continue
        remove=site.covers(geom.centroid) or geom.intersects(crowns)
        if remove:
            keep[sl]=False
        old.append(dict(id=o['id'],polygon=list(geom.exterior.coords),removed=bool(remove),
                        inside_m2=round(overlap,2),outside_m2=round(geom.area-overlap,2)))
    assert keep.any() and (~keep).any()
    spec=dict(mesh=m['name'],source_sha=digest(src),original=len(faces),retained=int(keep.sum()),
              vertices=faces[keep].reshape(-1,3).tolist(),old=old)
    save(OUT/'proxy.json',spec)
    return old


def plan(trees,d,old):
    w,h=1080,1290
    img=Image.new('RGB',(w,h),'#f5f1e8')
    draw=ImageDraw.Draw(img)
    def px(x,y):return round(536+(x+365)*3.7),round(673-(y-234)*3.7)
    def font(n):return ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',n)
    draw.text((38,19),'Charles Street   /   tree placement study',fill='#172f2a',font=font(35))
    draw.text((40,71),f'{len(trees)} estimated trees   ·   2021 mapped crowns and 2022 heights   ·   North ↑',fill='#30443e',font=font(22))
    for x,y,code,ground,finish in zip(d['x'],d['y'],d['lulc'],d['ground'],d['class_id']):
        if x>0:continue
        color=['#e0ddd5','#dbe3bd','#b9cd99','#c4cc98','#ddd0b9'][finish] if ground else '#b6b4b0'
        if code in (23,24,25,26,41):color='#abc6a8' if ground else '#9baea6'
        draw.rectangle([px(x-.5,y+.5),px(x+.5,y-.5)],fill=color)
    for o in old:
        draw.line([px(x,y) for x,y in o['polygon']],fill='#b05d39' if o['removed'] else '#817568',width=2)
    for t in trees:
        x,y=t['x'],t['y']
        r=t['radius_m']
        draw.ellipse([px(x-r,y+r),px(x+r,y-r)],fill='#44765b' if 'BroadTree' in t['mesh'] else '#74a15f',outline='#295341')
        a,b=px(x,y)
        draw.ellipse([a-2,b-2,a+2,b+2],fill='#fcf7dc')
    draw.text((40,1227),'Dark green   broad     •     Light green   upright     •     Rust outlines   retired proxies',fill='#294a3e',font=font(22))
    img.save(OUT/'plan.png')


def publish():
    d, meta = field()
    candidates=read(OUT/'candidates.json')
    editable=OUT/'authored.json'
    if not editable.exists():
        save(editable,candidates)
    current=read(editable)
    assert current['grades']=={k:v['grade_revision'] for k,v in meta['areas'].items()}
    assert current['ground']==meta['sha256']
    trees=current['placements']
    refresh(trees,evidence(d))
    stats=check(trees,d)
    old=replace(trees)
    plan(trees,d,old)
    stats.update(placements=len(trees),by_mesh=dict(Counter(r['mesh'] for r in trees)),
                 by_mode=dict(Counter(r['placement'] for r in trees)),
                 removed=[o['id'] for o in old if o['removed']],
                 retained_edge=[o['id'] for o in old if not o['removed']],
                 hold='C1 Chatham bank, no confirmed bases. No placement or canopy removal.',
                 uncertainty='All bases inferred. Projection checks use C2 building masses, verify doorway access in level.',
                 authored=digest(editable),proxy=digest(OUT/'proxy.json'))
    save(OUT/'placements.json',current)
    save(OUT/'audit.json',stats)
    print(stats)

if __name__=='__main__':
    publish()
