"""Fixed downtown continuation and interchange checks in east/north metres."""
from c3_surface import OUT, INNER, np, sh, read, write, earlier, layers, Surface, GROUND
from c3_check import load
import argparse


def checkpoints(folder):
    rows=earlier()+[(m,o,t) for _,m,o,t in load(folder)
                   if m["kind"] in ("barrier","road","rail","riverbed","terrain","bridge_structure")]
    lines={r["id"]:r["geom"] for r in layers.roads()}
    paths={}
    def segment(name,line,start,end,delta=.5):
        steps=np.arange(max(0.,start),min(line.length,end)+1e-6,delta)
        q=sh.get_coordinates(sh.line_interpolate_point(line,steps))
        assert len(q)>1,name
        paths[name]=q.round(4).tolist()
    cuts={o["origin_id"] for m,o,t in rows if m["kind"]=="road" and o["id"].endswith(":C3")}
    for key in sorted(cuts):
        rid=int(key.split(":")[1])
        line=lines[rid]
        for i,pt in enumerate(sh.get_parts(line.intersection(INNER.boundary))):
            s=line.project(pt)
            segment(f"seam_{rid}_{i}",line,s-12,s+12)
    for k in (650643,650644,737165,353409,353562):
        segment(f"through_{k}",lines[k],0,lines[k].length)
    for k in (650646,650648):
        line=lines[k]
        if line.coords[0][1]<line.coords[-1][1]:
            line=sh.reverse(line)
        stop=line.project(sh.Point(-2147.4,-982))
        segment(f"US1_{k}",line,0,stop-7)
    all_stops=[]
    for m,o,t in rows:
        if m["kind"]!="barrier" or o["kind"] not in ("exit_blocker","rail_bridge_blocker","under_deck_wall"):
            continue
        i=np.argmax(np.linalg.norm(t[:,1,:2]-t[:,0,:2],axis=1))
        a,b=t[i,:2,:2]
        xy=(a+b)/2
        direction=(b-a)[[1,0]]*[-1,1]
        direction/=np.linalg.norm(direction)
        z=float((t[:,:,2].max()+t[:,:,2].min())/2)
        all_stops.append(dict(id=o["id"],kind=o["kind"],point=[*xy,z],normal=direction.tolist()))
    controls=[dict(id=o["id"],at=t[:,:,:2].mean((0,1)).tolist(),head_m=float(t[:,:,2].max()))
              for m,o,t in rows if o["id"].startswith("pier:VGIN_RCL:353664:")]
    site=Surface([(m["kind"],t) for m,o,t in rows if m["kind"] in ("road","rail","terrain","riverbed")])
    report={}
    for k,q in paths.items():
        z,kinds=site.at(np.array(q))
        assert np.isfinite(z).all(),k
        assert abs(np.diff(z)).max()<=.15,(k,float(abs(np.diff(z)).max()))
        report[k]=dict(samples=len(q),peak_step_m=float(abs(np.diff(z)).max()),materials=sorted(set(kinds)))
    write(folder/"routes.json",paths)
    write(folder/"guards.json",all_stops)
    write(folder/"route_report.json",dict(paths=report,chatham=controls))
    print("paths",len(paths),"stops",len(all_stops),"samples",sum(map(len,paths.values())))
    print("largest half-metre step",max(v["peak_step_m"] for v in report.values()))

    # The independent all-angle scan exposes crossings whose B4 list has
    # no group. Assign stable references to the actual guard geometry.
    exits=folder.parents[1]/"exits"/folder.name
    if (exits/"probes.json").is_file():
        probes=read(exits/"probes.json")["crossings"]
        walls=[(o["id"],sh.union_all(sh.linestrings(t[:,:,:2])))
               for m,o,t in rows if o.get("kind")=="edge_wall"]
        aliases={}
        for i,obs in enumerate(probes):
            if obs["group"]:
                continue
            role="RAMP" if obs["mtfcc"]=="S1630" else "ROAD"
            key=f"X-{role}-VGIN-{obs['id']}"
            barrier=min(walls,key=lambda e:e[1].distance(sh.Point(obs["xy"])))
            assert barrier[1].distance(sh.Point(obs["xy"]))<.001
            assert key not in aliases
            aliases[key]=dict(source=f"VGIN_RCL:{obs['id']}",xy=obs["xy"],edge=barrier[0],
                              dedicated_gate=key if obs["id"]==353678 else None,
                              ue_probe=f"crossing/{obs['id']}/{i}")
        assert len(aliases)==8
        write(folder/"supplementary_exits.json",aliases)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("name")
    arg=parser.parse_args()
    assert arg.name.isalnum()
    checkpoints(OUT/arg.name)
