"""Single C2 downtown ring from pinned 4C sources. No writes to prior areas."""
from collections import Counter, defaultdict
from pathlib import Path
import os
import argparse
import json

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "Saved/phase4c/c2/geo"
os.environ["PHASE4C_OUT"] = str(OUT)
from common import BASE, sha256, np
from c1_surface import assemble, SOURCE, REVISION, BRIDGE
os.environ["PHASE4C_OUT"] = str(OUT)
import shapely as sh

PILOT = BASE / "c1/geo/final/tiles/T_C1.json"
PILOT_SHA = "6947e6d5bd7c6b5ac7f67e648b46a91ffa8761d729ef006c93432d7f6e4e46f9"
PUBLISHED = BASE / "c1/blender/publish/current.json"
PUBLISHED_SHA = "a3b8ff3ff3587b4f6f572dfacb585a9d16a195f0399cc5b801d3b458a396f1cf"
LOWER, UPPER = 250., 500.
FRAME = "local tmerc m, z NAVD88; UE=(100x,-100y,100(z-10))"
SURFACES = ("terrain", "riverbed", "water", "road")
WHOLE = ("building","building_provisional","trees")
RAIL_DUPLICATES = {"parapet:NTAD_NARN:391413:895","parapet:NTAD_NARN:391413:897"}


def read(path):
    return json.loads(path.read_bytes())


def pilot():
    assert sha256(PILOT) == PILOT_SHA
    return read(PILOT)


def source_records(kinds=None):
    """Visit every source tile including long features owned outside this area."""
    lock = SOURCE / "manifest.json"
    assert sha256(lock) == REVISION
    tiles = read(lock)["tiles"]
    for name,entry in sorted(tiles.items()):
        path = SOURCE / "tiles" / name
        assert sha256(path) == entry["sha256"]
        for m in read(path)["meshes"]:
            if m["kind"] == "backdrop" or kinds and m["kind"] not in kinds:
                continue
            v,f = np.array(m.pop("vertices")),np.array(m.pop("faces"))
            if not len(v) or (v[:,:2].max(0) < -UPPER).any() or (v[:,:2].min(0) > UPPER).any():
                continue
            for o in m.pop("objects"):
                i,n = o["face_start"],o["face_count"]
                if not n:
                    continue
                t = v[f[i:i+n]]
                xy = t[:,:,:2].reshape(-1,2)
                lo,hi = xy.min(0),xy.max(0)
                if (lo>=UPPER).any() or (hi<=-UPPER).any():
                    continue
                yield m, dict(o,source_tile=path.stem[2:],source_mesh=m["name"],
                              source_face_start=i,source_face_count=n), t, lo, hi


def whole_records(rows,prior):
    """Match C1's half-open bbox ownership. Never crop a building or tree cell."""
    owned = set()
    seen = set()
    for m,o,t,lo,hi in rows:
        if m["kind"] not in WHOLE:
            continue
        key = o["id"]
        center = (lo+hi)*.5
        if ((center >= -LOWER) & (center < LOWER)).all():
            assert key in prior, key
            owned.add(key)
            continue
        if not ((center >= -UPPER) & (center < UPPER)).all():
            continue
        assert key not in prior and key not in seen, key
        seen.add(key)
        if "overture" in o.get("height_src","").lower():
            # Drop all prior top elevations. Use only the independent footprint
            # area and grade of this mass in the same coarse B4 fallback rule.
            base,top = np.unique(t[:,:,2])
            footprint = sh.union_all(sh.polygons(t[np.all(t[:,:,2]==top,axis=1),:,:2]))
            assert footprint.area>0
            h = 4. if footprint.area<100 else 8.
            t[:,:,2] = np.where(t[:,:,2]==base,base,base+.3+h)
            o = dict(o,height_m=h,height_src="fallback_4_8m (provisional)",lidar_returns=0)
            m = dict(m,kind="building_provisional",name=m["name"]+"_Estimated",color=[.75,.45,.4])
        assert not any(tag in json.dumps(o).lower() for tag in ("overture","odbl")),key
        yield m,o,t
    expected = {o["id"] for m in pilot()["meshes"] if m["kind"] in WHOLE for o in m["objects"]}
    assert expected == owned, expected ^ owned


