"""Check a frozen downtown ring, including the published C1 junction."""
from c2_surface import (OUT, ROOT, PILOT, PILOT_SHA, PUBLISHED, PUBLISHED_SHA, REVISION,
                        WHOLE, SURFACES, LOWER, UPPER, RAIL_DUPLICATES,
                        sh, np, sha256, read, source_records, crop, clean, lowest_grades)
from c1_surface import subset, CAP_IDS, KEYS
from c1_check import read as records, edges, clearance, surfaces
from c2_routes import write
from collections import Counter, defaultdict
from pathlib import Path
import argparse


def live():
    bundle=read(PUBLISHED)
    assert not bundle["missing"]
    assert all(i["position"]==[0,0,0] and not i["yaw"] for i in bundle["instances"])
    for m in bundle["meshes"]:
        t=np.asarray(m["vertices"])[np.asarray(m["faces"])]
        for o in m["objects"]:
            yield m,o,t[o["start"]:o["start"]+o["count"]]


def rim(rows,radius):
    result=defaultdict(list)
    for m,o,t in rows:
        if m["kind"] in WHOLE:
            continue
        key=(m["kind"],o.get("origin_id",o["id"]))
        for edge in edges(t):
            mid=(np.array(edge[0][:2])+edge[1][:2])*.5
            if abs(abs(mid).max()-radius)<1e-5:
                result[key].append(edge)
    return result


def seam(new,old):
    # Check a bijection by origin and both 3D endpoints. Fascia surfaces
    # intentionally include reversed pairs, counted once as geometric edges.
    assert new.keys()==old.keys(),new.keys()^old.keys()
    report={}
    for (kind,key),edges_ in sorted(new.items()):
        a,b=np.array(edges_),np.array(old[kind,key])
        assert a.shape==b.shape,(kind,key,a.shape,b.shape)
        distance=np.minimum(abs(a[:,None]-b).max((2,3)),abs(a[:,None]-b[:,::-1]).max((2,3)))
        idx=np.argmin(distance,axis=1)
        err=float(distance.min(1).max())
        assert len(set(idx))==len(a) and err<.0001,(kind,key,err)
        totals=report.setdefault(kind,dict(edges=0,max_component_m=0))
        totals["edges"]+=len(a)
        totals["max_component_m"]=max(totals["max_component_m"],err)
    return report


def roster(rows,old,source):
    prior={o["id"] for m,o,t in old}
    keys={o["id"] for m,o,t in rows}
    assert not prior&keys and len(rows)==len(keys)
    seen={o.get("origin_id",o["id"]) for m,o,t in rows}
    assert len(seen)==len(rows)
    inner={o["id"] for m,o,t in old if m["kind"]=="barrier"}
    before=set()
    expected=set()
    for m,o,t,lo,hi in source:
        k=m["kind"]
        if k=="barrier" and len(subset(t,False)):
            before.add(o["id"])
        if k in WHOLE:
            x=(lo+hi)/2
            if ((x>=-LOWER)&(x<LOWER)).all():
                assert o["id"] in prior
                continue
            if not ((x>=-UPPER)&(x<UPPER)).all():
                continue
        elif not len(clean(crop(t),k)):
            continue
        expected.add(o["id"])
    assert before==inner|CAP_IDS,before^inner
    assert expected==seen|RAIL_DUPLICATES,expected^seen
    for m,o,t in rows:
        kind=m["kind"]
        if kind.startswith("building"):
            assert m["collision"]==(o["zone"]=="play")
        else:
            assert m["collision"]==(kind not in {"trees","bridge_structure","water"})
        f=t.astype(np.float32)
        n=np.cross(f[:,1]-f[:,0],f[:,2]-f[:,0])
        assert np.linalg.norm(n,axis=1).min()>2e-10,o["id"]
        mult=Counter(tuple(sorted(map(tuple,a))) for a in t)
        assert set(mult.values())==({2} if kind=="bridge_structure" else {1}),o["id"]
        if kind in SURFACES or kind=="rail":
            assert (n[:,2]>0).all(),o["id"]
    remote=[o["id"] for m,o,t in rows if m["kind"]=="road" and o["source_tile"] not in KEYS]
    return dict(counts=dict(Counter(m["kind"] for m,o,t in rows)),outside_road_owners=remote,
                pilot_barriers=len(inner),removed_pilot_caps=sorted(CAP_IDS),
                removed_duplicate_rail_guards=sorted(RAIL_DUPLICATES))


