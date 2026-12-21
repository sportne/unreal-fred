"""Four adjoining cells, joint decision over one uninterrupted sample field. Run landscape7_tree_inputs.py before ground generation.
Then run this script. Edit authored.json (seeded once), never candidates.json or
placements.json. Keep each stable ID when moving to another supported peak sample.
Delete by removing the record. Rerun for grade/evidence, proxy and clearance checks.
"""
from collections import Counter
from copy import deepcopy
from functools import lru_cache
import hashlib
import math

from landscape7_tree_inputs import ROOT,BASE,OUT,GROUND,SITES,read,save,digest,np,sh
from landscape2_tree import (ASSETS,CODES,WOODS,cKDTree,obstacles,clearance,hull,
                             dimensions,make_tree)
from landscape2_tree_publish import seat

CACHE=OUT/'inputs'
SEAM=1200
WEST=-600
BOUNDS=(WEST-128,SEAM-128,WEST+128,SEAM+128)
assert set(SITES)=={'NW','NE','SW','SE'}


def owner(p):
    # Points on the axes belong to north/east. Preserve ID across moves.
    return ('N' if p[1]>=SEAM else 'S')+('E' if p[0]>=WEST else 'W')


AREAS=sorted({v['area'] for v in SITES.values()})


def inputs():
    p=read(CACHE/'source.json')
    assert all(digest(CACHE/k)==v for k,v in p['files'].items())
    meta=read(GROUND/'ground.json')
    assert read(BASE/'sites/sites.json')==SITES==meta['inputs']['sites']
    for k,h in meta['hashes'].items():assert digest(GROUND/k)==h
    pins={name:digest(BASE/name) for name in ['sites/sites.json','trees/inputs/source.json',
         'ground/ground.npz','ground/ground.json','ground/vetoes.json','ground/decisions.json']}
    for area in AREAS:
        path=f'Saved/roads6/geo/region/{area}.json'
        assert meta['inputs']['owners'][area]['grades']==p['pins'][path]
    data=dict(np.load(GROUND/'ground.npz'))
    assert set(data['site'])==set(SITES)
    return data,pins


def world(cache,geo,mask):
    # Clip at the drive polygon first. The triangle maximum is a conservative
    # upper bound on the actual pavement plane within each clipped piece.
    polys=[];tops=[];kinds=[]
    def add(p,z,kind):
        polys.extend(p)
        tops.extend(z)
        kinds.extend([kind]*len(p))
    for name,margin in [('building',.55),('road',4.6),('walk',2.4)]:
        if name not in cache:continue
        tri=cache[name]
        add(sh.convex_hull(sh.polygons(tri[:,:,:2])),tri[:,:,2].max(1)+margin,name)
    for name in ['water','rail','deck','median']:
        shapes=sh.get_parts(geo[name])
        add(shapes,[1000.]*len(shapes),name)
    soil=cache['soil']
    surfaces=sh.polygons(soil[:,:,:2])
    tree=sh.STRtree(surfaces)
    drive=sh.get_parts(geo['hard'])
    i,j=tree.query(drive,predicate='intersects')
    add(sh.intersection(drive[i],surfaces[j]),soil[j,:,2].max(1)+3.4,'drive')
    hard=mask['hardscape']&np.isfinite(mask['z'])
    x,y=mask['x'][hard],mask['y'][hard]
    add(sh.box(x-.5,y-.5,x+.5,y+.5),mask['z'][hard]+3.4,'drive')
    return (sh.STRtree(polys),np.array(tops),np.asarray(kinds),None),(tree,soil)


