"""Run after generate.py. Inspect emitted float32 geometry and fitted strips."""
from hashlib import sha256
import json
from profiles import OUT, SCALE, PIVOT, np
from shape import STOCK, MATERIALS
from alignment import extract
import sys
from profiles import ROOT
sys.path.insert(0, str(ROOT / "tools/regional/r17"))
import station


def check_pack(plan,meshes):
    new=[]
    for tile,row in plan["meshes"].items():
        raw=(OUT/("Bridge_"+tile+".bin")).read_bytes()
        assert sha256(raw).hexdigest()==row["sha"]
        data=np.frombuffer(raw,dtype="<f4").reshape(-1,3,8)
        assert len(data)==row["triangles"] and np.isfinite(data).all()
        start=0
        for path,count in row["slots"]:
            part=data[start:start+count]
            start+=count
            xyz=part[:,:,:3]
            if path==STOCK["greybox"]:
                assert count==plan["sources"][tile]["retained"]>0
                assert np.array_equal(xyz,meshes[tile].kept)
                assert (part[:,:,3:5]==[[0,0],[1,0],[0,1]]).all()
                continue
            assert path in MATERIALS.values()
            uv=part[:,:,3:5]
            delta=uv[:,1:]-uv[:,:1]
            assert abs(np.linalg.det(delta)).min()>1e-10
            local=xyz/SCALE+PIVOT[tile]
            normals=np.cross(local[:,1]-local[:,0],local[:,2]-local[:,0])
            assert np.linalg.norm(normals,axis=1).min()>1e-6
            if path==STOCK["deck"]:
                assert tile=="C315" and count==8 and (normals[:,2]>0).all()
            new.append(local)
        assert start==len(data)
    tri=np.concatenate(new)
    assert len(tri)<155_000  # R16 spans plus the station
    # Old reverse faces are deliberate. No two new faces can occupy the
    # same corners, regardless of orientation, material or original actor.
    quant=np.rint(tri*10_000).astype("<i4")
    rows=np.sort(quant.view("V12").reshape(-1,3),axis=1)
    assert len(np.unique(rows.view("V36")))==len(tri)
    return tri


def check_profiles(decks):
    for key,d in decks.items():
        s=np.r_[d.data[1][0],d.data[-1][0]]
        width=d.y(s,1)-d.y(s,-1)
        low,high={"chatham":(16.6,17),"viaduct":(12.9,13.1),"falmouth":(16,16.2),
                  "cambridge":(13,19.2),"median":(0,.6),"north":(9.9,11.2),
                  "south":(10.1,12.2),"overN":(7.3,7.4),"overS":(7.3,7.4)}[key]
        assert low<width.min()<=width.max()<high,(key,width.min(),width.max())
        assert abs(d.z(s,1)-d.z(s,-1)).max()<.3
    paint=OUT.parent/"roads/surfaces.npz"
    if not paint.exists():
        print("Optional lane check skipped; R16 paint not present")
        return
    points=np.load(paint)["white"][:,:,:3].reshape(-1,3)/SCALE+[0,0,10]
    for k in ("chatham","falmouth"):
        d=decks[k]
        ss,t,z=d.f.local(points).T
        for side in (-1,1):
            valid=(ss>d.a)&(ss<d.b)&(t*side>1.8)&(t*side<5)&(abs(d.z(ss,side)-z)<.1)
            s=ss[valid]
            assert len(s)>300
            limit=1.28 if k=="falmouth" else 2.442+.42*np.clip((7-abs(s))/3,0,1) if side<0 else .24
            gap=(d.y(s,side)-t[valid])*side-limit
            print(k,side,"dash vertices",len(s),"min/median clearance m",gap.min(),np.median(gap))
            assert gap.min()>(3 if k=="chatham" else 2.8)


