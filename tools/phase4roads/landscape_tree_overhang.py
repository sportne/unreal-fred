"""Fit wider crowns on the same stems for the staged Roads 06 three-block trial.

After landscape_ground.py, run landscape_tree.py, landscape_tree_publish.py,
then this script. The first two tree steps create a narrow comparison in
Saved/landscape1/trees. This step seeds overhang/authored.json once. Keep it
with the published receipt. Edit only that file for subsequent tree revisions.
Retain IDs when moving a base to another supported half-metre sample center.
Change x, y, mesh, yaw_deg and scale, or delete an entire row. Rerun only
this script. Do not edit generated placements.json, candidates.json or UE
instances. Fields derived from the location and mesh are reassessed on export.
Run with --test-edits on the original trial to test a separate scratch revision.
"""
import hashlib
import math
import sys
from collections import Counter
from landscape_tree import (ASSETS, OUT, ROOT, ROADS, WOODS, cKDTree, digest,
                            evidence, field, np, read, refresh, save, sh)
import landscape_tree_publish as publish
import landscape_tree_coverage as coverage
from landscape_ground import triangles
from copy import deepcopy

TRIAL=OUT/'overhang'


def world():
    obstacles=[]
    pub=read(ROOT/'Saved/phase4c/c2/blender/publish/current.json')
    offsets={i['mesh']:i['position'] for i in pub['instances']}
    for m in pub['meshes']:
        if m['kind'].startswith('building'):
            obstacles.append(triangles(m)+offsets[m['name']])
    folder=ROOT/'Saved/phase4b/procedural/ue02/export'
    # Include procedural roofs and steps, in addition to conservative greybox masses.
    for b in read(folder/'manifest.json')['batches']:
        x,y,_=b['pivot']
        if not (-80000<=x<6500 and -71000<y<23000):
            continue
        raw=np.fromfile(folder/b['file'],np.float32,count=b['count']*9).reshape(-1,3,3)
        tri=(raw+b['pivot'])/[100,-100,100]+[0,0,10]
        obstacles.append(tri)
    wall=np.vstack(obstacles)
    wall=wall[((wall.max(1)[:,:2]>[-500,70])&(wall.min(1)[:,:2]<[-230,390])).all(1)]
    # A triangle projected on edge becomes a line. Include it in setback distances.
    walls=sh.STRtree(sh.convex_hull(sh.polygons(wall[:,:,:2])))
    g=read(ROADS/'geo/region/C2.json')
    soil=triangles(g['terrain'])
    paths=soil[np.asarray(g['terrain']['material'])!='Terrain']
    road=triangles(g['road'])
    return walls,[(sh.STRtree(sh.polygons(r[:,:,:2])),r,k) for r,k in [(paths,2.4),(road,4.6)]]