def support(xy,d,cache,name,terrain):
    # High class-1 returns supply height and local maxima, not surveyed trunks.
    a=np.unique(cache.get('high',np.empty((0,3))),axis=0)
    tree=cKDTree(xy)
    dist,ix=tree.query(a[:,:2])
    height=a[:,2]-d['z'][ix]
    wooded=np.isin(d['lulc'],[26]+WOODS)
    ok=(dist<.71)&wooded[ix]&d['ground'][ix]&~d['median'][ix]&~d['hardscape'][ix]&(height>4)&(height<36)
    cloud=a[ok,:2]
    z=height[ok]
    hot=cKDTree(cloud)
    tops=np.zeros(len(xy))
    np.maximum.at(tops,ix[ok],z)
    local=np.flatnonzero(tops>5)
    peaks=[i for i,k in zip(local,hot.query_ball_point(xy[local],3.)) if len(k)>=4 and tops[i]>=z[k].max()]
    eligible=d['eligible']&wooded&~d['hardscape']&~d['median']&np.isfinite(d['z'])
    eligible&=(d['clearance']>=1.5)&(d['class_id']!=0)
    result={}
    # Neither the peak test nor the height neighborhood may be truncated.
    x0,y0,x1,y1=BOUNDS
    def inset(i):
        x,y=xy[i]
        return min(x-x0,y-y0,x1-x,y1-y)
    for peak in sorted(peaks,key=lambda i:-tops[i]):
        if inset(peak)<3.:continue
        possible=[]
        for i in tree.query_ball_point(xy[peak],2.7):
            if not eligible[i] or inset(i)<2.7:continue
            hits=hot.query_ball_point(xy[i],2.7)
            if len(hits)<5:continue
            distance=np.linalg.norm(xy[i]-xy[peak])
            score=min(d['clearance'][i],5)*.3-distance+min(35,len(hits))*.025
            possible.append((-score,i,hits))
        for _,i,hits in sorted(possible)[:3]:
            p=tuple(map(float,xy[i]))
            if p in result:continue
            h=float(np.percentile(z[hits],85))
            if h<5:continue
            idx=terrain[0].query(sh.Point(p),predicate='intersects')
            if not len(idx):continue
            a,b,c=terrain[1][idx[0]]
            n=np.cross(b-a,c-a)
            slope=float(np.linalg.norm(n[:2])/abs(n[2]))
            if slope>.50:continue
            result[p]=dict(site=owner(p),area=SITES[owner(p)]['area'],z=round(float(d['z'][i]),5),
                clearance_m=round(float(d['clearance'][i]),3),class_2021=int(d['lulc'][i]),
                hits=len(hits),p85_m=round(h,2),peak_xy=xy[peak].tolist(),slope=round(slope,4),
                placement='stand' if d['lulc'][i] in WOODS and d['clearance'][i]>5 else 'individual')
    return result,dict(elevated=len(z),peaks=len(peaks),safe_mapped_cells=int(eligible.sum()),supports=len(result))


def variants(t):
    bits=hashlib.sha256(t['id'].encode()).digest()
    h=t['p85_m']
    for tree in ['BroadTree','StreetTree']:
        radius,height,trunk=ASSETS[tree]
        cap=(2.14+bits[5]/460) if tree=='BroadTree' else 1.83
        peak=min(cap,h*(.53 if tree=='BroadTree' else .35)/radius,(t['clearance_m']-1.19)/trunk)
        for frac in [1.,.79,.57]:
            w=round(peak*frac,3)
            if w<.78:continue
            z=round(min(2.8,w*1.72,max(.91,w*.80,h/height*(.94+bits[2]/1900))),3)
            for j in range(6):
                v=round(max(.61,w*(.74 if j%2 else .86+bits[4]/2100)),3)
                yield dict(mesh='SM_Fred_'+tree,scale=[w,v,z],yaw_deg=(bits[1]+j*60)%360)


def place_root(t,terrain):
    dimensions(t)
    # Compare every buried ring vertex with the actual terrain under it.
    gap=seat(t,terrain)
    t['sink_m']=round(max(0.,gap+.018),3)
    return t['sink_m']<=.28


