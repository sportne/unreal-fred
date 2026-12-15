"""Street-grade diagnostics on the locked C1 core and C2 ring, in metres."""
from c2_surface import OUT, BASE, ROOT, PILOT, read, source_records, np, sh, sha256
from c2_routes import protected, Surface, write
from c1_check import read as records, surfaces
from scipy.spatial import cKDTree
from pathlib import Path
import layers
import dem
import argparse


def measured():
    # EPT cache groups can overlap. Pool class 2 and de-duplicate XYZ.
    ground=[]
    for name,tag in [("d9_0",2),("d0_9",3)]:
        a=np.load(BASE/f"work/ept_{name}_play.npy",mmap_mode="r")
        keep=(a[:,3]==2)&(a[:,4]==tag)&(abs(a[:,0])<251)&(abs(a[:,1])<251)
        ground.append(a[keep,:3])
    a=np.unique(np.vstack(ground),axis=0)
    tree=cKDTree(a[:,:2])

    def point(q,h):
        q=np.asarray(q)
        z=float(dem.best(q[None])[0])
        local=tree.query_ball_point(q,1.5)
        median=float(np.median(a[local,2])) if local else None
        return dict(xy=q.round(4).tolist(),surface_m=round(float(h),4),dem_m=round(z,4),
                    above_dem_m=round(float(h-z),4),unique_class2=len(local),
                    class2_median_m=median,above_class2_m=None if median is None else round(float(h-median),4))
    return point


def core(roads):
    probe=measured()
    _,r,_=surfaces(list(records(PILOT)))
    pavement=Surface([("road",r)])
    fixed=dict(protected())["SM_RoadExtension"]
    ext=sh.union_all(sh.polygons(fixed[:,:,:2]))
    both=Surface([("extension",fixed),("generated",r)])
    tied={}
    ends=read(PILOT.parents[1]/"checks.json")["retained"]["ends"]
    for key,attrs in ends.items():
        oid=int(key.split(":")[1])
        line=roads[oid]
        if oid in {353636,353192,353432,353509}:
            line=sh.reverse(line)
        at=max(line.project(p) for p in sh.get_parts(line.intersection(ext.boundary)))
        stations=[-.05,.05,1.,5.,10.,15.]
        q=sh.get_coordinates(sh.line_interpolate_point(line,at+np.asarray(stations)))
        z,names=both.at(q)
        assert np.isfinite(z).all() and list(names[:2])==["extension","generated"],(key,names)
        tied[key]=dict(**attrs,samples=[dict(offset_m=s,**probe(p,h)) for s,p,h in zip(stations,q,z)])
    assert len(tied)==8
    corners={}
    for c in read(ROOT/"Saved/phase3m4/site/probes.json"):
        if c["kind"]=="center":
            corners[c["tile"]]=probe([c["x_cm"]/100,-c["y_cm"]/100],10+c["new_z_cm"]/100)
    assert len(corners)==4
    will={}
    for key,route in read(BASE/"c1/geo/routes.json").items():
        q=np.asarray(route)
        z=pavement.at(q)[0]
        valid=np.isfinite(z)
        delta=abs(z-dem.best(q))
        i=np.nanargmax(delta)
        gap=sh.distance(sh.points(q),ext)
        remote=valid&(gap>15.)
        will[key]=dict(samples=int(valid.sum()),worst=probe(q[i],z[i]),
                       distance_to_fixed_end_m=float(gap[i]),max_abs_delta_beyond_15m=float(delta[remote].max()),
                       max_east_m=float(delta[valid&(q[:,0]>0)].max()))
        assert valid.sum()==277 and gap[i]<1
    return dict(retained_corners=corners,retained_street_ends=tied,generated_william=will)


def statistics(q,z,ref):
    delta=abs(z-ref)
    s=abs(np.diff(z)) / np.linalg.norm(np.diff(q,axis=0),axis=1)
    idx=np.argmax(s)
    return dict(max_grade_pct=round(float(s[idx])*100,2),at_xy=q[idx].round(3).tolist(),
                max_dem_error_m=round(float(delta.max()),4),error_at_xy=q[delta.argmax()].round(3).tolist())


def ring(rows,roads):
    g,r,_=surfaces(rows)
    cur=Surface([("C2",r)])
    before=Surface([("B4",t) for m,o,t,lo,hi in source_records({"terrain","riverbed"})])
    blocks=sh.STRtree(sh.polygons(np.vstack([t[:,:,:2] for m,o,t in rows if m["kind"].startswith("building")])))
    roads_in=sh.box(-498,-498,498,498).difference(sh.box(-251,-251,251,251))
    reports=[]
    skipped=[]
    for m,o,t in rows:
        if m["kind"]!="road" or o.get("bridge"):
            continue
        key=o["origin_id"]
        line=roads[int(key.split(":")[1])].intersection(roads_in)
        sampled=False
        for path in sh.get_parts(line):
            q=sh.get_coordinates(sh.line_interpolate_point(path,np.arange(0,path.length,.5)))
            if len(q)<2:
                continue
            sampled=True
            ref=dem.best(q)
            z=cur.at(q)[0]
            old=before.at(q)[0]
            assert np.isfinite([ref,z,old]).all(),key
            assert not blocks.query(sh.points(q),predicate="within").size,key
            reports.append(dict(id=key,name=o["name"],zone=o["zone"],samples=len(q),
                                ring=statistics(q,z,ref),b4_ground=statistics(q,old,ref),
                                dem=statistics(q,ref,ref)))
        if not sampled:
            skipped.append(key)
    n=np.cross(r[:,1]-r[:,0],r[:,2]-r[:,0])
    s=np.linalg.norm(n[:,:2],axis=1)/n[:,2]
    play=surfaces([(m,o,t) for m,o,t in rows if o.get("zone")=="play"])[1]
    n=np.cross(play[:,1]-play[:,0],play[:,2]-play[:,0])
    peak=(np.linalg.norm(n[:,:2],axis=1)/n[:,2]).max()
    assert len(reports)==99 and peak<.33
    return dict(segments=reports,no_inset_segment=skipped,samples=sum(p["samples"] for p in reports),
                max_triangle_slope_pct=float(s.max()*100),play_max_triangle_slope_pct=float(peak*100))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name")
    arg=parser.parse_args()
    assert arg.name.isalnum()
    folder=OUT/arg.name
    path=folder/"tiles/T_C2.json"
    roads={r["id"]:r["geom"] for r in layers.roads()}
    c1=core(roads)
    print(c1["generated_william"],c1["retained_corners"])
    c2=ring(list(records(path)),roads)
    print(c2["no_inset_segment"],c2["samples"],c2["max_triangle_slope_pct"])
    for zone in ["play","near"]:
        for source in ["ring","b4_ground","dem"]:
            scope=[p for p in c2["segments"] if p["zone"]==zone]
            print(zone,source,len(scope),max(scope,key=lambda p:p[source]["max_grade_pct"]),
                  max(p[source]["max_dem_error_m"] for p in scope))
    write(folder/"grades.json",dict(tile_sha256=sha256(path),checker_sha256=sha256(Path(__file__)),C1=c1,C2=c2))
