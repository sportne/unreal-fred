"""Offline C1 road/ground checks on the exported file, in local metres."""
import argparse
from collections import Counter
from c1_surface import (SOURCE, OUT, BOUNDS, KEYS, CAP_IDS, RAMP, BRIDGE, records, subset, json, sh, np, sha256)


def routes():
    """VGIN centreline, sampled both ways at 0.5 m with a 1.2 m right offset."""
    import layers
    roads={r["id"]:r["geom"] for r in layers.roads()}
    line=sh.line_merge(sh.MultiLineString([roads[i] for i in [353127,353133,353506,353509,353492,353664]]))
    if line.coords[0][0]>0:
        line=sh.reverse(line)
    line=line.intersection(sh.box(-229,-223,228,224))
    q=sh.get_coordinates(sh.line_interpolate_point(line,np.arange(0,line.length,.5)))
    u=np.gradient(q,axis=0)
    u/=np.linalg.norm(u,axis=1)[:,None]
    v=u[:,[1,0]]*[1,-1]
    return dict(east=np.round(q+v*1.2,4).tolist(),west=np.round(q-v*1.2,4)[::-1].tolist())


def omitted_sources():
    n=0
    for p in sorted((SOURCE/"tiles").glob("T_*.json")):
        if p.stem[2:] in KEYS:
            continue
        for m in json.loads(p.read_bytes())["meshes"]:
            if m["kind"] not in ("road","rail","bridge_structure"):
                continue
            vv=np.asarray(m["vertices"])
            ff=np.asarray(m["faces"])
            for o in m["objects"]:
                i=o["face_start"]
                n+=1
                assert not len(subset(vv[ff[i:i+o["face_count"]]],False)),o["id"]
    return n


def joins(rows,surface,road,outer):
    from scipy.spatial import cKDTree
    from greybox import StreetTie
    tie=StreetTie()
    fixed=SOURCE.parent/"protect"
    own=json.loads((fixed/"ownership_local.geojson").read_bytes())
    retained=sh.geometry.shape(next(f["geometry"] for f in own["features"]
                                    if f["properties"]["name"]=="visible_ground_authored")).union(tie.mask).buffer(0)
    rim=max(sh.get_parts(retained.buffer(.005).buffer(-.005)),key=lambda p:p.area).exterior
    ref=json.loads((fixed/"seam.json").read_bytes())
    pts=np.array([[p["x"],p["y"],p["z"]] for p in ref["vertices"]+ref["legacy_street_vertices"]])
    v=pts[sh.distance(sh.points(pts[:,:2]),rim)<.002]
    vv=outer.reshape(-1,3)
    dd,idx=cKDTree(vv[:,:2]).query(v[:,:2])
    dz=abs(vv[idx,2]-v[:,2])
    ends={}
    outside={tuple(sorted(map(tuple,e))) for e in outer}
    for m,o,t in rows:
        if m["kind"]!="road":
            continue
        border=np.array(list(set(edges(t)) & outside))
        if not border.size:
            continue
        pts=np.unique(border.reshape(-1,3),axis=0)
        dist=sh.distance(sh.points(pts[:,:2]),tie.mask.boundary)
        near=pts[dist < .001]
        if len(near):
            err=abs(tie.fit(near[:,:2],near[:,2])-near[:,2])
            ends[o["id"]]=dict(name=o["name"],vertices=len(near),max_xy_m=dist[dist<.001].max(),max_z_m=err.max())
    missing=sh.box(*BOUNDS).difference(retained).difference(surface)
    counts={}
    waypoints=routes()
    saved=OUT/"routes.json"
    if saved.exists():
        assert json.loads(saved.read_bytes())==waypoints
    else:
        saved.write_text(json.dumps(waypoints))
    for k,q in waypoints.items():
        pts=sh.points(q)
        counts[k]=dict(probes=len(q),generated=int(sh.covers(road,pts).sum()),
                       retained=int(sh.covers(retained,pts).sum()),hits=int(sh.covers(road.union(retained),pts).sum()))
        assert counts[k]["hits"] == len(q)
    assert dd.max()<=.002 and dz.max()<=.001 and len(v)==664 and len(ends)==8
    assert max(r["max_z_m"] for r in ends.values())<.001
    assert not surface.intersection(retained.buffer(-.001)).area and not missing.buffer(-.001).area
    return dict(rim_vertices=len(v),max_rim_xy_m=dd.max(),max_rim_z_m=dz.max(),ends=ends,
                overlap_raw_m2=surface.intersection(retained).area,gap_raw_m2=missing.area,
                overlap_after_1mm_inset_m2=0,gap_after_1mm_inset_m2=0,william=counts)


def surfaces(rows):
    ground, roads, decks = [], [], []
    for m,o,t in rows:
        if m["kind"] in ("terrain","riverbed"):
            ground.extend(t)
        if m["kind"] == "road":
            count = len(t) if o["id"] == BRIDGE else o.get("elevated_faces_at_end",0)
            roads.extend(t[:len(t)-count])
            decks.extend(t[len(t)-count:])
    return tuple(map(np.asarray,(ground,roads,decks)))


def edges(v):
    return Counter(tuple(sorted((tuple(p),tuple(q)))) for tri in v for p,q in zip(tri, tri[[1,2,0]]))