class Site:
    def __init__(self,name,data,geo,prior):
        self.name=name
        self.bounds=sh.box(*BOUNDS)
        # All four caches include a clearance halo. Deduplicate world triangles
        # and include returns across the internal edge in both height tests.
        tiles=[dict(np.load(CACHE/(key+'.npz'))) for key in sorted(SITES)]
        cache={k:np.unique(np.concatenate([t[k] for t in tiles if k in t]),axis=0)
               for k in sorted(set.union(*(set(t) for t in tiles)))}
        d=data
        assert len(d['x'])==65536 and set(d['area'])=={'C320'}
        assert all(owner(p)==site for p,site in zip(zip(d['x'],d['y']),d['site']))
        self.xy=np.column_stack((d['x'],d['y']))
        assert len(np.unique(self.xy,axis=0))==65536
        self.sample=cKDTree(self.xy)
        self.target=np.isin(d['lulc'],CODES)
        self.d=d
        self.world,self.terrain=world(cache,geo,d)
        self.grid,self.info=support(self.xy,d,cache,name,self.terrain)
        self.old={k:v for k,v in prior.items() if self.bounds.intersects(v)}
        # Boundary proxies stay whole. An interior proxy can be retired only
        # if a replacement is present and explains enough of the old crown.
        self.edge={k for k,p in self.old.items() if not self.bounds.covers(p)}
        self.median={k for k,p in self.old.items() if p.intersects(geo['median'])}
        self.prior={k:sh.intersects_xy(p,*self.xy.T) for k,p in self.old.items()}

    def hits(self,shape):
        return sh.intersects_xy(shape,*self.xy.T)

    def choose(self):
        selected=[]
        used=[]
        fill=np.zeros(len(self.xy),bool)
        guard=sh.union_all([self.old[k] for k in self.edge|self.median])
        sh.prepare(guard)
        for k in self.edge|self.median:fill |= self.prior[k]
        def order(p):
            r=self.grid[p]
            return -r['p85_m']-.11*min(40,r['hits'])-.4*min(6,r['clearance_m'])
        for p in sorted(self.grid,key=order):
            item=self.grid[p]
            if item['peak_xy'] in used:continue
            if any(math.dist(p,(r['x'],r['y']))<max(5.,.85*r['radius_m']) for r in selected):continue
            key=f"T7_{math.floor(p[0])}_{math.floor(p[1])}"
            t=make_tree(p,key,self.grid)
            ix=np.asarray(self.sample.query_ball_point(p,10))
            xy=self.xy[ix]
            missing=~fill[ix]
            target=self.target[ix]
            if (missing&target).sum()<9:continue
            ranked=[]
            for j,v in enumerate(variants(t)):
                t.update(v)
                shape=hull(t)
                if not self.bounds.covers(shape) or guard.intersects(shape):continue
                hit=sh.intersects_xy(shape,*xy.T)
                gain=int((hit&missing&target).sum())
                spill=int((hit&~target).sum())
                score=gain-1.12*spill-.09*(hit&~missing).sum()
                if gain<9 or score<6 or gain<.32*hit.sum():continue
                ranked.append((-score,j,v,ix[hit]))
            for _,_,v,hits in sorted(ranked):
                t.update(v)
                if not place_root(t,self.terrain):continue
                if clearance(t,obstacles(t,self.world)) is None:continue
                selected.append(t)
                used.append(t['peak_xy'])
                fill[hits]=True
                break
        # Keep whole weakly explained proxies. Reject conflicting proposals
        # without touching the approved tree assets or neighboring proxies.
        while True:
            now=self.hits(sh.union_all([hull(t) for t in selected]))
            bad=[]
            for key,p in self.old.items():
                if not any(p.intersects(hull(t)) for t in selected):continue
                mapped=self.prior[key]&self.target
                if key in self.edge|self.median or (mapped&now).sum()<.50*mapped.sum():bad.append(p)
            if not bad:break
            hold=sh.union_all(bad)
            selected=[t for t in selected if not hold.intersects(hull(t))]
        return selected


def contexts():
    d,pins=inputs()
    prior={o['id']:sh.Polygon(o['outline']) for area in AREAS for o in read(CACHE/(area+'.json'))['objects']}
    geo=read(GROUND/'vetoes.json')
    merged={k:sh.union_all([sh.geometry.shape(geo[n][k]) for n in SITES])
            for k in geo['NE']}
    sites={'Joined':Site('Joined',d,merged,prior)}
    return sites,pins


def generate(sites):
    selected=[]
    for name,s in sites.items():
        rows=s.choose()
        print(name,s.info,'bases',len(rows),'proxy',len(s.old),len(s.edge),flush=True)
        selected+=rows
    rows=sorted(selected,key=lambda t:t['id'])
    save(OUT/'candidates.json',dict(placements=rows))
    return rows


