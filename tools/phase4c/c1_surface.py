"""C1 William Street trial. Read the frozen B4 export, never a Blender scene."""
import argparse
import json
import os
from pathlib import Path
from collections import Counter, defaultdict

os.environ["PHASE4C_OUT"] = str(Path(__file__).resolve().parents[2] / "Saved/phase4c/c1/geo")
from common import BASE, OUT, sha256, np
import shapely as sh

SOURCE = BASE / "builds/geo_b4/greybox"
BOUNDS = (-250, -250, 250, 250)
KEYS = ["-01_-01", "-01_+00", "+00_-01", "+00_+00", "barriers"]
REVISION = "18a74781b4f0940f5e4e84a9dc66612c83537195e9f77f5beb6aed665ac53386"


def clipped(t):
    # Clip against vertical planes in 3D to retain both windings of the bridge edges.
    for i, a, s in [(0,-250,1), (1,-250,1), (0,250,-1), (1,250,-1)]:
        out = []
        for p, q in zip(t, t[1:] + t[:1]):
            if (p[i]-a)*s >= 0:
                out.append(p)
            if (p[i]-a)*(q[i]-a) < 0:
                out.append(p + (q-p)*((a-p[i])/(q[i]-p[i])))
        t = out
    if len(t)>3:
        # Both sides of a clipped fascia quad must use the same diagonal.
        k = min(range(len(t)),key=lambda j:tuple(np.round(t[j],6)))
        t = t[k:]+t[:k]
    for i in range(1, len(t)-1):
        yield [t[0], t[i], t[i+1]]


def subset(t, whole):
    if not t.size:
        return []
    xy = t[:,:,:2]
    lo, hi = xy.min(axis=1), xy.max(axis=1)
    if whole:
        c = (lo.min(0) + hi.max(0))/2
        return t.tolist() if np.all((c >= -250) & (c < 250)) else []
    inside = (lo >= -250).all(1) & (hi <= 250).all(1)
    edge = (lo < 250).all(1) & (hi > -250).all(1) & ~inside
    return t[inside].tolist() + [tri for f in t[edge] for tri in clipped(list(f))]


def records():
    lock = SOURCE / "manifest.json"
    assert sha256(lock) == REVISION
    tiles = json.loads(lock.read_bytes())["tiles"]
    for k in KEYS:
        p = SOURCE / "tiles" / f"T_{k}.json"
        assert sha256(p) == tiles[p.name]["sha256"]
        for m in json.loads(p.read_bytes())["meshes"]:
            vv = np.asarray(m.pop("vertices"))
            ff = np.asarray(m.pop("faces"))
            for o in m.pop("objects"):
                if m["kind"] == "barrier" and o["kind"] != "deck_parapet":
                    continue
                start = o["face_start"]
                faces = subset(vv[ff[start:start+o["face_count"]]], m["kind"].startswith("building") or m["kind"] == "trees")
                if not len(faces):
                    continue
                assert "overture" not in json.dumps(o).lower() and "odbl" not in json.dumps(o).lower(), o["id"]
                yield m, dict(o, source_tile=k, source_mesh=m["name"], source_face_start=start,
                              source_face_count=o["face_count"]), np.asarray(faces)


RAMP, BRIDGE = "VGIN_RCL:353492", "VGIN_RCL:353664"
CAP_IDS = {f"parapet:{oid}:{edge}" for oid, edges in [(RAMP, [26, 29]), (BRIDGE, [70, 73])] for edge in edges}


def deck_sections(data):
    # Frozen B4 William ramp has 11 cross sections plus its extended end caps.
    # The first retained cross section sits just east of the Sophia intersection.
    a = np.unique(data[RAMP].reshape(-1, 3), axis=0)
    b = np.unique(data[BRIDGE].reshape(-1, 3), axis=0)
    start, joint = a[2, :2], np.array([136.702, 66.371])
    axis = (joint-start)/np.linalg.norm(joint-start)
    normal = np.array([-axis[1], axis[0]])
    station = (a[:, :2]-start)@axis
    rows = []
    for i in range(12):
        v = a[np.abs(station-i*4.829) < .01]
        assert len(v) == (5 if i in (0, 11) else 2)
        rows.append(v[np.argsort(v[:, :2]@normal)])
    end = b[np.abs((b[:, :2]-joint)@axis) < .1]
    assert len(end) == 5
    end = end[np.argsort(end[:, :2]@normal)]
    moves = {tuple(old[:2]): new-old for old, new in zip(rows[-1], end)}
    rows[-1] = end
    return rows, moves