def z(t,q):
    n = np.cross(t[:,1]-t[:,0], t[:,2]-t[:,0])
    return t[:,0,2]-((q-t[:,0,:2])*n[:,:2]).sum(1)/n[:,2]


def clearance(ground,deck):
    # Two planes have their extreme differences at the vertices of their overlap.
    lower = sh.polygons(ground[:,:,:2])
    upper = sh.polygons(deck[:,:,:2])
    i,j = sh.STRtree(lower).query(upper, predicate="intersects")
    overlaps = sh.intersection(upper[i],lower[j])
    q, ip = sh.get_coordinates(overlaps,return_index=True)
    dz = z(deck[i[ip]],q)-z(ground[j[ip]],q)
    high = np.full(len(overlaps),-np.inf)
    np.maximum.at(high,ip,dz)
    flat = float(sh.area(overlaps[high<1e-6]).sum())
    return dict(min_m=float(dz.min()), max_m=float(dz.max()), intersections=len(dz),
                negative=int((dz < -1e-5).sum()), coplanar_m2=flat)


def read(path):
    for m in json.loads(path.read_bytes())["meshes"]:
        vv,ff = np.array(m["vertices"]),np.array(m["faces"])
        cursor = 0
        for o in m["objects"]:
            assert o["face_start"] == cursor and o["face_count"] > 0
            cursor += o["face_count"]
            yield m,o,vv[ff[o["face_start"]:cursor]]
        assert cursor == len(ff)


def check(folder):
    path = folder / "tiles/T_C1.json"
    assert json.loads((folder/"manifest.json").read_bytes())["tiles"][path.name]["sha256"] == sha256(path)
    new=list(read(path))
    old=list(records())
    table = {o["id"]:t for m,o,t in new}
    assert len(new)==len(table)
    origin = {o["id"]:o for m,o,t in old}
    assert set(origin)-set(table)==CAP_IDS
    for m,o,t in new:
        assert all(origin[o["id"]][k]==o[k] for k in ("source_mesh","source_tile","source_face_start","source_face_count"))
        f=t.astype(np.float32)
        area=np.cross(f[:,1]-f[:,0],f[:,2]-f[:,0])
        assert np.linalg.norm(area,axis=1).min()>2e-10,o["id"]
        multiplicity=Counter(tuple(sorted(map(tuple,a))) for a in t)
        assert set(multiplicity.values())==({2} if m["kind"]=="bridge_structure" else {1}),o["id"]
        if m["kind"] in ("road","terrain","water","riverbed"):
            assert np.all(area[:,2]>0),o["id"]
    g,r,d=surfaces(new)
    base,_,_=surfaces(old)
    actual=np.vstack((g,r))
    pp=sh.polygons(actual[:,:,:2])
    seen=sh.union_all(pp)
    expected=sh.union_all(sh.polygons(base[:,:,:2]))
    before=sh.union_all(sh.polygons(np.vstack([t for m,o,t in old if m["kind"]=="road"])[:,:,:2]))
    after=sh.union_all(sh.polygons(np.vstack((r,d))[:,:,:2]))
    ec=edges(actual)
    outer=np.array([k for k,c in ec.items() if c==1])
    dist=sh.distance(sh.points(outer[:,:,:2].mean(1)),expected.boundary)
    contacts=set(edges(g)).intersection(edges(r))
    seam=set(ec).intersection(edges(d))
    result=dict(objects=len(new),counts=dict(Counter(m["kind"] for m,o,t in new)),
                ground_m2=seen.area, uncovered_m2=expected.difference(seen).area,
                extra_m2=seen.difference(expected).area, overlap_m2=float(sh.area(pp).sum()-seen.area),
                road_m2=after.area, road_lost_m2=before.difference(after).area, road_added_m2=after.difference(before).area,
                road_overlap_m2=float(sh.area(sh.polygons(np.vstack((r,d))[:,:,:2])).sum()-after.area),
                open_interior_edges=int((dist>.001).sum()), max_edge_count=max(ec.values()),
                shared_road_ground_edges=len(contacts), shared_ramp_edges=len(seam),
                shared_deck_joint_edges=len(set(edges(table[RAMP])).intersection(edges(table[BRIDGE]))),
                deck_clearance=clearance(actual,d),tile_sha256=sha256(path),retained=joins(new,seen,after,outer),
                external_owners_checked=omitted_sources())
    assert max(abs(result["overlap_m2"]),abs(result["road_overlap_m2"]))<1e-6
    assert result["max_edge_count"]==2 and not result["open_interior_edges"]
    assert result["uncovered_m2"] < .005 and result["extra_m2"]<.005
    assert len(contacts)>2000 and result["shared_deck_joint_edges"]==4 and len(seam)>=5
    assert result["deck_clearance"]["negative"]==0 and result["deck_clearance"]["coplanar_m2"]<1e-6
    result["status"]="pass"
    print(json.dumps(result,indent=1))
    (folder/"checks.json").write_text(json.dumps(result,indent=1))
    return result


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("name")
    a=ap.parse_args()
    if not a.name.isalnum():
        raise SystemExit("Use an alphanumeric trial name")
    check(OUT/a.name)