def save(dest, meshes, stage):
    assert sha256(PUBLISHED)==PUBLISHED_SHA
    scripts={name:sha256(Path(__file__).with_name(name)) for name in
             ("common.py","dem.py","layers.py","c1_surface.py","c2_surface.py")}
    inputs={f.relative_to(ROOT).as_posix():sha256(f) for pattern in
            ("raw/dem/dem*m_*.tif","raw/vgin_rcl/page_*.geojson") for f in sorted(BASE.glob(pattern))}
    path = dest / "tiles/T_C2.json"
    path.parent.mkdir(parents=True,exist_ok=False)
    data = dict(tile="C2",frame=FRAME,meshes=meshes)
    path.write_text(json.dumps(data,separators=(",",":"))+"\n",encoding="utf8",newline="\n")
    man = dict(revision=sha256(Path(__file__)),source="geo_b4",source_sha256=REVISION,
               pilot_sha256=PILOT_SHA,stage=stage,bounds=[-500,-500,500,500],exclude=[-250,-250,250,250],
               published_pilot_sha256=PUBLISHED_SHA,scripts=scripts,inputs=inputs,
               omitted_duplicate_guards=sorted(RAIL_DUPLICATES),
               sources="VGIN Q3 roads and Q4 buildings 2026, CC0. USGS 3DEP 2022, NHD, BTS NTAD rail. See tools/phase4c/PIPELINE.md.",
               estimates="Roof heights, bridge structure, canopy cover, road widths, terrain and river bed.",
               tiles={path.name:dict(sha256=sha256(path),bytes=path.stat().st_size,meshes=[m["name"] for m in meshes])})
    (dest/"manifest.json").write_text(json.dumps(man,indent=2)+"\n",encoding="utf8",newline="\n")
    print(path,man["tiles"][path.name]["sha256"],len(meshes),sum(len(m["objects"]) for m in meshes),flush=True)


def snapshot():
    ids = {o["id"] for m in pilot()["meshes"] for o in m["objects"]}
    rows = list(whole_records(source_records(WHOLE),ids))
    print(Counter(m["kind"] for m,o,t in rows))
    save(OUT/"whole",assemble(rows),"whole objects only for division screening")


def split(p,axis,value,sign):
    """Retain half-plane and complementary polygon, preserving winding."""
    inside,outside=[],[]
    for a,b in zip(p,p[1:]+p[:1]):
        d,e=(a[axis]-value)*sign,(b[axis]-value)*sign
        if d>=0:
            inside.append(a)
        if d<=0:
            outside.append(a)
        if d*e<0:
            q = a + (b-a)*(d/(d-e))
            q[axis]=value
            inside.append(q)
            outside.append(q)
    return inside,outside


def fan(poly):
    if len(poly)<3:
        return
    j=min(range(len(poly)),key=lambda i:tuple(poly[i]))
    q=poly[j:]+poly[:j]
    for i in range(1,len(q)-1):
        yield q[0],q[i],q[i+1]


def planes(radius):
    return [(0,-radius,1),(0,radius,-1),(1,-radius,1),(1,radius,-1)]


def partial(tri,inner,outer):
    poly = list(tri)
    for args in planes(outer):
        poly,_ = split(poly,*args)
    if len(poly)<3:
        return
    xy = np.asarray(poly)[:,:2]
    if (xy.max(0)<=-inner).any() or (xy.min(0)>=inner).any():
        yield from fan(poly)
        return
    for args in planes(inner):
        poly,external = split(poly,*args)
        yield from fan(external)
        if len(poly)<3:
            break


def crop(t,inner=LOWER,outer=UPPER):
    xy = t[:,:,:2]
    lo,hi=xy.min(1),xy.max(1)
    mask=(lo<outer).all(1) & (hi>-outer).all(1)
    mask&=~((lo>=-inner)&(hi<=inner)).all(1)
    direct=mask & ((lo>=-outer)&(hi<=outer)).all(1) & ((hi<=-inner)|(lo>=inner)).any(1)
    extra=[q for tri in t[mask & ~direct] for q in partial(tri,inner,outer)]
    return t[direct] if not extra else np.concatenate([t[direct],np.asarray(extra)])


