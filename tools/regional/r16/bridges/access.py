"""Close the deck slivers and reconnect guards at two C3 road-record seams.

Coordinates are east/north/NAVD88 metres. The hidden mesh starts from the
installed Cambridge repair, never from the untrimmed C3 perimeter.
"""
from pathlib import Path
from collections import Counter
import math
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import bridge_plan as p

OUT = p.ROOT / "Saved/R16/Bridges/Access"
BASE = p.PINS["C399"]
ROAD_SHAPE = "ad862e28012d1b94b56babd8411f91ffdf22e3bb297ef2b297db6316e8ca2415"
LANDING_SHAPE = "d6965f99390b14b652d61590634bfea8663a95418b1654e67bc5b4a90d9443cf"
# Two opposing end panels on each platform at the NARN record join.
STATION_CAPS = {8358: "NTAD_NARN:392021", 8360: "NTAD_NARN:392021",
                8496: "NTAD_NARN:392097", 8498: "NTAD_NARN:392097"}
# Original C399 zero-based face starts. Each panel is two triangles.
CAPS = (5238, 5240, 7710, 7712, 5308, 5554, 5368, 5434)
# Each end connects to the start of the next longitudinal panel.
JOINS = {"FalmouthE": (7708,5200), "FalmouthW": (5236,7714),
         "SouthOuter": (5552,5248), "SouthInner": (5306,5556),
         "NorthInner": (5432,5310), "NorthOuter": (5366,5436)}
OPEN = {
    "FalmouthW": ((-1038.3857,1740.0222), (-1032.8883,1750.6888), 15.878),
    "FalmouthE": ((-1027.6152,1734.4812), (-1022.1178,1745.1478), 15.878),
    "BlueGreySouth": ((803.9151,-1556.3324), (815.7969,-1558.0126), 15.180),
    "BlueGreyNorth": ((802.2561,-1536.6994), (814.1379,-1538.3796), 14.650),
}
# Outwards through the middle of each join. Use first contact in walk logs.
STOPS = {
    "GuardE": ((-1025.1937,1739.9813), (-1022.0826,1738.3779), 15.881),
    "GuardW": ((-1035.0633,1745.0612), (-1038.1744,1746.6646), 15.881),
    "SouthOuter": ((810.1015,-1556.7161), (809.6115,-1560.1816), 15.1925),
    "SouthInner": ((811.0225,-1551.2058), (811.5125,-1547.7403), 15.1925),
    "NorthInner": ((806.9800,-1543.7676), (806.4900,-1547.2331), 14.647),
    "NorthOuter": ((807.9010,-1538.5889), (808.3910,-1535.1234), 14.647),
}


def probes():
    for group, hit in ((OPEN,False), (STOPS,True)):
        for name,(a,b,z) in group.items():
            yield dict(id=name, start=(*a,z+.7), end=(*b,z+.7), hit=hit)
    for name,x,y,z in (("South",809.99,-1557.17,15.19), ("North",806.804,-1545.24,14.65),
                       ("West",-1035.627,1745.352,15.878)):
        yield dict(id="Floor"+name, start=(x,y,z+.2), end=(x,y,z-.2), hit=True)
    # Span four metres of each platform walk across s=-276.623, then
    # check the outside guard stays solid on both sides of the join.
    def point(s, offset):
        length = math.hypot(1,.4901)
        return (491.85+(s-.4901*offset)/length,
                -480.55+(.4901*s+offset)/length, 17.365)
    for name, y, edge in (("North",5.12,7.5), ("South",-5.36,-7.5)):
        a,b = -278.623,-274.623
        yield dict(id="Along"+name, start=point(a,y), end=point(b,y), hit=False)
        for label,s in (("West",a),("East",b)):
            yield dict(id="PlatformGuard"+name+label, start=point(s,y), end=point(s,edge), hit=True)


def fills():
    # Blue and Gray. Match every vertex along both original road boundaries
    # up to the first shared vertex. Wind the new tops like the road faces.
    a = (809.571, -1558.597, 15.180)
    b = (810.000, -1556.453, 15.180)
    c = (810.141, -1555.748, 15.180)
    d = (809.932, -1559.786, 15.205)
    e = (810.000, -1559.186, 15.205)
    f = (810.322, -1556.343, 15.205)
    south = [(a,d,e), (a,e,b), (b,e,f), (b,f,c), (c,f,(810.712,-1552.900,15.205))]
    a = (806.520, -1546.013, 14.650)
    b = (807.145, -1542.855, 14.650)
    d = (806.740, -1546.473, 14.644)
    e = (807.189, -1542.811, 14.644)
    north = [(a,d,e), (a,e,b), (b,e,(807.246,-1542.344,14.650))]
    # Falmouth. A 6 mm lip over a narrower crack would be a steep face.
    # Use a 2 cm strip at the lower rim, just under the existing road.
    a = (-1030.462, 1742.693, 15.878)
    b = (-1037.209, 1746.170, 15.878)
    l, r = [tuple((x+s*.00458, y+s*.00889, z) for x,y,z in (a,b)) for s in (-1,1)]
    return {"C315": south + north, "C320": [(l[0],r[0],r[1]), (l[0],r[1],l[1])]}