def widen(rows,d,geo):
    walls,surfaces=geo
    shapes={}
    for name in ASSETS:
        mesh=read(ROOT/f'Saved/phase4a1/transfer/{name}.json')['meshes'][0]
        vv=np.asarray(mesh['vertices'])
        shapes[name]=(sh.get_coordinates(sh.MultiPoint(vv[:,:2]).convex_hull),vv[mesh['faces']])
    xy=np.array([[t['x'],t['y']] for t in rows])
    nearest=cKDTree(xy).query(xy,2)[0][:,1]
    mask=(d['area']=='C2')&np.isin(d['lulc'],[23,24,25,26]+WOODS)
    points=cKDTree(np.column_stack([d['x'][mask],d['y'][mask]]))
    retained=sh.union_all([sh.Polygon(o['polygon']) for o in read(OUT/'proxy.json')['old'] if not o['removed']])
    details=[]
    for t,base,dist in zip(rows,xy,nearest):
        seed=hashlib.sha256(t['id'].encode()).digest()
        n=len(points.query_ball_point(base,6))
        h=t['p85_m']
        target=min(7.6,dist*(.61+seed[6]/1050),max(2.4,.45*h+seed[7]/190),max(2.7,math.sqrt(n/math.pi)*1.32))
        prefer=target>3 and (seed[5]>42 or h>11)
        target=max(t['radius_m'],target)
        best=None
        for name in ['BroadTree','StreetTree']:
            rad,ht,stem=ASSETS[name]
            hull,faces=shapes[name]
            yaw=t['yaw_deg']
            for angle in (yaw,yaw+90,yaw+180,yaw+270):
                a=math.radians(angle)
                co,si=math.cos(a),math.sin(a)
                ring=hull @ np.array([[co,-si],[si,co]])
                w=min(target/rad,2.2 if name=='BroadTree' else 1.75)
                minimum=.73 if name=='BroadTree' else .78
                while w>=minimum:
                    w=round(w,3)
                    cover=sh.Polygon(base+ring*w)
                    if not walls.query(cover,predicate='dwithin',distance=.22).size and not cover.dwithin(retained,.15):
                        break
                    w-=.045
                if w<minimum:
                    continue
                up=round(min(2.45,w*1.65,max(1.01,w*.86,h/ht*(.9+seed[8]/1650))),3)
                if w>up*1.27:
                    continue
                # Every triangle extending outside the protected stem zone must
                # clear the highest walk / asphalt vertex under the whole crown.
                passes=True
                over=[]
                for tree,r,clear in surfaces:
                    hits=tree.query(cover,predicate='intersects')
                    if len(hits):
                        radial=np.linalg.norm(faces[:,:,:2],axis=2).max(1)*w
                        low=faces[radial>t['clearance_m']-.02,:,2]
                        if low.size:
                            gap=low.min()*up+t['z']-r[hits,:,2].max()
                            if gap<clear:
                                passes=False
                                break
                            over.append((clear,float(gap)))
                if not passes:
                    continue
                score=cover.area*(1.05 if (name=='BroadTree')==prefer else 1)-.002*(angle-yaw)
                if best is None or score>best[0]:
                    best=(score,name,w,up,angle%360,over)
        if best is None:
            raise ValueError(t)
        _,name,w,up,yaw,over=best
        rad,ht,stem=ASSETS[name]
        t.update(mesh='SM_Fred_'+name,scale=[w,w,up],radius_m=round(w*rad,3),
                 height_m=round(up*ht,2),trunk_m=round(w*stem,3),yaw_deg=yaw)
        details.append(dict(id=t['id'],mapped_6m=n,overhang=over))
    return details


def verify(rows,objects,assets,old):
    walls,surfaces=objects
    retained=sh.union_all([sh.Polygon(o['polygon']) for o in old if not o['removed']])
    measurements=[]
    for t in rows:
        w,_,up=t['scale']
        a=math.radians(t['yaw_deg'])
        co,si=math.cos(a),math.sin(a)
        verts,faces=assets[t['mesh']]
        new=verts[:,:2]@np.array([[co,-si],[si,co]])*w+[t['x'],t['y']]
        hull=sh.MultiPoint(new).convex_hull
        wall_margin=walls.geometries[walls.nearest(hull)].distance(hull)
        assert wall_margin>.2199 and hull.distance(retained)>.1499, t
        stem_clear=t['clearance_m']-t['trunk_m']
        assert stem_clear>1.4,t
        checks=[]
        for tree,r,clear in surfaces:
            ix=tree.query(hull,predicate='intersects')
            if len(ix):
                radial=np.linalg.norm(verts[faces,:2],axis=2).max(1)*w
                z=verts[faces[radial>t['clearance_m']-.02],2]
                assert z.size,t
                gap=z.min()*up+t['z']-r[ix,:,2].max()
                assert gap>=clear,(t,clear,gap)
                checks.append((clear,round(float(gap),4)))
        measurements.append(dict(id=t['id'],stem=round(stem_clear,4),
                                 wall=round(wall_margin,4),overhang=checks))
    return measurements