def floors(rows,site,source):
    blocks={o["id"]:(o,t) for m,o,t in rows if m["kind"].startswith("building")}
    masks=[sh.union_all(sh.polygons(t[np.all(t[:,:,2]==t[:,:,2].max(),axis=1),:,:2]))
           for o,t in blocks.values()]
    z=lowest_grades(site,masks)
    before={o["id"]:t for m,o,t,_,_ in source if o["id"] in blocks}
    old=np.array([before[key][:,:,2].min() for key in blocks])
    bottom=np.array([t[:,:,2].min() for o,t in blocks.values()])
    assert (bottom<=z).all() and (bottom<=old).all()
    assert all(abs(t[:,:,2].min()-o["base_m"])<=.005001 for o,t in blocks.values())
    for key,(o,t) in blocks.items():
        assert np.array_equal(before[key][:,:,:2],t[:,:,:2])
        if key!="VGIN:2321430":
            assert before[key][:,:,2].max()==t[:,:,2].max()
    provisional="VGIN:2321430"
    o,t=blocks[provisional]
    assert o["height_m"]==4 and o["height_src"].startswith("fallback")
    mask=masks[list(blocks).index(provisional)]
    road=sh.union_all(sh.polygons(surfaces(rows)[1][:,:,:2]))
    return dict(checked=len(masks),extended=int((bottom<old).sum()),exposed_before=int((old>z).sum()),
                exposed_before_over_10cm=int((old>z+.1).sum()),max_prior_gap_m=float((old-z).max()),
                worst=list(blocks)[np.argmax(old-z)],exposed_after=0,
                fallback=dict(id=provisional,area_m2=mask.area,estimated_road_edge_distance_m=mask.distance(road),
                              center_xy=list(mask.centroid.coords[0]),height_m=4))


def check(folder,other=None):
    path=folder/"tiles/T_C2.json"
    man=read(folder/"manifest.json")
    assert man["source_sha256"]==REVISION
    assert sha256(path)==man["tiles"][path.name]["sha256"]
    assert sha256(PILOT)==PILOT_SHA==man["pilot_sha256"]
    assert sha256(PUBLISHED)==PUBLISHED_SHA==man["published_pilot_sha256"]
    assert all(sha256(ROOT/name)==h for name,h in man["inputs"].items())
    assert all(sha256(Path(__file__).with_name(name))==h for name,h in man["scripts"].items())
    assert all(tag not in path.read_bytes().lower() for tag in [b"overture",b"odbl",b"openstreetmap"])
    if other:
        assert (other/"manifest.json").read_bytes()==(folder/"manifest.json").read_bytes()
        assert sha256(other/"tiles"/path.name)==sha256(path)
    rows=list(records(path))
    old=list(records(PILOT))
    source=list(source_records())
    obj=roster(rows,old,source)
    g,r,d=surfaces(rows)
    rail=np.vstack([t for m,o,t in rows if m["kind"]=="rail"])
    grade=np.vstack((g,r))
    pp=sh.polygons(grade[:,:,:2])
    area=sh.union_all(pp)
    expected=sh.box(-UPPER,-UPPER,UPPER,UPPER).difference(sh.box(-LOWER,-LOWER,LOWER,LOWER))
    assert expected.equals(area) and abs(sh.area(pp).sum()-expected.area)<1e-6
    paving=sh.polygons(np.vstack([r,d])[:,:,:2])
    assert abs(sh.area(paving).sum()-sh.union_all(paving).area)<1e-6
    ec=edges(grade)
    loose=np.array([k for k,n in ec.items() if n==1])
    assert max(ec.values())==2
    assert sh.covers(expected.boundary,sh.linestrings(loose[:,:,:2])).all()
    outer=rim(rows,UPPER)
    border=[dict(kind=k,origin_id=key,edges=sorted(ee)) for (k,key),ee in sorted(outer.items())]
    write(folder/"outer.json",border)
    join=rim(rows,LOWER)
    raw=seam(join,rim(old,LOWER))
    assert all(v["max_component_m"]==0 for v in raw.values())
    published=seam(join,rim(live(),LOWER))
    bridge=clearance(grade,d)
    train=clearance(grade,rail)
    for gap in [bridge,train]:
        assert gap["negative"]==0 and gap["coplanar_m2"]<1e-6,gap
    bridge["landing_edges"]=len(set(edges(d))&set(ec))
    assert bridge["landing_edges"]==5
    og,orr,_=surfaces(old)
    buildings=floors(rows,np.vstack([grade,og,orr]),source)
    sweeps=read(folder/"sweeps.json")["routes"]
    assert len(sweeps)==19 and all(not (x["building_hits"] or x["missing"]) for x in sweeps.values())
    return dict(tile_sha256=sha256(path),checker_sha256=sha256(Path(__file__)),objects=obj,
                coverage_m2=area.area,unpaired_interior_edges=0,grade_edges=len(set(edges(g))&set(edges(r))),
                raw_C1=raw,published_C1=published,outer_edges=sum(map(len,outer.values())),
                bridge=bridge,rail=train,buildings=buildings,route_samples=sum(x["samples"] for x in sweeps.values()))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name")
    parser.add_argument("--repeat")
    arg=parser.parse_args()
    assert arg.name.isalnum() and (not arg.repeat or arg.repeat.isalnum())
    folder=OUT/arg.name
    result=check(folder,OUT/arg.repeat if arg.repeat else None)
    print(result)
    write(folder/"checks.json",result)