def clean(t,kind):
    t = np.round(t,6)
    q=t.astype(np.float32)
    n=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0])
    if kind in SURFACES or kind=="rail":
        flip=n[:,2]<0
        t[flip]=t[flip,::-1]
        return t[abs(n[:,2])>2e-8]
    return t[np.linalg.norm(n,axis=1)>2e-8]


def ring_records(rows,prior):
    for m,o,t,lo,hi in rows:
        kind=m["kind"]
        if kind in WHOLE:
            continue
        if (lo>=-LOWER).all() and (hi<=LOWER).all():
            continue
        cut=clean(crop(t),kind)
        if not len(cut):
            continue
        key=o["id"]
        if key in RAIL_DUPLICATES:
            continue
        if kind in ("rail","bridge_structure","barrier"):
            # Two rail owners meet at the blocked SE abutment. Align their
            # 1–2 mm coordinate discrepancies on deck, guard and fascia alike.
            for a,b in [((488.987,-474.709),(488.989,-474.709)),
                        ((492.802,-482.491),(492.801,-482.491)),
                        ((494.709,-486.382),(494.708,-486.383))]:
                site=cut[:,:,:2]
                site[np.all(site==a,axis=2)]=b
            if key=="fascia:+02_+00":
                # Companion duplicate end faces. The adjacent owner supplies
                # both strips and the separate full rail blocker remains.
                cap=np.isin(cut[:,:,0],[488.989,490.895,492.801,494.708]).all(axis=1)
                assert cap.sum()==16
                cut=cut[~cap]
        cross = key in prior or (lo < -UPPER).any() or (hi > UPPER).any()
        # Keep one contiguous face range per origin within this area, including
        # roads that leave the crop multiple times.
        yield m,dict(o,id=key+":C2" if cross else key,origin_id=key),cut


def grade_fit(surface,labels,rows):
    """Retain all edge heights. Follow the 2 m DEM along ordinary streets.

    The 10 m B4 lattice picks up side slopes beside narrow roads. Project the
    road surface back to its VGIN centre for elevation, blending into the local
    bare elevation around junctions where competing alignments would jump.
    """
    import dem
    import layers
    from scipy.spatial import cKDTree
    rcl={r["id"]:r["geom"] for r in layers.roads()}
    roads={o["id"]:rcl[int(o["origin_id"].split(":")[1])]
           for m,o,_ in rows if m["kind"]=="road" and not o.get("bridge")}
    pts,ids=np.unique(surface.reshape(-1,3),axis=0,return_inverse=True)
    ids=ids.reshape(-1,3)
    chosen=np.unique(ids[np.isin(labels,list(roads))])
    q=pts[chosen,:2]
    tree=sh.STRtree(list(roads.values()))
    points=sh.points(q)
    lines=tree.geometries[tree.nearest(points)]
    axis=sh.get_coordinates(sh.line_interpolate_point(lines,sh.line_locate_point(lines,points)))
    nodes=np.vstack([sh.get_coordinates(g)[[0,-1]] for g in roads.values()])
    station=np.clip((cKDTree(nodes).query(q)[0]-4)/6,0,1)
    ref=dem.best(q)
    dst=ref+station*(dem.best(axis)-ref)
    radius=abs(q).max(1)
    weight=np.clip(np.minimum(radius-LOWER,UPPER-radius)/10,0,1)
    # Preserve the exact far landing of the bridge beyond the playable stop.
    weight*=np.clip((np.linalg.norm(q-[406,191],axis=1)-16)/12,0,1)
    assert np.isfinite(dst).all()
    # Tiny triangular slivers beside junctions can amplify small discrepancies
    # to a near-vertical face. Limit road slopes first, then fit the adjoining
    # ground on its side. Preserve existing banks and both perimeter loops.
    original=pts[:,2].copy()
    pts[chosen,2]+=weight*(dst-pts[chosen,2])
    free=np.zeros(len(pts),bool)
    free[chosen]=weight>0
    paved=np.isin(labels,list(roads))
    affected=free[ids].any(1)
    faces=ids[affected]
    xy=pts[faces,:2]
    twice=np.cross(surface[affected,1]-surface[affected,0],surface[affected,2]-surface[affected,0])[:,2]
    grad=(np.roll(xy,-1,axis=1)-np.roll(xy,1,axis=1)) / twice[:,None,None]
    # The gradient is rotated through a right angle here. Its magnitude and
    # projection onto each movable coordinate are unchanged.
    def slopes(z):
        return np.einsum("ijk,ij->ik",grad,z[faces])
    road=paved[affected]
    limits=np.maximum(.55,np.linalg.norm(slopes(original),axis=1))
    limits[road]=.32
    margin=abs(pts[:,:2]).max(1)
    soil=(margin>LOWER)&(margin<UPPER)
    soil[np.unique(ids[paved])]=False
    soil[np.unique(ids[np.char.startswith(labels.astype(str),"riverbed:")])]=False
    soil[np.linalg.norm(pts[:,:2]-[406,191],axis=1)<20]=False
    for _ in range(12):
        bad=np.flatnonzero(np.linalg.norm(slopes(pts[:,2]),axis=1)>limits+.001)
        if not len(bad):
            break
        for k in bad:
            idx=faces[k]
            vec=pts[idx,2]@grad[k]
            mag=np.linalg.norm(vec)
            if mag<=limits[k]:
                continue
            move=(free[idx] if road[k] else soil[idx])*(grad[k]@(vec/mag))
            if move@move>1e-9:
                delta=(mag-limits[k])*move/(move@move)
                pts[idx,2]-=np.clip(delta,-.06,.06)
    return pts[ids]


