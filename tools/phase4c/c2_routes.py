"""Measure C1 grades and C2 routes against the original fixed streets and 3DEP."""
from c2_surface import (ROOT,OUT,BASE,LOWER,PILOT,BRIDGE,read,np,sh,Counter)
from c1_check import read as records
import layers
import dem
import json
import argparse

WILLIAM=[353512,353277,353374,353171,353127,353133,353506,353509,353492,353664]
BOX=sh.box(-250,-250,250,250)


def write(path,body):
    text=(json.dumps(body,indent=1)+"\n").encode()
    if path.exists():
        if path.read_bytes()!=text:
            raise FileExistsError(path)
    else:
        path.write_bytes(text)


def directions(xy):
    unit=np.gradient(xy,axis=0)
    unit/=np.linalg.norm(unit,axis=1)[:,None]
    return unit[:,[1,0]]*[1,-1]


def sweeps(new,old):
    roads={r["id"]:r["geom"] for r in layers.roads()}
    line=sh.line_merge(sh.MultiLineString([roads[i] for i in WILLIAM]))
    if line.coords[0][0]>0:
        line=sh.reverse(line)
    blocker,=[t for m,o,t in new if o["id"]=="X-RIVE-VGIN-353664"]
    wall=sh.union_all(sh.linestrings(blocker[:,:,:2]))
    stop=line.intersection(wall)
    assert stop.geom_type=="Point"
    distance=line.project(stop)
    start=line.project(sh.Point(-470,-234))
    q=sh.get_coordinates(sh.line_interpolate_point(line,np.arange(start,distance-7.5,.5)))
    unit=directions(q)
    routes={"east":q+1.2*unit,"west":(q-1.2*unit)[::-1]}
    shared={o["origin_id"] for m,o,t in new if m["kind"]=="road"}
    for m,o,t in old:
        if m["kind"]!="road" or o["id"] not in shared:
            continue
        oid=int(o["id"].split(":")[1])
        route=roads[oid]
        at=route.intersection(BOX.boundary)
        assert at.geom_type=="Point",oid
        s=route.project(at)
        steps=np.arange(max(0,s-15),min(route.length,s+15)+.0001,.5)
        routes["seam_"+str(oid)]=sh.get_coordinates(sh.line_interpolate_point(route,steps))
    assert len(routes)==19
    return {k:v.round(4).tolist() for k,v in routes.items()},np.array(stop.coords)[0].tolist()


def protected():
    site=read(ROOT/"Saved/phase3m4/site/site.json")
    pos={i["mesh"]:i["position"] for i in site["instances"]}
    for m in site["meshes"]:
        xyz=np.array(m["vertices"])+pos[m["name"]]
        yield m["name"],xyz[np.array(m["faces"])]
    ext=next(m for m in read(ROOT/"Art/MarketSquare-2B.json")["meshes"] if m["name"]=="SM_RoadExtension")
    yield ext["name"],np.array(ext["vertices"])[np.array(ext["faces"])]


class Surface:
    """Top projection in world metres. Keep all lower hits for diagnostics."""
    def __init__(self,items):
        faces=[]
        names=[]
        for key,t in items:
            faces.extend(t)
            names.extend([key]*len(t))
        self.t=np.asarray(faces)
        self.names=np.asarray(names)
        self.tree=sh.STRtree(sh.polygons(self.t[:,:,:2]))

    def at(self,q):
        i,j=self.tree.query(sh.points(q),predicate="intersects")
        t=self.t[j]
        n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
        ok=abs(n[:,2])>1e-10
        i,j,t,n=i[ok],j[ok],t[ok],n[ok]
        z=t[:,0,2]-((q[i]-t[:,0,:2])*n[:,:2]).sum(1)/n[:,2]
        height=np.full(len(q),-np.inf)
        np.maximum.at(height,i,z)
        label=np.full(len(q),"none",dtype=object)
        best=height[i]==z
        label[i[best]]=self.names[j[best]]
        height[label=="none"]=np.nan
        return height,label


def sweep_checks(routes,roots):
    all_faces=list(protected())
    all_faces.extend((m["kind"],t) for m,o,t in roots if m["kind"] in ("road","terrain","riverbed","rail"))
    height=Surface(all_faces)
    buildings=sh.STRtree(sh.polygons(np.vstack([t[:,:,:2] for m,o,t in roots if m["kind"].startswith("building")
                                               and m["collision"]])))
    result={}
    for name,points in routes.items():
        q=np.asarray(points)
        h,key=height.at(q)
        slope=np.diff(h)/np.linalg.norm(np.diff(q,axis=0),axis=1)
        conflicts=np.unique(buildings.query(sh.points(q),predicate="within")[0])
        result[name]=dict(samples=len(q), surfaces=dict(Counter(key)),
                          missing=int(np.isnan(h).sum()),building_hits=len(conflicts),
                          max_slope_pct=round(float(100*np.nanmax(abs(slope))),2),
                          steepest_xy=q[np.nanargmax(abs(slope))].tolist())
    return result


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("name")
    args=ap.parse_args()
    if not args.name.isalnum():
        raise SystemExit("Specify a staged build")
    old=list(records(PILOT))
    new=list(records(OUT/args.name/"tiles/T_C2.json"))
    routes,stop=sweeps(new,old)
    write(OUT/"routes.json",routes)
    print("stop",stop)
    checks=sweep_checks(routes,old+new)
    for k,r in checks.items():
        print(k,r)
    write(OUT/args.name/"sweeps.json",dict(abutment=stop,routes=checks))