def metres(v):
    return (v[0]/100, -v[1]/100, v[2]/100)


def open_station_landings(rows):
    """Shorten only the four C399 guard panels that cross the two R17 landings."""
    assert p.stamp(rows) == ROAD_SHAPE
    def chainage(v):
        x,y,_ = metres(v)
        return (x-491.85 + .4901*(y+480.55))/math.hypot(1,.4901)
    for j, station, cut_first in ((5036,-306.8,False), (5038,-304.6,True),
                                  (5254,-235.3,False), (5258,-238.8,True)):
        a,b,c = rows[j]
        aa,cc,d = rows[j+1]
        assert (a,c)==(aa,cc) and a[:2]==d[:2] and b[:2]==c[:2]
        t = (station-chainage(a))/(chainage(b)-chainage(a))
        assert 0<t<1
        def at(u,v):
            return p.cm(x+t*(y-x) for x,y in zip(metres(u), metres(v)))
        low,high = at(a,b),at(d,c)
        if cut_first:
            a,d = low,high
        else:
            b,c = low,high
        rows[j:j+2] = [(a,b,c),(a,c,d)]


def build():
    origin, _, old = p.plan("C399")
    assert origin == (0,0,-1000) and p.stamp(old) == BASE["target_shape"]
    data = p.read(p.C3/"geo/final/tiles/T_C399.json", BASE["source"])
    mesh, = [m for m in data["meshes"] if m["kind"] == "barrier"]
    panels = {o["face_start"] for o in mesh["objects"]
              if o["kind"] == "deck_parapet" and o["face_count"] == 2}
    targets = set(CAPS) | {i for pair in JOINS.values() for i in pair}
    assert targets <= panels and len(targets) == 20
    source = {i: [mesh["vertices"][k] for k in mesh["faces"][i]]
              for j in targets for i in (j,j+1)}
    # Match the C3 face to the actual published float positions, including
    # cyclic corner permutations. Retain every longitudinal vertex verbatim.
    edits = {p.key(t):i for i,t in source.items()}
    kept, found = [], {}
    for t in old:
        i = edits.get(p.key(map(metres,t)))
        if i is not None:
            assert i not in found
            found[i] = t
            if i-i%2 in CAPS:
                continue
        kept.append(t)
    assert found.keys() == source.keys()

    def end(i, at_end):
        xy = source[i][int(at_end)][:2]
        points = {v for t in (found[i],found[i+1]) for v in t
                  if math.dist(metres(v)[:2],xy) < .0005}
        lo, hi = sorted(points, key=lambda v:v[2])
        assert lo[:2] == hi[:2] and abs(hi[2]-lo[2]-110) < .001
        return lo, hi

    joins = {}
    for name,(i,j) in JOINS.items():
        a,top_a = end(i,True)
        b,top_b = end(j,False)
        assert 6 < math.dist(a[:2],b[:2]) < 125
        joins[name] = (metres(a),metres(b))
        kept.extend([(a,b,top_b), (a,top_b,top_a)])
    kept.extend(tuple(map(p.cm,t)) for tris in fills().values() for t in tris)
    assert Counter(old)-Counter(kept) == Counter(found[i+d] for i in CAPS for d in (0,1))
    assert len(kept) == 8536 and sum((Counter(kept)-Counter(old)).values()) == 22
    open_station_landings(kept)
    assert p.stamp(kept) == LANDING_SHAPE
    # Match by original corners and winding. Consecutive published faces
    # include an unrelated viaduct guard between the two eastern panels.
    assert STATION_CAPS.keys() <= panels
    assert {o["face_start"]:o["deck"] for o in mesh["objects"]
            if o["face_start"] in STATION_CAPS} == STATION_CAPS
    caps = {p.key(mesh["vertices"][k] for k in mesh["faces"][j])
            for i in STATION_CAPS for j in (i,i+1)}
    keys = [p.key(map(metres,t)) for t in kept]
    assert Counter(key for key in keys if key in caps) == Counter(caps)
    kept = [t for t,key in zip(kept,keys) if key not in caps]
    assert len(caps) == 8 and len(kept) == 8528
    return old, kept, joins


def record(rows):
    shape = p.stamp(rows)
    return dict(original=BASE["derived"], original_sha=BASE["installed"]["mesh_sha"],
                actor=BASE["actor"], before_sha=BASE["installed"]["actor_sha"],
                mesh="/Game/World/Regional/Bridges/SM_R16_Access_C399_"+shape[:12],
                target_shape=shape, triangles=len(rows))