def ground_partition(rows,extra,edge_z,apron,whole):
    """Partition the B4 terrain once. Neighboring grade owners reuse vertices."""
    grades = [(o["id"],t) for m,o,t in rows if m["kind"] in ("terrain","riverbed")]
    originals = np.concatenate([np.repeat(k,len(t)) for k,t in grades])
    tri=np.vstack([t for k,t in grades])
    planes_=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
    ground=sh.polygons(tri[:,:,:2])
    zmap={tuple(p[:2]):p[2] for p in tri.reshape(-1,3)}
    zmap.update(edge_z)
    roads = {o["id"]:sh.union_all(sh.polygons(t[:,:,:2]),grid_size=.001)
             for m,o,t in rows if m["kind"]=="road" and not o.get("bridge")}
    # Mia and Day have locally narrower usable widths than the lane estimate.
    # Keep whole building outlines and let ordinary ground run beneath them.
    blocks=[sh.union_all(sh.polygons(t[:,:,:2])) for m,o,t in whole if m["kind"].startswith("building")]
    blocks_index=sh.STRtree(blocks)
    for key,p in roads.items():
        for j in sorted(blocks_index.query(p,predicate="intersects")):
            roads[key]=roads[key].difference(blocks[j])
    roads.update(extra)
    keys=sorted(roads,key=lambda k:(k not in extra,k))
    masks=[roads[k] for k in keys]
    frame=sh.union_all([*sh.boundary(ground),*sh.boundary(masks),apron.boundary],grid_size=.001)
    cells=sh.get_parts(sh.polygonize(sh.get_parts(frame)))
    probes=sh.point_on_surface(cells)
    owner=np.full(len(cells),-1)
    tree=sh.STRtree(ground)
    i,j=tree.query(probes,predicate="within")
    owner[i]=j
    # B4 dropped four 0.044944 m2 shoreline tips. Restore only these
    # enclosed faces from their three existing incident vertex elevations.
    inside=(np.abs(sh.get_coordinates(probes)).max(1)>LOWER)
    missing=np.flatnonzero((owner<0)&inside)
    for idx in missing:
        coords=sh.get_coordinates(cells[idx])
        assert cells[idx].area<.05 and len(coords)==4
        assert all(tuple(p) in zmap for p in coords)
        neighbors=tree.query(cells[idx],predicate="intersects")
        owner[idx]=next(j for j in sorted(neighbors) if originals[j].startswith("terrain:"))
    valid=owner>=0
    cells,owner,probes=cells[valid],owner[valid],probes[valid]
    label=originals[owner].astype(object)
    i,j=sh.STRtree(masks).query(probes,predicate="within")
    for idx in reversed(range(len(keys))):
        label[i[j==idx]]=keys[idx]
    sub,part=sh.get_parts(sh.constrained_delaunay_triangles(cells),return_index=True)
    xy=sh.get_coordinates(sub).reshape(-1,4,2)[:,:3]
    parent=owner[part]
    ref,normal=tri[parent,0],planes_[parent]
    z=ref[:,2:3]-((xy-ref[:,None,:2])*normal[:,None,:2]).sum(2)/normal[:,2:3]
    z=np.array([zmap.setdefault(tuple(p),h) for p,h in zip(xy.reshape(-1,2),z.flat)]).reshape(-1,3)
    xyz=np.dstack([xy,z])
    faces=label[part]
    # Grid snapping can leave a thin triangle between two fragments of
    # one road. Continue the previous owner's label across the entire cut.
    previous={}
    for m in pilot()["meshes"]:
        if m["kind"]!="road":
            continue
        for o in m["objects"]:
            if o.get("bridge"):
                continue
            a=o["face_start"]
            for face in m["faces"][a:a+o["face_count"]]:
                border=[tuple(m["vertices"][i][:2]) for i in face
                        if max(map(abs,m["vertices"][i][:2]))==LOWER]
                if len(border)==2:
                    previous[tuple(sorted(border))]=o["id"]+":C2"
    mask=np.max(abs(xy),axis=2)==LOWER
    for i in np.flatnonzero(mask.sum(1)==2):
        k=previous.get(tuple(sorted(map(tuple,xy[i,mask[i]]))))
        if k and k!=faces[i]:
            assert faces[i].startswith("terrain:") and k in roads and sub[i].area<.001
            faces[i]=k
    xyz=grade_fit(xyz,faces,rows)
    result={k:clean(xyz[faces==k],"terrain") for k in sorted(set(faces))}
    return result, xyz[sh.contains(apron,probes)[part]]