def assign_ground(rows, sections):
    """Node all grade-level outlines together, then cut the original terrain facets once."""
    sources = [(o["id"], t) for m,o,t in rows if m["kind"] in ("terrain", "riverbed")]
    origin = np.concatenate([np.repeat(oid, len(t)) for oid,t in sources])
    tri = np.vstack([t for _,t in sources])
    # Four B4 lattice points have different heights on raw and street-fitted facets.
    # Use the incident-face majority, which follows the clipped edge.
    votes = defaultdict(Counter)
    for x,y,z in tri.reshape(-1,3):
        votes[x,y][z] += 1
    zmap = {xy: c.most_common(1)[0][0] for xy,c in votes.items()}
    for p in tri.reshape(-1,3):
        p[2] = zmap[tuple(p[:2])]
    keep = sh.area(sh.polygons(tri[:,:,:2])) > 1e-10
    tri, origin = tri[keep], origin[keep]
    polygons = sh.polygons(tri[:,:,:2])
    from greybox import StreetTie
    tie = StreetTie()
    road = {}
    for m,o,t in rows:
        if m["kind"] != "road" or o["id"] == BRIDGE:
            continue
        if o["id"] == RAMP:
            p = sh.Polygon(np.vstack([sections[0][:,:2], sections[1][::-1,:2]]))
        else:
            # B4 left a 5 cm exclusion buffer beside the retained street ends.
            # Extend just those cut vertices into the hole, then trim to terrain.
            v = t[:,:,:2].copy().reshape(-1,2)
            dist = sh.distance(sh.points(v),tie.mask)
            for j in np.flatnonzero((dist>.048) & (dist<.052)):
                q = np.asarray(sh.shortest_line(sh.Point(v[j]), tie.mask).coords)[-1]
                v[j] += 1.1*(q-v[j])
            p = sh.union_all(sh.polygons(v.reshape(-1,3,2)), grid_size=.001)
        road[o["id"]] = p
    ids = sorted(road, key=lambda k: (k != RAMP, k != "VGIN_RCL:353509", k))
    masks = [road[k] for k in ids]
    transition = sh.Polygon(np.vstack((sections[1][:,:2],sections[2][::-1,:2])))
    frame = sh.union_all([*sh.boundary(polygons), *sh.boundary(masks), transition.boundary], grid_size=.001)
    cells = sh.get_parts(sh.polygonize(sh.get_parts(frame)))
    pts = sh.point_on_surface(cells)
    owner = np.full(len(cells), -1)
    i,j = sh.STRtree(polygons).query(pts, predicate="within")
    owner[i] = j
    use = owner >= 0
    cells, pts, owner = cells[use], pts[use], owner[use]
    label = origin[owner].astype(object)
    i,j = sh.STRtree(masks).query(pts, predicate="within")
    for k in reversed(range(len(ids))):
        label[i[j == k]] = ids[k]
    subt, cell = sh.get_parts(sh.constrained_delaunay_triangles(cells), return_index=True)
    xyz = sh.get_coordinates(subt).reshape(-1,4,2)[:,:3]
    # Interpolate the plane of the parent facet. Reuse the same Z on every shared edge.
    planes = np.cross(tri[:,1]-tri[:,0], tri[:,2]-tri[:,0])
    ref = tri[owner[cell],0]
    normal = planes[owner[cell]]
    z = ref[:,2:3] - ((xyz-ref[:,None,:2])*normal[:,None,:2]).sum(2)/normal[:,2:3]
    for p,h in zip(xyz.reshape(-1,2), z.flat):
        zmap.setdefault(tuple(p),h)
    z = np.array([zmap[tuple(p)] for p in xyz.reshape(-1,2)]).reshape(-1,3)
    v = xyz.reshape(-1,2)
    seam = sh.distance(sh.points(v),tie.mask.boundary)<.001
    z.flat[seam] = tie.fit(v[seam],z.ravel()[seam])
    full = np.dstack((xyz,z))
    flip = ~sh.is_ccw(sh.get_exterior_ring(subt))
    full[flip] = full[flip,::-1]
    return {k:full[label[cell]==k] for k in set(label[cell])}, full[sh.contains(transition,pts)[cell]]