def recheck(edited,d,grid,geo,assets,old,destination):
    rows=edited['placements']
    refresh(rows,grid)
    xy=np.array([[r['x'],r['y']] for r in rows])
    spacing=cKDTree(xy).query(xy,2)[0][:,1].min()
    assert spacing>=4.69
    detail=verify(rows,geo,assets,old)
    stats=dict(placements=len(rows),nearest_m=float(spacing),
               by_mesh=dict(Counter(t['mesh'] for t in rows)),
               by_mode=dict(Counter(t['placement'] for t in rows)),
               removed=[o['id'] for o in old if o['removed']],
               min_stem_clear_m=min(r['stem'] for r in detail),
               min_wall_clear_m=min(r['wall'] for r in detail),
               heights_m=[min(t['height_m'] for t in rows),max(t['height_m'] for t in rows)],
               height_capped=sum(t['scale'][2]>=2.45 for t in rows),
               evidence='Estimated bases. Height limited to 2.45x asset and 1.65x width scale, with pruning and variation.',
               bank_hold='No mapped terrain at E118.5 N114.5. No supported northern bases.')
    for typ,clear in [('walk',2.4),('road',4.6)]:
        hits=[gap for r in detail for kind,gap in r['overhang'] if kind==clear]
        stats[typ]=dict(count=len(hits),min_m=min(hits,default=None))
    save(destination/'clearances.json',detail)
    stats['authored']=save(destination/'placements.json',edited)
    return stats


def run():
    TRIAL.mkdir(exist_ok=True)
    d,meta=field()
    grid=evidence(d)
    source=read(OUT/'placements.json')
    candidate=deepcopy(source)
    geo=world()
    detail=widen(candidate['placements'],d,geo)
    save(TRIAL/'details.json',detail)
    save(TRIAL/'candidates.json',candidate)
    editable=TRIAL/'authored.json'
    if not editable.exists():
        save(editable,candidate)
    approved=read(editable)
    assert approved['grades']=={k:v['grade_revision'] for k,v in meta['areas'].items()}
    assert approved['ground']==meta['sha256']
    assets={}
    for name in ASSETS:
        m=read(ROOT/f'Saved/phase4a1/transfer/{name}.json')['meshes'][0]
        assets[m['name']]=np.asarray(m['vertices']),np.asarray(m['faces'])
    old=read(OUT/'proxy.json')['old']
    stats=recheck(approved,d,grid,geo,assets,old,TRIAL)
    publish.OUT=coverage.OUT=TRIAL
    old=publish.replace(approved['placements'])
    assert digest(TRIAL/'proxy.json')==digest(OUT/'proxy.json')
    stats['proxy']=digest(TRIAL/'proxy.json')
    stats['source']=digest(editable)
    save(TRIAL/'audit.json',stats)
    publish.plan(approved['placements'],d,old)
    coverage.measure()
    print(stats,flush=True)

    if '--test-edits' not in sys.argv:
        return
    # Test a move and deletion for repeat exports outside the UE import folder.
    test=OUT/'test_edits'
    test.mkdir(exist_ok=True)
    trial=deepcopy(approved)
    rows=trial['placements']
    removed=rows.pop()
    index=max(range(len(rows)),key=lambda i:rows[i]['clearance_m'])
    changed=rows[index]
    start=changed.copy()
    xy=min((p for p in grid if p!=(start['x'],start['y']) and grid[p]['area']=='C2'),
           key=lambda p:math.dist((start['x'],start['y']),p))
    changed['x'],changed['y']=xy
    for k in ['class_2021','z','clearance_m','hits','p85_m']:
        changed[k]=-999
    save(test/'authored.json',trial)
    results=[]
    for _ in range(2):
        copy=read(test/'authored.json')
        results.append(recheck(copy,d,grid,geo,assets,old,test))
        assert not any(t['id']==removed['id'] for t in copy['placements'])
        moved=copy['placements'][index]
        assert moved['id']==start['id'] and all(moved[k]==v for k,v in grid[xy].items())
    assert results[0]==results[1]
    save(test/'result.json',dict(before=start,after=moved,deleted=removed['id'],runs=results))
    print('Edit check',start['id'],xy,removed['id'])


if __name__=='__main__':
    run()
