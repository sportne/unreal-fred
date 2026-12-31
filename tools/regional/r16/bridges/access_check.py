"""Check road support, wall continuity and the original 23 Cambridge probes."""
import json
from access import HERE, OPEN, OUT, STOPS, build, p, probes, record
from bridge import np, sh
from bridge_test import hits


def roads(tile):
    pin = ("c70fcd38c7ae077475aaeb5a07ff73a9e9fe0d88314a04e34865caf9afa7212d"
           if tile == "C315" else p.PINS["C320"]["source"])
    data = p.read(p.C3/f"geo/final/tiles/T_{tile}.json",pin)
    m, = [m for m in data["meshes"] if m["kind"]=="road" and m["collision"]]
    xyz = np.asarray(m["vertices"])[m["faces"]]
    return {o["id"]: xyz[o["face_start"]:o["face_start"]+o["face_count"]]
            for o in m["objects"] if o.get("bridge")}


def check_span(lanes, road, links, sides, walls, tops, joins):
    a,b,z = OPEN[lanes[0]]
    d = np.subtract(b,a)
    d /= np.linalg.norm(d)
    frame = np.array([d,d[::-1]*[-1,1]]).T
    origin = np.mean([joins[k] for k in sides],axis=(0,1))[:2]
    def local(x):
        return (np.asarray(x)[...,:2]-origin) @ frame
    area = sh.box(-7,-10,7,10)
    valid = (walls[:,:,2].min(1)<z+.7) & (walls[:,:,2].max(1)>z+.7)
    lines = sh.linestrings(local(walls[valid]))
    guard = sh.union_all(lines[sh.intersects(area,lines)])
    # The last twelve wall faces are the six new joins. They can meet
    # existing perimeter walls at a point, but must never duplicate them.
    prior = sh.union_all(sh.linestrings(local(walls[:-12][valid[:-12]])))
    for i in sides:
        line = sh.LineString(local(joins[i]))
        assert guard.buffer(.0001).covers(line)
        assert prior.intersection(line).length == 0
        assert prior.covers(line.boundary)
    tri = np.concatenate([road[f"VGIN_RCL:{i}"] for i in links]+[tops])
    # The source's mm precision and float32 conversion of unlike pivots can
    # leave sub-mm seams. Close only those for this footprint calculation.
    deck = sh.union_all(sh.polygons(local(tri))).buffer(.001).buffer(-.001)
    reach = area.difference(guard.buffer(.32))
    region, = [r for r in sh.get_parts(reach) if r.covers(sh.Point(0,0))]
    assert deck.contains(region), (lanes,region.difference(deck).area)
    for name in lanes:
        a,b,_ = OPEN[name]
        ray = sh.LineString(local([a,b]))
        assert region.covers(ray) and deck.covers(ray.buffer(.34))
        assert ray.distance(guard) > 1
        print(name,"nearest guard m",round(ray.distance(guard),3))
    for side in sides:
        name = side.replace("Falmouth","Guard")
        a,b,_ = STOPS[name]
        ray = sh.LineString(local([a,b]))
        assert region.covers(sh.Point(local(a)))
        contact = ray.intersection(guard.buffer(.34,quad_segs=64)).distance(sh.Point(local(a)))
        assert 1.65 < contact < 2.2
        print(name,"first contact m",round(contact,3))


def main():
    old,new,joins = build()
    r = record(new)
    print(r["mesh"],r["triangles"])
    if (HERE/"access.json").exists():
        installed = json.loads((HERE/"access.json").read_bytes())["actors"]["C399"]
        assert all(installed[k]==v for k,v in r.items())
        assert p.check_package(p.file(r["actor"])) == p.installed("C399")["actor_sha"]
    for q in p.probes():
        assert hits(new,q) == (q["expect"]=="hit"), q
    for q in probes():
        assert hits(new,q) == q["hit"], q
        if q["id"] in OPEN or q["id"].startswith(("Floor","Along")):
            assert hits(old,q) != q["hit"], q
        if q["id"].startswith("PlatformGuard"):
            assert hits(old,q), q
    rows = np.array(new)/[100,-100,100]
    walls,tops = rows[:-10],rows[-10:]
    n = np.cross(tops[:,1]-tops[:,0],tops[:,2]-tops[:,0])
    assert (n[:,2]/np.linalg.norm(n,axis=1) > .98).all()
    road = roads("C315")
    for k, links in (("South",(354530,354691)), ("North",(354531,354605))):
        check_span(("BlueGrey"+k,),road,links,(k+"Inner",k+"Outer"),walls,tops,joins)
    falmouth = ("FalmouthE","FalmouthW")
    check_span(falmouth,roads("C320"),(353840,823755),falmouth,walls,tops,joins)
    OUT.mkdir(exist_ok=True,parents=True)
    for name,data in (("open",OPEN),("stops",STOPS)):
        (OUT/(name+".json")).write_text(json.dumps(data,indent=2)+"\n")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Assertions required")
    main()