def attach_ramp(ground, sections, transition):
    # Same XY triangulation on the 4.83 m transition and its substrate. At the
    # start it meets ground exactly, then it rises to the measured deck.
    a,b = sections[1][:,:2]
    c,d = sections[2][:,:2]
    t = transition.reshape(-1,3)
    start = sh.distance(sh.points(t[:,:2]),sh.LineString([a,b]))
    end = sh.distance(sh.points(t[:,:2]),sh.LineString([c,d]))
    blend = np.where(start < .001, 0, np.where(end < .001, 1, start/(start+end)))
    assert np.ptp(sections[2][:,2]) == 0
    t[:,2] += blend*(sections[2][0,2]-t[:,2])
    join = np.unique(t[end < .001],axis=0)
    join = join[np.argsort(join[:,:2]@(d-c))]
    strip = list(transition)
    for west,east in zip([join]+sections[3:-1], sections[3:]):
        strip.extend([[west[0],p,q] for p,q in zip(east,east[1:])])
        strip.extend([[p,east[-1],q] for p,q in zip(west,west[1:])])
    return np.vstack((ground,strip)),len(strip)


def conform(rows):
    data = {o["id"]:t for _,o,t in rows}
    sections, moves = deck_sections(data)
    ground, transition = assign_ground(rows,sections)
    ground[RAMP], ramp_count = attach_ramp(ground[RAMP],sections,transition)
    caps = [sh.LineString(data[k][0,:2,:2]) for k in CAP_IDS]
    for m,o,t in rows:
        oid = o["id"]
        if oid in CAP_IDS:
            continue
        if oid in ground:
            t = ground[oid]
        if oid == RAMP:
            o = dict(o, elevated_faces_at_end=ramp_count)
        elif m["kind"] in ("barrier", "bridge_structure"):
            if m["kind"] == "bridge_structure":
                # Remove transverse end guards from both sides of the internal joint.
                t = t[sh.distance(sh.points(t[:,:,:2].mean(1)), sh.union_all(caps)) > .001]
            for v in t.reshape(-1,3):
                if tuple(v[:2]) in moves:
                    v += moves[tuple(v[:2])]
        yield m,o,t


def assemble(rows):
    meshes, indices = {}, defaultdict(dict)
    ids = set()
    for meta, o, t in rows:
        name = meta["name"]
        m = meshes.setdefault(name, dict(meta, vertices=[], faces=[], objects=[]))
        index = indices[name]
        start = len(m["faces"])
        for tri in np.round(t, 6).tolist():
            face = []
            for p in tri:
                v = tuple(p)
                if v not in index:
                    index[v] = len(index)
                    m["vertices"].append(v)
                face.append(index[v])
            if len(set(face)) == 3:
                m["faces"].append(face)
        if len(m["faces"]) > start:
            assert o["id"] not in ids
            ids.add(o["id"])
            m["objects"].append(dict(o, face_start=start, face_count=len(m["faces"])-start))
    return [m for m in meshes.values() if m["faces"]]


def save(dest, meshes):
    tiles = dest / "tiles"
    tiles.mkdir(parents=True, exist_ok=False)
    file = tiles / "T_C1.json"
    file.write_text(json.dumps(dict(tile="C1", frame="local tmerc m, z NAVD88; UE=(100x,-100y,100(z-10))", meshes=meshes),
                               separators=(",", ":")) + "\n")
    man = dict(revision=sha256(Path(__file__)), source="geo_b4", source_sha256=REVISION,
               sources="tools/phase4c/PIPELINE.md (VGIN CC0, 3DEP and NHD USGS, retained project street edge)",
               pilot="C1 trial, not a production seed. Whole masses by bbox centre. No Overture heights or paths.",
               omitted_cap_guards=sorted(CAP_IDS),
               estimates="Road widths and assignments, approach transition, canopy and riverbed per B4",
               bounds=BOUNDS, tiles={file.name:dict(sha256=sha256(file), bytes=file.stat().st_size,
                                                   meshes=[m["name"] for m in meshes])})
    (dest / "manifest.json").write_text(json.dumps(man, indent=2))
    print(file, len(meshes), sum(len(m["objects"]) for m in meshes), sum(len(m["faces"]) for m in meshes))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("name")
    a = ap.parse_args()
    if not a.name.isalnum():
        raise SystemExit("Use a fresh alphanumeric trial name")
    save(OUT / a.name, assemble(conform(list(records()))))