def check_supports(tri,decks):
    # Count disjoint pier footprints intersecting a horizontal section of
    # the open span. The test runs on final emitted triangles in all actors.
    for key,n in (("chatham",9),("falmouth",13)):
        d=decks[key]
        t=tri[(tri[:,:,2].min(1)<6)&(tri[:,:,2].max(1)>6)]
        q=d.f.local(t.reshape(-1,3)).reshape(-1,3,3)
        s=q[:,:,0].mean(1)
        keep=(s>d.a+5)&(s<(50 if key=="falmouth" else d.b-5))&(abs(q[:,:,1].mean(1))<8)
        stations=np.sort(s[keep])
        assert (np.diff(stations)>8).sum()+1==n,(key,stations)
    # At the arch centers a 10 m water crossing should remain wholly open.
    d=decks["viaduct"]
    local=d.f.local(tri.reshape(-1,3)).reshape(-1,3,3)
    for s in (-72,-36,0,36,72):
        nearby=(local[:,:,0].min(1)<=s)&(local[:,:,0].max(1)>=s)&(abs(local[:,:,1].mean(1))<8)
        assert local[nearby,:,2].min()>12


def check_walks(plan,decks):
    """Vertical hits against actual published road triangles, not the deck fit."""
    import shapely as sh
    from profiles import GEO
    from access import fills

    def query(points,tri):
        tree=sh.STRtree(sh.polygons(tri[:,:,:2]))
        i,j=tree.query(sh.points(points),predicate="intersects")
        t=tri[j]
        n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
        h=t[:,0,2]-((points[i]-t[:,0,:2])*n[:,:2]).sum(1)/n[:,2]
        z=np.full(len(points),-np.inf)
        np.maximum.at(z,i,h)
        assert np.isfinite(z).all(),points[~np.isfinite(z)][:3]
        return z

    def road(tile):
        path=GEO/tile[:2].lower()/"blender/publish"/(tile if len(tile)>2 else "")/"current.json"
        for m in json.loads(path.read_bytes())["meshes"]:
            if m["kind"]!="road":
                continue
            for o in m["objects"]:
                if o["id"].split(":")[1] not in ("353492","353664","823755","353840"):
                    continue
                i=o["start"]
                yield np.asarray(m["vertices"])[m["faces"][i:i+o["count"]]]+PIVOT[tile]

    for key,tile,roads in (("chatham","C2",("C1","C2")),("falmouth","C320",("C320",))):
        d=decks[key]
        raw=np.fromfile(OUT/("Bridge_"+tile+".bin"),dtype="<f4").reshape(-1,3,8)
        i=0
        for mat,n in plan["meshes"][tile]["slots"]:
            if mat==STOCK["slab"]:
                slab=raw[i:i+n,:,:3]/SCALE+PIVOT[tile]
                break
            i+=n
        normal=np.cross(slab[:,1]-slab[:,0],slab[:,2]-slab[:,0])
        top=slab[normal[:,2]>.01]
        paved=[t for k in roads for t in road(k)]
        if key=="falmouth":
            paved.append(np.array(fills()["C320"]))
        for side in ((-1,1) if key=="falmouth" else (-1,)):
            xyz=top.reshape(-1,3)
            xy=d.f.local(xyz)
            ax=xy[xy[:,1]*side>0,0]
            s=np.arange(ax.min()+.03,ax.max()-.03,.16)
            offsets=(.36,.62,1.05) if key=="falmouth" else (.36,1.18,2.25)
            points=np.concatenate([d.f.xy+s[:,None]*d.f.t+(d.y(s,side)-side*u)[:,None]*d.f.n
                                   for u in offsets])
            delta=query(points,top)-query(points,np.concatenate(paved))
            print(key,side,len(delta),"grade samples, walk lift m",delta.min(),delta.max())
            assert delta.min()>.004 and delta.max()<.075


if __name__=="__main__":
    plan=json.loads((OUT/"inputs.json").read_bytes())
    meshes,sources,decks=extract()
    station.station_edges(meshes["C315"])
    sources["C315"]["retained"]=len(meshes["C315"].kept)
    assert sources==plan["sources"]
    tri=check_pack(plan,meshes)
    check_profiles(decks)
    check_walks(plan,decks)
    check_supports(tri,decks)
    print(len(tri),"new triangles checked")