# Chatham's far edge is already beyond the playable abutment blocker.
# Keep the elevated deck to its last full cross section before the rise
# meets grade, then transition over one 4.7 m bay into the common surface.
JOIN=np.array([[395.530,197.524,11.873],[401.368,181.760,11.854]])
LAND=np.array([[399.961,199.147],[405.759,183.369]])


def landing(t):
    def side(line):
        a,b=line[:,:2]
        return (t[:,:,:2].mean(1)-a)@np.array([a[1]-b[1],b[0]-a[0]])
    elevated = t[side(JOIN)<0]
    transition = t[(side(JOIN)>0)&(side(LAND)<0)]
    at_grade = t[side(LAND)>0]
    assert len(transition)==2
    return elevated,transition,at_grade


def fixed_edge():
    heights={}
    for m in pilot()["meshes"]:
        if m["kind"] not in ("road","terrain","riverbed"):
            continue
        for o in m["objects"]:
            if o["id"]==BRIDGE:
                continue
            start=o["face_start"]
            for idx in m["faces"][start:start+o["face_count"]]:
                for i in idx:
                    x,y,z=m["vertices"][i]
                    if abs(x)==LOWER or abs(y)==LOWER:
                        assert heights.setdefault((x,y),z)==z
    return heights


def conform(rows,whole):
    [(br,bt)] = [(o["id"],t) for m,o,t in rows if o["origin_id"]==BRIDGE]
    raised,transition,flat=landing(bt)
    tail=sh.union_all(sh.polygons(flat[:,:,:2]),grid_size=.001)
    apron=sh.union_all(sh.polygons(transition[:,:,:2]),grid_size=.001)
    grades,bay=ground_partition(rows,{br:tail},fixed_edge(),apron,whole)
    # Use the same XY triangulation on the last bay and its substrate.
    # Interpolate the clearance at the deck edge down to zero at the toe.
    p=bay.reshape(-1,3)
    near=sh.LineString(JOIN[:,:2])
    toe=sh.LineString(LAND)
    pts=sh.points(p[:,:2])
    start=sh.distance(pts,near)
    end=sh.distance(pts,toe)
    u=sh.line_locate_point(near,pts,normalized=True)
    high=JOIN[0,2]+u*(JOIN[1,2]-JOIN[0,2])
    weight=np.where(start<.001,1.,np.where(end<.001,0.,end/(start+end)))
    p[:,2]+=weight*np.maximum(high-p[:,2],.05)
    join=np.unique(p[start<.001],axis=0)
    join=join[np.argsort((join[:,:2]-JOIN[0,:2])@(JOIN[1,:2]-JOIN[0,:2]))]
    assert np.allclose(join[[0,-1]],JOIN,atol=1e-5,rtol=0)
    hit=np.isin(raised[:,:,0],JOIN[:,0])
    j,=np.flatnonzero(hit.sum(1)==2)
    vertex,=raised[j,~hit[j]]
    seams=[[vertex,a,b] for a,b in zip(join,join[1:])]
    deck=clean(np.vstack([np.delete(raised,j,axis=0),seams,bay]),"road")
    grades[br]=np.vstack([grades[br],deck])
    for m,o,t in rows:
        key=o["id"]
        if key==br:
            o=dict(o,elevated_faces_at_end=len(deck))
        if m["kind"] in ("terrain","riverbed","road"):
            if key not in grades:
                raise ValueError(f"No independent surface remains for {key}")
            t=grades[key]
        yield m,o,t


