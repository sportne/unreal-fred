"""Check emitted geometry independently of the partition index."""
from c3_surface import (OUT, REVISION, WHOLE, GROUND, PAVED, STATION, CONNECTOR, Surface, ROOT,
                        np, sh, sha256, earlier, records, read, write, footprint, pivot)
from c2_check import seam
from c2_surface import lowest_grades
from c1_check import edges, surfaces, clearance
from collections import Counter,defaultdict
from pathlib import Path
import argparse


def load(folder):
    manifest=read(folder/"manifest.json")
    assert manifest["source_sha256"]==REVISION
    for name,entry in sorted(manifest["tiles"].items()):
        path=folder/"tiles"/name
        assert sha256(path)==entry["sha256"],name
        assert all(tag not in path.read_bytes().lower() for tag in (b"overture",b"odbl",b"openstreetmap"))
        key=path.stem[2:]
        assert entry["pivot"]==pivot(key)
        for m,o,t in records(path):
            yield key,m,o,t


def ground(rows):
    floors=[]
    locations=[]
    for key,m,o,t in rows:
        if m["kind"] in (*GROUND,*PAVED):
            n=len(t)-o.get("elevated_faces_at_end",0)
            if n:
                floors.append(t[:n])
                locations.append(np.full(n,int(key[2:]),np.int16))
    return np.vstack(floors),np.concatenate(locations)


def fixed_rim(rows):
    table=defaultdict(list)
    for layer,m,o,t in rows:
        k=m["kind"]
        if k in WHOLE or o.get("supplement"):
            continue
        sel=t[(np.abs(t[:,:,:2]).max(2)==500).sum(1)>=2]
        if not len(sel):
            continue
        key=(k,k if k in (*GROUND,"water") else o.get("origin_id",o["id"]))
        for a,b in edges(sel):
            if np.max(abs((np.array(a[:2])+b[:2])/2))==500:
                table[key].append((a,b))
    return table


def matches(rows,old):
    actual=fixed_rim(rows)
    expected=fixed_rim([("C2",*r) for r in old])
    info=seam(actual,expected)
    assert all(v["max_component_m"]==0 for v in info.values())
    return info


def network(t,group,folder):
    # A 2D coordinate has exactly one height, even when repeated in different
    # batches. Check all directed triangle edges, including interior owners.
    pts=t.reshape(-1,3)
    xy,idx,flat=np.unique(np.rint(pts[:,:2]*1e3).astype(np.int64),axis=0,return_index=True,return_inverse=True)
    xyz=pts[idx]
    err=float(abs(xyz[flat]-pts).max())
    assert err==0,err
    j=flat.reshape(-1,3)
    k=np.roll(j,-1,axis=1)
    assert np.all(j!=k)
    lo,hi=np.minimum(j,k),np.maximum(j,k)
    edge=(lo*len(xy)+hi).ravel()
    order=np.argsort(edge)
    sorted_keys=edge[order]
    starts=np.r_[0,np.flatnonzero(np.diff(sorted_keys))+1]
    count=np.diff(np.r_[starts,len(edge)])
    assert count.max()==2
    hits=starts[count==2]
    a,b=order[hits],order[hits+1]
    assert np.all((j.ravel()[a]==k.ravel()[b])&(k.ravel()[a]==j.ravel()[b]))
    shared=defaultdict(list)
    cross=group[a//3]!=group[b//3]
    u,v=a[cross],b[cross]
    for f,h in zip(u,v):
        ids=tuple(sorted((f"C3{group[f//3]:02d}",f"C3{group[h//3]:02d}")))
        shared[ids].append(xyz[[lo.ravel()[f],hi.ravel()[f]]].tolist())
    loose=order[starts[count==1]]
    border=xyz[np.column_stack((lo.ravel()[loose],hi.ravel()[loose]))]
    inner=(abs(border[:,:,:2].mean(1)).max(1)==500)
    for f,e in zip(loose[inner],border[inner]):
        shared[("C2",f"C3{group[f//3]:02d}")].append(e.tolist())
    outer=sh.box(-6500,-4500,4500,6000)
    ring=sh.box(-500,-500,500,500)
    for edge_set,outline in [(border[inner],ring),(border[~inner],outer)]:
        assert sh.union_all(sh.linestrings(edge_set[:,:,:2])).equals(outline.boundary)
    area=float(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])[:,2].sum()/2)
    assert abs(area-(outer.area-ring.area))<1e-5,area
    write(folder/"shared.json",[dict(groups=list(k),edges=sorted(v)) for k,v in sorted(shared.items())])
    return dict(area_m2=area,vertices=len(xyz),paired=len(hits),max_vertex_m=err,
                unpaired_interior=0,inner=int(inner.sum()),outer=int((~inner).sum()),batch_edges=len(u))