def validate(rows,sites):
    assert len({t['id'] for t in rows})==len(rows)
    details=[]
    counts={}
    removed=set()
    for name,site in sites.items():
        group=rows
        used=set()
        for t in group:
            point=t['x'],t['y']
            assert point in site.grid and math.isfinite(t['yaw_deg']),t
            t.update(site.grid[point])
            assert tuple(t['peak_xy']) not in used
            used.add(tuple(t['peak_xy']))
            assert place_root(t,site.terrain) and site.bounds.covers(hull(t))
            gap=seat(t,site.terrain)
            assert gap<0
            obs=obstacles(t,site.world)
            hit=clearance(t,obs,True)
            assert hit is not None and not set(hit)&{'water','rail','deck','median'}
            nearest=min((math.dist(point,(r['x'],r['y'])) for r in group if r is not t),default=999)
            assert nearest>=5.
            margins=sh.distance(obs[0],sh.Point(point))-t['trunk_m']
            assert min(margins,default=100)>.22
            details.append(dict(id=t['id'],site=t['site'],root_gap_m=gap,neighbor_m=round(nearest,3),
                margin_m=round(float(min(margins,default=100)),4),over=sorted(hit)))
        union=sh.union_all([hull(t) for t in group])
        now=site.hits(union)
        retired=[]
        kept=[]
        for key,p in site.old.items():
            if not p.intersects(union):
                kept.append(key)
                continue
            assert key not in site.edge|site.median
            mapped=site.prior[key]&site.target
            assert (mapped&now).sum()>=.50*mapped.sum()
            retired.append(key)
        assert not removed.intersection(retired)
        removed.update(retired)
        def project(keys):
            return site.hits(sh.union_all([site.old[k] for k in keys]))
        def count(hit):
            return dict(any=int(hit.sum()),on_mapped=int((hit&site.target).sum()),
                spill=int((hit&~site.target).sum()),percent=round(100*float(hit.mean()),2))
        before=project(site.old)
        after=project(kept)|now
        counts[name]=dict(**site.info,bases=len(group),points=len(now),mapped=count(site.target),
            before=count(before),after=count(after),new_alone=count(now),retained_proxy=count(project(kept)),
            gained_mapped=int((after&~before&site.target).sum()),lost_mapped=int((before&~after&site.target).sum()),
            no_data=int((site.d['lulc']==0).sum()),retained_ids=kept,edge_ids=sorted(site.edge),median_ids=sorted(site.median),retired_ids=retired)
        seam=sh.MultiLineString([[(BOUNDS[0],SEAM),(BOUNDS[2],SEAM)],
                                [(WEST,BOUNDS[1]),(WEST,BOUNDS[3])]])
        counts[name]['seam_proxies']={k:'retired' if k in retired else 'kept'
                                      for k,g in site.old.items() if g.crosses(seam)}
        counts[name]['seam_crowns']=[t['id'] for t in group if hull(t).crosses(seam)]
        for tile in SITES:
            mask=site.d['site']==tile
            def subtotal(a):
                return dict(any=int((mask&a).sum()),on_mapped=int((mask&a&site.target).sum()))
            counts[tile]=dict(points=int(mask.sum()),bases=sum(t['site']==tile for t in group),
                mapped=subtotal(site.target),before=subtotal(before),after=subtotal(after))
        print(name,len(group),len(retired),count(before),count(after),flush=True)
    assert len(details)==len(rows)
    return details,counts,removed


def patch(removed):
    specs={}
    total=0
    for area in AREAS:
        src=read(CACHE/(area+'.json'))
        f=np.load(CACHE/(area+'.npy'))
        keep=np.ones(len(f),bool)
        retired=[]
        for o in src['objects']:
            if o['id'] in removed:
                assert keep[o['lo']:o['hi']].all()
                keep[o['lo']:o['hi']]=False
                retired.append(o['id'])
        total+=len(retired)
        s=dict(mesh=src['mesh'],original=len(f),retained=int(keep.sum()),retired=retired,offset=src['offset'])
        if retired:
            spec=dict(**s,vertices=f[keep].reshape(-1,3).tolist())
            s['sha']=save(OUT/(area+'_proxy.json'),spec)
        specs[area]=s
    assert total==len(removed)
    return specs


def publish(sites,pins):
    path=OUT/'authored.json'
    bundle=read(path if path.exists() else OUT/'candidates.json')
    rows=bundle['placements']
    details,counts,removed=validate(rows,sites)
    if not path.exists():save(path,bundle)
    pins=dict(pins)
    pins['trees/authored.json']=digest(path)
    assert all(digest(path if k=='trees/authored.json' else BASE/k)==v for k,v in pins.items())
    save(OUT/'clearances.json',details)
    save(OUT/'coverage.json',counts)
    sha=save(OUT/'placements.json',dict(placements=rows,inputs=pins,
        evidence='2021 Chesapeake Bay land cover 2024 edition CC0. USGS 3DEP 2022 class 1 unclassified. All stems, dimensions and species estimated.',
        units='EN and NAVD88 metres. Yaw clockwise. sink_m affects artwork only.'))
    meta=dict(placements_sha=sha,placements=len(rows),inputs=pins,proxies=patch(removed),
        areas=dict(Counter(r['area'] for r in rows)),sites={s:counts[s]['bases'] for s in SITES},
        over=dict(Counter(k for d in details for k in d['over'])),minimum_margin_m=min(d['margin_m'] for d in details),
        policy='Dry mapped crowns with distinct high peaks only. Buildings +0.55m, road +4.6m, walk +2.4m, hard ground +3.4m. No overhang above median, rail, bridge or water. Whole proxy removal inside paired outer boundary only.')
    from landscape7_tree_far import build
    meta['far']=build(OUT,rows,sha)
    save(OUT/'audit.json',meta)
    return meta


if __name__=='__main__':
    sites,pins=contexts()
    generate(sites)
    publish(sites,pins)

