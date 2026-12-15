"""Offline C3 regional geography. Never overwrite a transfer or prior seed."""
from c2_surface import (ROOT,BASE,SOURCE,REVISION,PILOT,PILOT_SHA,PUBLISHED,PUBLISHED_SHA,
                        read,sha256,np,sh,crop,clean,WHOLE,assemble,FRAME)
from c1_check import read as records
from c2_routes import Surface,write
from pathlib import Path
from collections import Counter,defaultdict
import os
import argparse
import time
import json
import layers
import dem

OUT=BASE/"c3/geo"
os.environ["PHASE4C_OUT"]=str(OUT)
RING=BASE/"c2/geo/final/tiles/T_C2.json"
RING_SHA="90e64a6a9d6d24f6b284d347819adf3ac3db5fb239f753a7bc412de5c607c0ed"
RELEASE=BASE/"c2/blender/publish/current.json"
RELEASE_SHA="adc0fefbd9afa551927a0d4039875919b2e5e0bc0b34f4cee5677cd67cb60864"
INNER=sh.box(-500,-500,500,500)
GROUND=("terrain","terrain_far","riverbed")
PAVED=("road","rail")
STATION={"VGIN:2316729","VGIN:2316747"}
CONNECTOR="VGIN:2319951"
CENTRE={"+00_+00","+00_-01","-01_+00","-01_-01"}


def source():
    assert sha256(SOURCE/"manifest.json")==REVISION
    for name,data in sorted(read(SOURCE/"manifest.json")["tiles"].items()):
        path=SOURCE/"tiles"/name
        assert sha256(path)==data["sha256"]
        for m in read(path)["meshes"]:
            t=np.array(m.pop("vertices"))[np.array(m.pop("faces"))]
            for o in m.pop("objects"):
                i,n=o["face_start"],o["face_count"]
                if n:
                    yield m,dict(o,source_tile=path.stem[2:],source_mesh=m["name"],
                                 source_face_start=i,source_face_count=n),t[i:i+n]


def earlier():
    for path,h in [(PILOT,PILOT_SHA),(PUBLISHED,PUBLISHED_SHA),(RING,RING_SHA),(RELEASE,RELEASE_SHA)]:
        assert sha256(path)==h,path
    return list(records(PILOT))+list(records(RING))


def masks(t):
    return sh.union_all(sh.polygons(t[:,:,:2]),grid_size=.001)


def footprint(t):
    return masks(t[np.all(t[:,:,2]==t[:,:,2].max(),axis=1)])


def select(old):
    prior={o["id"] for m,o,t in old}
    prior_sources={o.get("origin_id",o["id"]) for m,o,t in old}
    seen=set()
    for m,o,t in source():
        k,key=m["kind"],o["id"]
        assert key not in seen,key
        seen.add(key)
        if o.get("exit_kind")=="trail":
            # Reference-only path locations. The independently generated
            # continuous outer wall already seals every plot boundary.
            continue
        if k in GROUND or k=="water":
            if o["source_tile"] in CENTRE:
                continue
            if k=="terrain_far":
                area=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])[:,2]
                t=t[area>0]  # coarse skirts replaced by shared fine/coarse borders
            if k=="water":
                area=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])[:,2]
                t[area<0]=t[area<0,::-1]
                t=t[abs(area)>1e-7]
        elif k in WHOLE:
            lo,hi=t[:,:,:2].min((0,1)),t[:,:,:2].max((0,1))
            center=(lo+hi)*.5
            if ((center>=-500)&(center<500)).all():
                assert key in prior,key
                continue
            if "overture" in o.get("height_src","").lower():
                base=t[:,:,2].min()
                h=4. if footprint(t).area<100 else 8.
                t[:,:,2]=np.where(t[:,:,2]==base,base,base+.3+h)
                o.update(height_m=h,height_src="fallback_4_8m (provisional)",lidar_returns=0,
                         clean_fallback=True)
                m=dict(m,kind="building_provisional",color=[.75,.45,.4])
            if key in STATION:
                roof=t[:,:,2].max()
                floor=round(float(roof-.4),3)
                t[:,:,2]=np.where(t[:,:,2]==roof,roof,floor)
                o.update(height_m=.4,base_m=floor,station_canopy=True,
                         estimate="Elevated platform canopy. Retained roof and plan. Thickness 0.4 m, no inferred posts.")
        elif k!="backdrop":
            lo,hi=t[:,:,:2].min((0,1)),t[:,:,:2].max((0,1))
            if (lo<500).all() and (hi>-500).all():
                t=clean(crop(t,500,20000),k)
                if not len(t):
                    continue
        assert key not in prior or k not in WHOLE
        if key in prior_sources:
            o.update(id=key+":C3")
        o["origin_id"]=key
        assert all(x not in str(o).lower() for x in ("overture","odbl","openstreetmap")),key
        yield m,o,t


def owner(m,o,t):
    if m["kind"] in ("backdrop","barrier") or o.get("supplement"):
        return "C399"
    mid=(t[:,:,:2].min((0,1))+t[:,:,:2].max((0,1)))*.5
    i,j=np.clip(np.floor(mid/2000).astype(int)+3,0,5)
    return f"C3{j*6+i:02d}"