def shapes(rows):
    ids=set()
    counts=Counter()
    slopes=[]
    for key,m,o,t in rows:
        assert o["id"] not in ids
        ids.add(o["id"])
        kind=m["kind"]
        counts[kind]+=1
        if kind.startswith("building"):
            assert m["collision"]==(o["zone"]=="play")
        elif kind=="bridge_structure":
            assert m["collision"]==o["id"].startswith("pier:")
        else:
            assert m["collision"]==(kind not in ("trees","backdrop","water"))
        if kind in (*GROUND,*PAVED,"water"):
            local=t-pivot(key)
            for tri in (t,local.astype(np.float32),(100*local).astype(np.float32).astype(float)/100,
                        (100*local.astype(np.float32)).astype(float)/100):
                n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
                assert np.isfinite(n).all() and n[:,2].min()>1.e-7,(key,o["id"],n[:,2].min())
            if kind in PAVED and o.get("zone")=="play":
                g=np.linalg.norm(n[:,:2],axis=1)/n[:,2]
                slopes.append((float(g.max()),o["id"],float(n[g>.6,2].sum()/2)))
        elif kind not in WHOLE:
            n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
            assert np.linalg.norm(n,axis=1).min()>2.e-10,o["id"]
    before={o["id"] for m,o,t in earlier()}
    assert not before&ids
    severe=sum(s[2] for s in slopes)
    # Explicit regression ceilings for this coarse release. Individual
    # engineering slopes are not surveyed or claimed to be navigable.
    assert severe<1.5 and max(slopes)[0]<2.1,(severe,max(slopes))
    return dict(counts=counts,total=len(ids),max_slopes=sorted(slopes,reverse=True)[:10],
                playable_paving_over_60pct_m2=severe)


def floors(rows,grade):
    old=earlier()
    g,r,d=surfaces(old)
    mesh=np.vstack([grade,g,r])
    centers=mesh[:,:,:2].mean(1)
    groups=defaultdict(list)
    for key,m,o,t in rows:
        if m["kind"].startswith("building") and o["id"] not in STATION|{CONNECTOR}:
            groups[key].append((o,t))
    outside=[]
    exposed={}
    changed=0
    for key,items in groups.items():
        masks=np.array([footprint(t) for o,t in items])
        b=sh.total_bounds(masks)
        use=(centers>b[:2]-25).all(1)&(centers<b[2:]+25).all(1)
        tri=mesh[use]
        tree=sh.STRtree(sh.polygons(tri[:,:,:2]))
        valid=np.unique(tree.query(masks,predicate="intersects")[0])
        del tree
        outside.extend(items[i][0]["id"] for i in sorted(set(range(len(items)))-set(valid)))
        if not len(valid):
            continue
        low=lowest_grades(tri,masks[valid])
        for i,z in zip(valid,low):
            o,t=items[i]
            changed+="original_base_m" in o
            bottom=t[:,:,2].min()
            if bottom-z>1.e-5:
                exposed[o["id"]]=float(bottom-z)
    assert not exposed,exposed
    return dict(ordinary=sum(map(len,groups.values())),skirts=changed,unseated=exposed,
                outside=outside,station_exempt=sorted(STATION),elevated_connector=CONNECTOR)


def crossings(rows,t):
    from scipy.spatial import cKDTree
    from c3_surface import layers
    elevated=np.vstack([tri[-o["elevated_faces_at_end"]:] for key,m,o,tri in rows
                        if m["kind"] in PAVED and o.get("elevated_faces_at_end")])
    # Each grade triangle spans at most a 20 m lattice cell.
    near=cKDTree(elevated[:,:,:2].mean(1)).query(t[:,:,:2].mean(1),distance_upper_bound=40)[0]<40
    gaps=clearance(t[near],elevated)
    assert gaps["negative"]==0 and gaps["coplanar_m2"]<1.e-5,gaps
    bridge,=[tri for key,m,o,tri in rows if o["id"]==CONNECTOR]
    underside=float(np.unique(bridge[:,:,2])[1])
    top=footprint(bridge)
    base=bridge[np.min(bridge[:,:,2],axis=1)==bridge[:,:,2].min()]
    towers=sh.union_all(sh.linestrings(base[:,:,:2]))
    road=Surface([(o["id"],tri) for key,m,o,tri in rows if m["kind"]=="road"
                  and o["origin_id"] in ("VGIN_RCL:353218","VGIN_RCL:626130")])
    evidence={}
    for record in layers.roads():
        if record["id"] not in (353218,626130):
            continue
        line=record["geom"].intersection(top)
        q=sh.get_coordinates(sh.line_interpolate_point(line,np.arange(0,line.length,.05)))
        z=road.at(q)[0]
        assert len(q)>70 and np.isfinite(z).all() and underside-z.max()>5 and towers.distance(line)>5
        evidence[record["id"]]=dict(min_overhead_m=float(underside-z.max()),tower_distance_m=towers.distance(line))
    assert len(evidence)==2
    return dict(upper_vs_substrate=gaps,UMW=evidence)


def check(folder):
    manifest=read(folder/"manifest.json")
    assert all(sha256(ROOT/k)==v for k,v in manifest["inputs"].items())
    assert all(sha256(Path(__file__).with_name(k))==v for k,v in manifest["scripts"].items())
    rows=list(load(folder))
    print("read",len(rows),flush=True)
    match=matches(rows,earlier())
    print("matches",match,flush=True)
    t,grp=ground(rows)
    terrain=network(t,grp,folder)
    print("coverage",terrain,flush=True)
    objects=shapes(rows)
    print("shapes",objects,flush=True)
    walls=floors(rows,t)
    print("buildings",walls,flush=True)
    spans=crossings(rows,t)
    print("crossings",spans,flush=True)
    report=dict(manifest_sha256=sha256(folder/"manifest.json"),checker_sha256=sha256(Path(__file__)),
                terrain=terrain,objects=objects,seam=match,buildings=walls,crossings=spans)
    write(folder/"checks.json",report)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("name")
    arg=parser.parse_args()
    assert arg.name.isalnum()
    check(OUT/arg.name)