def lowest_grades(ground,footprints):
    """Exact minima of each planar facet over each intersecting footprint."""
    tree=sh.STRtree(sh.polygons(ground[:,:,:2]))
    i,j=tree.query(footprints,predicate="intersects")
    overlap=sh.intersection(np.asarray(footprints)[i],tree.geometries[j])
    xy,k=sh.get_coordinates(overlap,return_index=True)
    tri=ground[j[k]]
    n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
    heights=tri[:,0,2]-((xy-tri[:,0,:2])*n[:,:2]).sum(1)/n[:,2]
    out=np.full(len(footprints),np.inf)
    np.minimum.at(out,i[k],heights)
    assert np.isfinite(out).all()
    return out


def foundations(whole,site):
    """Close exposed bases without moving footprints, street edges or roofs."""
    ground=[]
    for m,o,t in site:
        if m["kind"] in ("terrain","riverbed","road"):
            ground.append(t[:len(t)-o.get("elevated_faces_at_end",0)])
    for m in pilot()["meshes"]:
        if m["kind"] in ("terrain","riverbed","road"):
            tri=np.asarray(m["vertices"])[np.asarray(m["faces"])]
            for o in m["objects"]:
                if not o.get("bridge"):
                    start=o["face_start"]
                    ground.append(tri[start:start+o["face_count"]])
    # Include the immediate B4 neighbors as grade witnesses for the full
    # length of walls owned by C2 that continue outside the 500 m limit.
    for x in range(-2,2):
        for y in range(-2,2):
            if x in (-1,0) and y in (-1,0):
                continue
            data=read(SOURCE/"tiles"/f"T_{x:+03d}_{y:+03d}.json")
            for m in data["meshes"]:
                if m["kind"] in ("terrain","riverbed"):
                    tri=np.asarray(m["vertices"])[np.asarray(m["faces"])]
                    ground.append(tri[abs(tri[:,:,:2]).max((1,2))<650])
    blocks=[(o,t) for m,o,t in whole if m["kind"].startswith("building")]
    masks=[sh.union_all(sh.polygons(t[np.all(t[:,:,2]==t[:,:,2].max(),axis=1),:,:2]))
           for o,t in blocks]
    lows=lowest_grades(np.vstack(ground),masks)
    for (o,t),low in zip(blocks,lows):
        floor=t[:,:,2].min()
        if floor>low:
            lowered=float(np.floor((low-.1)*1000)/1000)
            t[:,:,2][t[:,:,2]==floor]=lowered
            o.update(original_base_m=float(floor),base_m=lowered,
                     foundation="Estimated skirt to 10 cm below lowest intersecting grade. Roof unchanged.")


def build(dest):
    allrows=list(source_records())
    ids={o["id"] for m in pilot()["meshes"] for o in m["objects"]}
    whole=list(whole_records(allrows,ids))
    other=list(ring_records(allrows,ids))
    print("Origin candidates",len(allrows),"whole",len(whole),"partial",len(other),flush=True)
    site=list(conform(other,whole))
    foundations(whole,site)
    result=assemble(whole+site)
    save(dest,result,"ring")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name")
    arg=parser.parse_args()
    if not arg.name.isalnum():
        raise SystemExit("Choose a fresh alphanumeric output name")
    if arg.name=="whole":
        snapshot()
    else:
        build(OUT/arg.name)