def pivot(key):
    if key=="C399":
        return [0,0,0]
    n=int(key[2:])
    return [(n%6-3)*2000+1000,(n//6-3)*2000+1000,0]


def export(dest,rows,stage,notes=None):
    folder=dest/"tiles"
    folder.mkdir(parents=True,exist_ok=False)
    buckets=defaultdict(list)
    ids=set()
    for m,o,t in rows:
        assert o["id"] not in ids and len(t),o["id"]
        ids.add(o["id"])
        key=owner(m,o,t)
        label=f"GB_{key}_{m['kind']}_{'Block' if m['collision'] else 'Pass'}"
        buckets[key].append((dict(m,name=label),o,t))
    man=dict(revision=sha256(Path(__file__)),source="geo_b4",source_sha256=REVISION,
             pilot_sha256=PILOT_SHA,published_pilot_sha256=PUBLISHED_SHA,
             ring_sha256=RING_SHA,published_ring_sha256=RELEASE_SHA,stage=stage,
             bounds=[-6500,-4500,4500,6000],exclude=[-500,-500,500,500],
             sources="VGIN Q3 roads and Q4 buildings 2026, CC0. USGS 3DEP 2022, NHD, BTS NTAD rail, FHWA NBI. See tools/phase4c/PIPELINE.md.",
             estimates="Road widths and grades, station canopy, bridges, trees, roofs, bed depths and horizon.",
             tiles={})
    man["scripts"]={name:sha256(Path(__file__).with_name(name)) for name in
                    ("common.py","dem.py","layers.py","greybox.py","c1_surface.py","c1_check.py",
                     "c2_surface.py","c2_routes.py","c3_surface.py")}
    man["inputs"]={f.relative_to(ROOT).as_posix():sha256(f) for pattern in
                   ("raw/dem/dem*m_*.tif","raw/vgin_rcl/page_*.geojson","raw/narn_rail/*.geojson",
                    "work/ept_d0_9_play.npy","work/ept_d9_0_play.npy") for f in sorted(BASE.glob(pattern))}
    man["aliases"]=(notes or {}).get("aliases",{})
    for key in sorted(buckets):
        group=buckets.pop(key)
        center=pivot(key)
        meshes=assemble(group)
        xy=np.vstack([np.asarray(m["vertices"])[:,:2] for m in meshes])
        bounds=np.r_[xy.min(0),xy.max(0)].tolist()
        file=folder/f"T_{key}.json"
        tile=dict(tile=key,frame=FRAME,pivot=center,bounds=bounds,meshes=meshes)
        file.write_text(json.dumps(tile,separators=(",",":"))+"\n",encoding="utf8",newline="\n")
        man["tiles"][file.name]=dict(sha256=sha256(file),bytes=file.stat().st_size,
                meshes=[m["name"] for m in meshes],pivot=center,bounds=bounds,objects=len(group),
                triangles=sum(len(m["faces"]) for m in meshes))
    write(dest/"manifest.json",man)
    print(stage,len(ids),"records",len(man["tiles"]),"groups",flush=True)


def references(old):
    # Reuse the exact outer ring partition, including whole C2 road widths.
    zmap={}
    border=[]
    for m,o,t in old:
        if m["kind"] not in (*GROUND,"road"):
            continue
        n=o.get("elevated_faces_at_end",0)
        t=t[:len(t)-n]
        p=t.reshape(-1,3)
        rim=abs(p[:,:2]).max(1)==500
        for x,y,z in p[rim]:
            assert zmap.setdefault((x,y),z)==z
    for dim in (0,1):
        for side in (-500,500):
            border.append(sh.LineString(sorted(p for p in zmap if p[dim]==side)))
    return zmap,border


def routes(rows,old):
    buildings={o["id"]:footprint(t) for m,o,t in rows+old
               if m["kind"].startswith("building") and not o.get("station_canopy") and o["id"]!=CONNECTOR}
    block_tree=sh.STRtree(list(buildings.values()))
    plan={}
    independent={}
    for m,o,t in rows:
        if m["kind"] not in PAVED:
            continue
        k=o["id"]
        # The shared C2 CSX span is high over the river. Preserve its clipped
        # raw triangulation at the fixed boundary. Rejoin on a dry cross-section.
        if o["origin_id"] in {"NTAD_NARN:391413","NTAD_NARN:392097"}:
            x=t[:,:,0].mean(1)
            raised=(x>406)&(x<562)
            independent[k]=t[raised]
            t=t[~raised]
        shape=masks(t)
        high=o.get("bridge") or bool(o.get("grade_deck"))
        if not high and m["kind"]=="road":
            for j in sorted(block_tree.query(shape,predicate="intersects")):
                shape=sh.difference(shape,block_tree.geometries[j],grid_size=.001)
        if high:
            # Extra section edges on structures preserve measured deck slopes.
            deck=Surface([(k,t)])
        else:
            deck=None
        if not shape.is_empty:
            plan[k]=(m,o,shape,deck)
    return buildings,plan,independent


def tilebounds(key):
    x,y=[int(i)*500 for i in key.split("_")]
    return x,y,x+500,y+500


def common_grid(rows,zmap):
    # A single elevation per shared coordinate. Fine tiles take precedence
    # over far-scenery perimeter estimates outside DEM coverage.
    ground=defaultdict(list)
    for m,o,t in rows:
        if m["kind"] in GROUND:
            ground[o["source_tile"]].append((o["id"],t))
    borders=defaultdict(list)
    links=defaultdict(dict)
    for name in sorted(ground,key=lambda k:(len(ground[k][0][1])<2000,k)):
        x,y,a,b=tilebounds(name)
        xyz=np.vstack([t for k,t in ground[name]]).reshape(-1,3)
        for axis,value,offset in [(0,x,y),(0,a,y),(1,y,x),(1,b,x)]:
            edge=xyz[xyz[:,axis]==value]
            pair=links[axis,value,offset]
            for px,py,z in edge:
                pair.setdefault((px,py),z)
            borders[name].append(pair)
    for p in links.values():
        for key,z in p.items():
            zmap.setdefault(key,z)
    return ground,{k:[sh.LineString(sorted(edge)) for edge in sides] for k,sides in borders.items()}


def triangulate(name,site,plan,borders,fix,zmap,notes):
    region=sh.box(*tilebounds(name))
    local=[k for k in sorted(plan,key=lambda k:(plan[k][0]["kind"]!="road",k))
           if plan[k][2].intersects(region)]
    base=np.vstack([t for k,t in site])
    polys=sh.polygons(base[:,:,:2])
    normals=np.cross(base[:,1]-base[:,0],base[:,2]-base[:,0])
    ids=np.concatenate([np.repeat(k,len(t)) for k,t in site])
    outline=list(borders)
    if region.intersects(INNER):
        outline+=fix
    for k in local:
        _,o,poly,deck=plan[k]
        outline.append(poly.boundary)
        if deck is not None:
            tt=deck.t
            ok=(tt[:,:,:2].min(1)<np.array(region.bounds[2:])).all(1)&(tt[:,:,:2].max(1)>np.array(region.bounds[:2])).all(1)
            outline.extend(sh.boundary(sh.polygons(tt[ok,:,:2])))
    # Noding once at 1 mm resolves shared road/parcel boundaries and creates
    # the same edge breakpoints on both 500 m neighbors.
    lines=sh.union_all([*sh.boundary(polys),*outline],grid_size=.001)
    cells=sh.get_parts(sh.polygonize(sh.get_parts(lines)))
    probes=sh.point_on_surface(cells)
    active=sh.contains(region,probes)
    cells,probes=cells[active],probes[active]
    tree=sh.STRtree(polys)
    i,j=tree.query(probes,predicate="intersects")
    index=np.full(len(cells),-1)
    index[i]=j
    empty=index<0
    if empty.any():
        notes["repair_m2"]+=float(sh.area(cells[empty]).sum())
        notes["largest_repair_m2"]=max(notes["largest_repair_m2"],float(sh.area(cells[empty]).max()))
        index[empty]=tree.nearest(probes[empty])
    tri,part=sh.get_parts(sh.constrained_delaunay_triangles(cells),return_index=True)
    xy=sh.get_coordinates(tri).reshape(-1,4,2)[:,:3]
    ix=index[part]
    v,n=base[ix,0],normals[ix]
    z=v[:,2:3]-((xy-v[:,None,:2])*n[:,None,:2]).sum(2)/n[:,2:3]
    # For small missing bank tips, recover the exact elevations of existing vertices.
    if empty.any():
        for x,y,h in base.reshape(-1,3):
            zmap.setdefault((x,y),h)
    labels=ids[ix].astype(object)
    owners=np.full(len(xy),"",dtype=object)
    lifted=np.zeros_like(z)
    if local:
        i,j=sh.STRtree([plan[k][2] for k in local]).query(probes,predicate="intersects")
        for b in sorted(set(j),reverse=True):
            k=local[b]
            meta,o,poly,deck=plan[k]
            which=np.flatnonzero(np.isin(part,i[j==b]))
            if not len(which):
                continue
            if deck is None:
                labels[which]=k
                continue
            q=xy[which].reshape(-1,2)
            top=deck.at(q)[0]
            missing=~np.isfinite(top)
            if missing.any():
                jx=deck.tree.nearest(sh.points(q[missing]))
                from c1_check import z as sample
                top[missing]=sample(deck.t[jx],q[missing])
            top=top.reshape(-1,3)
            dem_z=dem.best(q).reshape(-1,3)
            delta=top-np.fmax(z[which],dem_z)
            threshold=.55 if meta["kind"]=="rail" else .35
            high=delta>threshold
            keep=high.any(1)
            labels[which[~keep]]=k
            sel=which[keep]
            replace=(owners[sel]=="")|(top[keep].mean(1)>lifted[sel].mean(1))
            owners[sel[replace]]=k
            lifted[sel[replace]]=np.where(high[keep],top[keep],-1e6)[replace]
    return np.dstack([xy,z]),labels,owners,lifted


def partition(rows,old,plan,notes,only=None):
    zmap,fix=references(old)
    ground,borders=common_grid(rows,zmap)
    parts=[]
    for i,name in enumerate(sorted(ground)):
        if only and name not in only:
            continue
        if i%30==0:
            print("ground",i,"of",len(ground),time.strftime("%H:%M:%S"),flush=True)
        parts.append(triangulate(name,ground[name],plan,borders[name],fix,zmap,notes))
    data=np.vstack([p[0] for p in parts])
    label=np.concatenate([p[1] for p in parts])
    owner=np.concatenate([p[2] for p in parts])
    elevated=np.vstack([p[3] for p in parts])
    del parts
    xy,ii=np.unique(data[:,:,:2].reshape(-1,2),axis=0,return_index=True)
    h=data[:,:,2].reshape(-1)[ii]
    z=np.asarray([zmap.get(tuple(p),val) for p,val in zip(xy,h)])
    return data,label,owner,elevated,xy,z


def ground_fit(data,label,owner,elevated,xy,z,plan):
    from scipy.spatial import cKDTree
    # Use the same height for every occurrence of a shared vertex.
    node=cKDTree(xy)
    ix=node.query(data[:,:,:2].reshape(-1,2))[1].reshape(-1,3)
    paved=np.fromiter((v in plan for v in label),bool,count=len(label))
    selected=np.unique(ix[paved])
    lines={r["id"]:r["geom"] for r in layers.roads()}
    axes=[lines[int(o["origin_id"].split(":")[1])] for m,o,_,_ in plan.values()
          if m["kind"]=="road" and o.get("zone")!="far"]
    g=sh.STRtree(axes)
    q=xy[selected]
    nearest=g.geometries[g.nearest(sh.points(q))]
    proj=sh.get_coordinates(sh.line_interpolate_point(nearest,sh.line_locate_point(nearest,sh.points(q))))
    dist=np.linalg.norm(proj-q,axis=1)
    ends=cKDTree(np.vstack([sh.get_coordinates(a)[[0,-1]] for a in axes]))
    blend=np.clip((ends.query(q)[0]-4)/7,0,1)*np.clip((10-dist)/3,0,1)
    # At grade-separated crossings a nearby centre can belong to the overpass.
    # Keep the lower road tied to the local bare height beneath it.
    blend[np.isin(selected,np.unique(ix[owner!=""]))]=0
    ref=dem.best(q)
    target=ref+blend*(dem.best(proj)-ref)
    weight=np.clip((abs(q).max(1)-500)/10,0,1)
    original=z.copy()
    movable=weight>0
    chosen=selected[movable]
    z[chosen]+=np.nan_to_num(weight*(target-z[selected]))[movable]
    free=np.zeros(len(xy),bool)
    free[chosen]=True
    # Constrain short pavement slivers without changing the frozen boundary.
    # Avoid per-vertex loops over the full city mesh.
    tri=ix[paved]
    coords=xy[tri]
    twice=np.cross(data[paved,1]-data[paved,0],data[paved,2]-data[paved,0])[:,2]
    grad=(np.roll(coords,-1,axis=1)-np.roll(coords,1,axis=1))/twice[:,None,None]
    for _ in range(60):
        vec=np.einsum("ijk,ij->ik",grad,z[tri])
        mag=np.linalg.norm(vec,axis=1)
        bad=mag>.321
        if not bad.any():
            break
        ids=tri[bad]
        direction=vec[bad]/mag[bad,None]
        move=np.einsum("ijk,ik->ij",grad[bad],direction)*free[ids]
        step=((mag[bad]-.32)/np.maximum((move*move).sum(1),1.e-8))[:,None]*move
        weight=np.bincount(ids.ravel(),(abs(step)>1.e-8).ravel(),minlength=len(z))
        changed=np.unique(ids)
        z[changed]-=np.bincount(ids.ravel(),np.clip(step,-.25,.25).ravel(),minlength=len(z))[changed]/np.maximum(1,weight[changed])
    z[~np.isfinite(z)]=original[~np.isfinite(z)]
    data[:,:,2]=z[ix]
    upper=owner!=""
    high=np.full(len(z),-np.inf)
    np.maximum.at(high,ix[upper],elevated[upper])
    # A landing triangle uses the same XY corners as its substrate. Tie
    # low vertices directly to grade and share high planes across owners.
    raised=np.where(high>-1e5,np.maximum(high,z+.025),z)
    # Fade small height differences over the actual approach triangles.
    # Deck interiors and ground contacts are immovable.
    up=ix[upper]
    move=(raised>z)&(raised-z<2.)
    local=xy[up]
    area=np.cross(data[upper,1]-data[upper,0],data[upper,2]-data[upper,0])[:,2]
    deriv=(np.roll(local,-1,axis=1)-np.roll(local,1,axis=1))/area[:,None,None]
    for _ in range(40):
        vec=np.einsum("ijk,ij->ik",deriv,raised[up])
        mag=np.linalg.norm(vec,axis=1)
        ids=np.flatnonzero((mag>.33)&move[up].any(1))
        if not len(ids):
            break
        idx=up[ids]
        direction=vec[ids]/mag[ids,None]
        slope=np.einsum("ijk,ik->ij",deriv[ids],direction)*move[idx]
        step=((mag[ids]-.32)/np.maximum((slope*slope).sum(1),1e-8))[:,None]*slope
        keys,inv=np.unique(idx.ravel(),return_inverse=True)
        weights=np.bincount(inv,(abs(step)>1e-9).ravel())
        adjust=np.bincount(inv,np.clip(step,-.15,.15).ravel())/np.maximum(1,weights)
        raised[keys]=np.maximum(raised[keys]-adjust,z[keys]+.003*move[keys])
    smooth_landings(xy,z,raised,ix,paved,up)
    data[:,:,2]=z[ix]
    deck=data[upper].copy()
    deck[:,:,2]=raised[ix[upper]]
    for layer in (data,deck):
        down=np.cross(layer[:,1]-layer[:,0],layer[:,2]-layer[:,0])[:,2]<0
        layer[down]=layer[down,::-1]
    return data,deck


def regroup(tri,labels):
    order=np.argsort(labels,kind="stable")
    keys=labels[order]
    edges=np.r_[0,np.flatnonzero(keys[1:]!=keys[:-1])+1,len(keys)]
    return {keys[a]:tri[order[a:b]] for a,b in zip(edges,edges[1:])}


def foundation_fit(rows,old,blocks,data):
    from c2_surface import lowest_grades
    from c1_check import surfaces
    # Bound the spatial index to populated regions and release each group.
    gs,rs,_=surfaces(old)
    grades=np.vstack([data,gs,rs])
    centers=grades[:,:,:2].mean(1)
    areas=defaultdict(list)
    for m,o,t in rows:
        if m["kind"].startswith("building") and not o.get("station_canopy") and o["id"]!=CONNECTOR:
            areas[owner(m,o,t)].append((o,t))
    for key,items in areas.items():
        polys=np.asarray([blocks[o["id"]] for o,t in items])
        b=sh.total_bounds(polys)
        use=((centers>b[:2]-25)&(centers<b[2:]+25)).all(1)
        subset=grades[use]
        if not len(subset):
            continue
        index=sh.STRtree(sh.polygons(subset[:,:,:2]))
        valid=np.unique(index.query(polys,predicate="intersects")[0])
        del index
        for i,low in zip(valid,lowest_grades(subset,polys[valid])):
            o,t=items[i]
            floor=t[:,:,2].min()
            if floor>low:
                lowered=float(np.floor((low-.1)*1000)/1000)
                t[:,:,2][t[:,:,2]==floor]=lowered
                o.update(original_base_m=float(floor),base_m=lowered,
                         foundation="Estimated skirt to 10 cm below local minimum. Roof unchanged.")



def emitted(rows,grade,upper,detached,notes):
    for m,o,t in rows:
        key=o["id"]
        if m["kind"] in (*GROUND,*PAVED):
            parts=[]
            if key in grade:
                parts.append(grade[key])
            n=len(parts[0]) if parts else 0
            if key in upper:
                parts.append(upper[key])
            if key in detached:
                parts.append(detached[key])
            if not parts:
                assert key=="VGIN_RCL:761080",key
                plan=masks(t)
                overlap={}
                for other,g in grade.items():
                    if other.startswith("VGIN_RCL:") and sh.box(*np.r_[g[:,:,:2].min((0,1)),g[:,:,:2].max((0,1))]).intersects(plan):
                        area=plan.intersection(masks(g)).area
                        if area>1e-9:
                            overlap[other]=area
                assert abs(sum(overlap.values())-plan.area)<1e-5
                notes.setdefault("aliases",{})[key]=dict(owner="C321",source=o,overlap_m2=overlap,
                                            reason="Fully covered by seven adjoining road surfaces.")
                continue
            t=np.vstack(parts)
            if len(t)>n:
                o["elevated_faces_at_end"]=len(t)-n
        yield m,o,t


def run(dest):
    old=earlier()
    rows=list(select(old))
    notes=Counter()
    buildings,plan,separate=routes(rows,old)
    result=partition(rows,old,plan,notes)
    data,label,above,elevated,xy,z=result
    from scipy.spatial import cKDTree
    ref,_=references(old)
    rim=np.array(list(ref))
    edge=abs(data[:,:,:2]).max(2)==500
    dist,near=cKDTree(rim).query(data[edge,:2])
    assert dist.max()<.0011
    data[edge,:2]=rim[near]
    # A 1.4 mm sliver on RCL 353719 in C326 reverses after float32
    # metres -> centimetres. Weld the two neighbors across every owner.
    sliver=(data[:,:,0]==-1807.603)&(data[:,:,1]==3366.119)
    assert sliver.sum()==3
    data[sliver,:2]=[-1807.604,3366.12]
    valid=abs(np.cross(data[:,1]-data[:,0],data[:,2]-data[:,0])[:,2])>1.e-7
    data,label,above,elevated=[value[valid] for value in (data,label,above,elevated)]
    print("fitting",time.strftime("%H:%M:%S"),flush=True)
    grade,deck=ground_fit(data,label,above,elevated,xy,z,plan)
    print("foundations",time.strftime("%H:%M:%S"),flush=True)
    foundation_fit(rows,old,buildings,grade)
    ground=regroup(grade,label)
    raised=regroup(deck,above[above!=""])
    forks(rows,notes)
    limits(rows,notes)
    print("writing",time.strftime("%H:%M:%S"),flush=True)
    transfer=list(emitted(rows,ground,raised,separate,notes))
    connector(transfer,notes)
    station(transfer,notes)
    transfer.extend(chatham(old,notes))
    export(dest,transfer,"regional",notes)
    write(dest/"notes.json",notes)


RAMPS=(353546,353673,353678,737152,737154,737158)


def supplement(key,m,t,**fields):
    o=dict(id=key,origin_id=key,supplement=True,source_mesh="C3_Supplement",
           source_tile="C3",source_face_start=0,source_face_count=len(t),**fields)
    return m,o,t


def walls(xy,lower,upper):
    base=np.c_[xy,np.broadcast_to(lower,len(xy))]
    top=np.c_[xy,np.broadcast_to(upper,len(xy))]
    return np.array([[a,b,d] for a,b,d in zip(base,base[1:],top[1:])]+
                    [[a,d,c] for a,d,c in zip(base,top[1:],top)])


def forks(rows,notes):
    # G1-A. Place a wall along the outside edge of the shared pavement.
    # A perpendicular cross-section often clears the through lanes only
    # AFTER leaving the playable polygon on these shallow forks.
    lines={r["id"]:r for r in layers.roads()}
    main={k for k,r in lines.items() if r["mtfcc"]=="S1200PRI" and
          r["geom"].distance(sh.Point(-2110,-880))<190}
    src={int(o["id"].split(":")[1]):masks(t) for m,o,t in rows
         if m["kind"]=="road" and int(o["id"].split(":")[1]) in main|set(RAMPS)}
    trunk=sh.union_all([src[i] for i in sorted(main)])
    trace=trunk.buffer(.6).boundary
    barriers={o["id"]:i for i,(m,o,t) in enumerate(rows) if o.get("exit_kind")=="ramp"}
    results={}
    for rid in RAMPS:
        key=f"X-RAMP-VGIN-{rid}"
        line=lines[rid]["geom"]
        if rid==737152:
            line=sh.reverse(line)
        cuts=[q for q in sh.get_parts(trace.intersection(src[rid].buffer(.75))) if q.intersects(line)]
        cut=min(cuts,key=lambda q:line.project(q.intersection(line)))
        pt=cut.intersection(line)
        from shapely.ops import nearest_points
        edge=sh.union_all([sh.LineString(np.vstack([t[0,0,:2],t[1::2,1,:2]]))
                           for m,o,t in rows if o.get("kind")=="edge_wall" and
                           np.linalg.norm(t[0,0,:2]-pt.coords[0])<100])
        ends=[nearest_points(sh.Point(pos),edge)[1].coords[0] for pos in (cut.coords[0],cut.coords[-1])]
        points=np.round(np.vstack([ends[0],sh.get_coordinates(cut),ends[1]]),5)
        assert sh.LineString(points).distance(trunk)>.5
        assert pt.geom_type=="Point" and cut.distance(trunk)>.59
        m,o,t=rows[barriers.get(key,next(iter(barriers.values())))]
        lo,hi=t[:,:,2].min(),t[:,:,2].max()
        body=walls(points,lo,hi)
        attr=dict(status="G1-A, measured from estimated mainline edge",kind="exit_blocker",exit_kind="ramp",
                  z_ref="3DEP ground",height_m=float(hi-lo),source=f"VGIN_RCL:{rid}")
        if key in barriers:
            rows[barriers[key]]=(m,dict(o,**attr),body)
        else:
            rows.append(supplement(key,m,body,**attr))
        results[key]=dict(at=list(pt.coords[0]),fork_m=line.project(pt),mainline_clear_m=cut.distance(trunk),
                          length_m=cut.length,in_ribbon_m=cut.intersection(src[rid]).length)
    notes["ramps"]=results


def chatham(old,notes):
    # VDOT's completed Chatham example, p.41. The ten named spans total
    # 1,000 ft. Their 5 ft difference from the overall 1,005 ft is left
    # at the ends. C1/C2 deck and city axis are already approximate.
    # https://www.vdot.virginia.gov/media/vdotvirginiagov/doing-business/business-opportunities/alternative-project-delivery/tech-proposals/122818-Kokosing-Letter-of-Submittal.pdf#page=41
    from c1_check import surfaces
    from greybox import pier_head
    from c2_surface import lowest_grades
    ground,road,top=surfaces(old)
    site=np.vstack([ground,road])
    body=sh.union_all(sh.polygons(top[:,:,:2]))
    line=sh.line_merge(sh.MultiLineString([r["geom"] for r in layers.roads() if r["id"] in (353492,353664)]))
    if line.coords[0][0]>line.coords[-1][0]:
        line=sh.reverse(line)
    samples=np.load(BASE/"work/ept_d0_9_play.npy",mmap_mode="r")
    hits=samples[(samples[:,3]==17)&(samples[:,4]==3),:3]
    pts=sh.points(hits[:,:2])
    s=sh.line_locate_point(line,pts[sh.distance(pts,line)<7.5])
    assert len(s)>20000 and 320<s.max()-s.min()<325
    spans=np.array([90,95,100,105,110,110,105,100,95,90])*.3048
    axis=(s.min()+s.max()-spans.sum())*.5+spans.cumsum()[:-1]
    through=sh.union_all(sh.polygons(road[:,:,:2]))
    meta=dict(kind="bridge_structure",color=[.48,.46,.43],visible=True,collision=True)
    report=[]
    for i,dist in enumerate(axis):
        p=line.interpolate(dist)
        tangent=np.array(line.interpolate(dist+.5).coords[0])-line.interpolate(dist-.5).coords[0]
        tangent/=np.linalg.norm(tangent)
        n=tangent[[1,0]]*[-1,1]
        xy=np.array(p.coords[0])
        chord=sh.LineString([xy-25*n,xy+25*n]).intersection(body)
        cut=next(q for q in sh.get_parts(chord) if q.distance(p)<.01)
        center=np.array(cut.centroid.coords[0])
        corners=np.round([center+a*.35*cut.length*n+b*.75*tangent for a,b in ((-1,-1),(-1,1),(1,1),(1,-1))],3)
        foot=sh.Polygon(corners)
        assert body.covers(foot) and foot.distance(through)>1
        head=pier_head(dict(tri=top),corners)
        assert head is not None
        bottom=float(lowest_grades(site,[foot])[0]-.5)
        outline=np.vstack([head,head[0]])
        t=walls(outline[:,:2],bottom,outline[:,2])
        key=f"pier:VGIN_RCL:353664:{i+1:02d}"
        assert head[:,2].min()-bottom>2.5
        report.append(dict(id=key,station_m=dist,xy=center.tolist(),base_m=bottom,
                           min_top_m=float(head[:,2].min()),road_distance_m=foot.distance(through)))
        yield supplement(key,meta,t,source="VDOT Chatham Bridge completed 2021 span schedule p41, 2022 3DEP deck extents",
                         deck="VGIN_RCL:353664",estimated=True,height_m=round(float(head[:,2].min()-bottom),2))
    notes["chatham"]=dict(points=len(s),class17_extent_m=[s.min(),s.max()],supports=report)



def limits(rows,notes):
    from shapely.ops import substring
    lookup={o["id"]:i for i,(m,o,t) in enumerate(rows)}
    ids=[f"edge:{s}" for s in range(6225,6450,25)]
    old=[rows[lookup[k]][2] for k in ids]
    points=np.vstack([old[0][0,0,:2],*[t[1::2,1,:2] for t in old]])
    corridor=sh.union_all([masks(rows[lookup[f"VGIN_RCL:{k}"]][2]) for k in (650643,650644,737165)]).buffer(2)
    inside=sh.Polygon([*points,[-1000,1750],[-1000,1450]])
    assert inside.is_valid
    hull=sh.LineString(inside.union(corridor).exterior.coords)
    from_pt,to_pt=sh.Point(points[0]),sh.Point(points[-1])
    assert hull.distance(from_pt)<1e-5 and hull.distance(to_pt)<1e-5
    i,j=hull.project(from_pt),hull.project(to_pt)
    raw=substring(hull,i,j)
    if raw.length>hull.length/2:
        high=substring(hull,max(i,j),hull.length)
        low=substring(hull,0,min(i,j))
        raw=sh.LineString([*high.coords,*list(low.coords)[1:]])
        if i<j:
            raw=sh.reverse(raw)
    assert raw.length<270 and raw.distance(corridor.boundary)<1e-5
    sections=np.linspace(0,raw.length,len(ids)+1)

    def relocate(key,line,why):
        idx=lookup[key]
        m,o,t=rows[idx]
        pts=np.round(sh.get_coordinates(line),6)
        pts=np.array([x for j,x in enumerate(pts) if not j or np.linalg.norm(x-pts[j-1])>1e-5])
        rows[idx]=m,dict(o,estimate=why),walls(pts,t[:,:,2].min(),t[:,:,2].max())

    for key,a,b in zip(ids,sections,sections[1:]):
        relocate(key,substring(raw,a,b),"Include both US 1 through lanes at Hanson Ave.")
    streets={r["id"]:r["geom"] for r in layers.roads()}
    for road in [737164,353700]:
        key=f"X-ROAD-VGIN-{road}"
        cut=streets[road].intersection(raw)
        if cut.is_empty:
            continue
        s=raw.project(cut)
        relocate(key,substring(raw,max(0,s-11),min(raw.length,s+11)),"Rejoin the revised US 1 perimeter.")
    notes["hanson"]=dict(edge_ids=ids,added_m2=inside.union(corridor).area-inside.area,
                         road_clear_m=min(raw.distance(streets[k]) for k in (650643,650644,737165)))
    # The B4 VA 3 south wall turned into the channel. Follow the estimated
    # far-bank waterline to the actual edge instead. Remain below the deck.
    end=rows[lookup["edge:12550"]][2]
    bank=sh.LineString([[906.106,-1534.487],[908.771,-1543.597],[911.523,-1544.972],[921.5,-1576]])
    p=bank.intersection(sh.LineString(np.vstack([end[0,0,:2],end[1::2,1,:2]])))
    assert p.geom_type=="Point"
    ss=np.linspace(0,bank.project(p),8)
    for i,(a,b) in enumerate(zip(ss,ss[1:])):
        key=f"under_deck:{17+i}"
        part=substring(bank,a,b)
        xy=sh.get_coordinates(part)
        idx=lookup[key]
        m,o,t=rows[idx]
        rows[idx]=m,dict(o,estimate="Close the far-bank VA 3 approach along the estimated shore."),walls(xy,-5.863,8.)
    notes["va3_return"]=dict(end=list(p.coords[0]),height_m=8.)



def station(rows,notes):
    rail=Surface([("rail",t[-o["elevated_faces_at_end"]:]) for m,o,t in rows
                  if m["kind"]=="rail" and o["origin_id"] in ("NTAD_NARN:392097","NTAD_NARN:392021")])
    tracks={r["id"]:r["geom"] for r in layers.rail() if r["id"] in (392097,392021)}
    p,q=sh.get_coordinates(tracks[392097])[[0,-1]]
    tangent=(q-p)/np.linalg.norm(q-p)
    n=tangent[[1,0]]*[-1,1]
    data=[]
    for name,tag in [("d9_0",2),("d0_9",3)]:
        v=np.load(BASE/f"work/ept_{name}_play.npy",mmap_mode="r")
        sel=(v[:,4]==tag)&(abs(v[:,0]-p[0])<60)&(abs(v[:,1]-p[1])<50)
        data.append(v[sel])
    points=np.vstack(data)
    results={}
    for i,(m,o,t) in enumerate(rows):
        if not o.get("station_canopy"):
            continue
        original=footprint(t)
        poly=original
        key=o["id"]
        if key=="VGIN:2316747":
            # Beyond 8 m transversely the returns no longer show continuous
            # platform support. Preserve the unmodified source in the archive.
            poly=sh.intersection(poly,sh.union_all(list(tracks.values())).buffer(8),grid_size=.001)
        poly=sh.orient_polygons(poly)
        roof=t[:,:,2].max()
        floor=roof-.4
        top=sh.get_coordinates(sh.constrained_delaunay_triangles(poly)).reshape(-1,4,2)[:,:3]
        top=np.dstack([top,np.full(top.shape[:2],roof)])
        top=clean(top,"road")
        body=[top,top[:,::-1]-[0,0,.4],walls(sh.get_coordinates(poly),floor,roof)]
        offsets=[]
        for dist in np.arange(-27,34,12):
            d=-4.5 if key=="VGIN:2316729" else 6.392
            mid=p+dist*tangent+d*n
            xy=np.array([mid+.063*(a*tangent+b*n) for a,b in [(-1,-1),(1,-1),(1,1),(-1,1),(-1,-1)]])
            assert poly.covers(sh.Polygon(xy)),(key,dist)
            h=rail.at(xy)[0]
            assert np.isfinite(h).all() and floor-h.max()>3
            body.append(walls(xy,h-.01,floor))
            offsets.append(float(abs(d)-.063))
        cloud=points[sh.contains_xy(poly.buffer(-.2),points[:,0],points[:,1])]
        roof_count=len(np.unique(cloud[(cloud[:,3]==1)&(abs(cloud[:,2]-roof)<.65),:3],axis=0))
        assert roof_count>70
        o.update(estimate="Elevated canopy and approximate uprights, no lower building inferred.",
                 source_area_m2=original.area,modeled_area_m2=poly.area,roof_support=roof_count)
        rows[i]=dict(m,kind="building_provisional",color=[.75,.45,.4]),o,np.vstack(body)
        results[key]=dict(roof_m=roof,unique_roof_points=roof_count,plan_m2=poly.area,
                          source_m2=original.area,uprights=len(offsets),axis_margin_m=min(offsets))
    notes["station"]=results


def connector(rows,notes):
    # 3DEP unclassified returns over both separated carriageways cluster near
    # 40.3 and 45.6 m while ground returns are approximately 33.5 m.
    for i,(m,o,t) in enumerate(rows):
        if o["id"]!=CONNECTOR:
            continue
        p=footprint(t)
        points=sh.get_coordinates(p)[:-1]
        floor=40.3
        top=t[:,:,2].max()
        lo=t[:,:,2].min()
        body=t.copy()
        body[:,:,2][body[:,:,2]==lo]=floor
        pieces=[body]
        for selection in (points[:,0]<-1717,points[:,0]>-1667):
            shape=sh.orient_polygons(sh.MultiPoint(points[selection]).convex_hull)
            assert shape.area>30
            pieces.append(walls(sh.get_coordinates(shape),lo,floor))
        o.update(connector=True,estimate="UMW pedestrian bridge above US 1. Approximate underside and end towers.",
                 underside_m=floor)
        rows[i]=dict(m,kind="building_provisional",color=[.75,.45,.4]),o,np.vstack(pieces)
        notes["connector"]=dict(id=CONNECTOR,underside_m=floor,roof_m=top,source_area_m2=p.area)
        break



def smooth_landings(xy,ground,high,ix,paved,up):
    """Share contact movement between grade and low approach facets.

    Adjust only near the toe, never high overpasses or existing C2 seams.
    Include neighboring pavement in the same slope constraints.
    """
    count=len(ground)
    delta=high-ground
    lifted=delta>0.
    active=np.zeros(count,bool)
    active[np.unique(up)]=True
    eligible=(abs(xy).max(1)>505)&active
    mutable=np.r_[eligible&(~lifted),eligible&lifted&(delta<2.5)]
    z=np.r_[ground,high]
    start=z.copy()
    base=ix[paved]
    base=base[mutable[:count][base].any(1)]
    faces=np.vstack([base,up+lifted[up]*count])
    pts=xy[faces%count]
    a,b=pts[:,1]-pts[:,0],pts[:,2]-pts[:,0]
    area=a[:,0]*b[:,1]-a[:,1]*b[:,0]
    gradient=(np.roll(pts,-1,axis=1)-np.roll(pts,1,axis=1))/area[:,None,None]
    for _ in range(60):
        vec=np.einsum("ijk,ij->ik",gradient,z[faces])
        mag=np.linalg.norm(vec,axis=1)
        bad=np.flatnonzero((mag>.321)&mutable[faces].any(1))
        if len(bad)==0:
            break
        for i in bad:
            indices=faces[i]
            v=z[indices]@gradient[i]
            slope=np.linalg.norm(v)
            if slope<.32:
                continue
            adjust=(gradient[i]@(v/slope))*mutable[indices]
            denom=adjust@adjust
            if denom<1e-8:
                continue
            out=z[indices]-adjust*((slope-.32)/denom)
            offsets=indices%count
            minimum=np.where(indices>=count,ground[offsets]+.003,start[indices]-1.5)
            z[indices]=np.clip(out,minimum,start[indices]+1.5)
    ground[:]=z[:count]
    high[:]=np.where(lifted,z[count:],ground)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name")
    args=parser.parse_args()
    if not args.name.isalnum() or not __debug__ or (OUT/args.name).exists():
        raise SystemExit("Use Python assertions and a fresh alphanumeric output directory")
    run(OUT/args.name)
