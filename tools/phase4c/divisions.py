"""Review-only frontage screening and polygon surgery on a pinned VGIN source.

The geometric inputs are approved VGIN shells, VGIN tax parcels, public-domain
NAD points and USGS 3DEP points. Decisions name roof regions explicitly. No
screen result authorizes a new unit. This tool never writes a scene or seed.
"""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "Saved/phase4c"
C1 = BASE / "c1"
OUT = C1 / "revision/geography"
SOURCE = C1 / "blender/publish/current.json"
SOURCE_SHA = "68f4fc34d5a358760caca4d58742bfeaa4543dd50930792f14796a14a08292cc"
sys.path[:0] = [str(ROOT / "Saved/research/lidar/packages")]
import numpy as np
import shapely as sh

# Row vectors in the project's street frame. Near the Square u increases
# toward Princess Anne and v toward George. All heights are metres NAVD88.
ROT = np.array([[-2, 1], [-1, -2]]) / np.sqrt(5)


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def dump(path, data):
    text = json.dumps(data, indent=2, allow_nan=False) + "\n"
    if path.is_file() and path.read_bytes() != text.encode():
        raise FileExistsError(f"Different revision at {path}. Choose a fresh output directory.")
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("x", encoding="utf8", newline="\n") as stream:
            stream.write(text)


def inspect(scene):
    """Return eligible simple shells and per-parent signatures independent of packing."""
    result, pins, skipped = {}, {}, {}
    counts = Counter(o["id"] for m in scene["meshes"] if m["kind"].startswith("building")
                     for o in m["objects"])
    preseed = ("instances" not in scene and "tile" in scene and
               scene.get("frame","").startswith("local tmerc m, z NAVD88"))
    for m in scene["meshes"]:
        if not m["kind"].startswith("building"):
            continue
        inst = ([dict(position=[0,0,0],yaw=0)] if preseed else
                [i for i in scene.get("instances",[]) if i["mesh"] == m["name"]])
        xyz, ids = np.array(m["vertices"]), np.array(m["faces"])
        for record in m["objects"]:
            key = record["id"]
            if preseed and "parts" not in record:
                record = dict(record, start=record["face_start"], count=record["face_count"],
                              parts=[dict(id=key+"/body",count=record["face_count"])])
            if (counts[key] != 1 or not key.startswith("VGIN:") or not key[5:].isdigit()
                or not re.fullmatch(r"vgin_(city|[0-9]{3,5})",record.get("source") or "") or len(inst) != 1
                or inst[0]["yaw"] or record.get("yaw") or inst[0]["position"][2]
                or any(tag in json.dumps(record).lower() for tag in ("odbl", "overture"))):
                skipped[key] = "Ambiguous ID, unapproved provenance or transformed instance"
                continue
            parts = record.get("parts", [])
            if len(parts) != 1 or parts[0]["id"] != key + "/body" or record.get("authored"):
                skipped[key] = "Already divided or authored"
                continue
            start = record["start"]
            tri = xyz[ids[start:start+record["count"]]] + np.asarray(inst[0]["position"])
            levels = np.unique(tri[:, :, 2])
            if len(levels) != 2:
                skipped[key] = "Already shaped or no simple roof"
                continue
            base, roof = map(float, levels)
            faces = sh.polygons(tri[:, :, :2])
            poly = sh.union_all(faces[sh.area(faces) > 1e-9])
            if poly.geom_type != "Polygon" or not poly.is_valid:
                skipped[key] = "Multipart or invalid silhouette"
                continue
            metadata = {k:v for k,v in record.items() if k not in ("start","parts")}
            metadata["parts"] = [{k:v for k,v in p.items() if k != "start"} for p in parts]
            payload = json.dumps([metadata, tri.tolist()],sort_keys=True).encode()
            pins[key] = hashlib.sha256(payload).hexdigest()
            result[key] = sh.transform(poly, lambda a: a @ ROT), base, roof
    return result, pins, skipped


def buildings(scene):
    return inspect(scene)[0]


def cloud(bounds):
    """Use each EPT survey exactly once. Drop the other survey's coarse root."""
    result = []
    x0, y0, x1, y1 = sh.transform(sh.box(*bounds), lambda a: a @ ROT.T).bounds
    for survey, depth in [(2, "9_0"), (3, "0_9")]:
        pts = np.load(BASE / f"work/ept_d{depth}_play.npy", mmap_mode="r")
        x, y, z, cls, tag = pts.T
        a = pts[(x >= x0) & (x <= x1) & (y >= y0) & (y <= y1) &
                (tag == survey) & ((cls == 1) | (cls == 6))]
        result.append(np.column_stack((a[:, :2] @ ROT, a[:, 2])))
    return np.vstack(result)


def sample(pts, g, base):
    x0, y0, x1, y1 = g.bounds
    x, y, z = pts.T
    q = pts[(x >= x0) & (x <= x1) & (y >= y0) & (y <= y1) & (z > base + 2.5)]
    return q[sh.contains_xy(g.buffer(-.55), q[:, 0], q[:, 1])]


def stats(z):
    row = {"n": len(z)}
    if len(z):
        for p, value in zip((10, 50, 60, 90), np.percentile(z, [10, 50, 60, 90])):
            row[f"p{p}"] = round(float(value), 2)
    return row


def partition(g, lines, regions):
    """Node the hand-reviewed cut network once. Require one seed per region."""
    network = sh.union_all([g.boundary, *(sh.LineString(line) for line in lines)])
    cells = [poly for poly in sh.get_parts(sh.polygonize([network])) if g.contains(poly.representative_point())]
    selected = []
    for cid, unit, seed, height, role in regions:
        matches = [poly for poly in cells if poly.contains(sh.Point(seed))]
        if len(matches) != 1:
            raise ValueError(f"Ambiguous seed {cid} at {seed}")
        selected.append((cid, unit, matches[0], height, role))
    if len({id(r[2]) for r in selected}) != len(cells) or len(selected) != len(cells):
        raise ValueError(f"Expected one seed per cell: {[(round(p.area, 2), p.representative_point().wkt) for p in cells]}")
    return selected


def xyz(xy, z):
    return (*xy, z)


def wall(a, b, lo, hi, levels):
    # Two monotonic vertical chains. Include every touching wall's endpoints,
    # even at three-way steps, to avoid hanging vertices and duplicated faces.
    left, right = [sorted({lo, hi} | {z for z in levels[p] if lo < z < hi}) for p in (a, b)]
    for z0, z1 in zip(right, right[1:]):
        yield xyz(a, lo), xyz(b, z0), xyz(b, z1)
    for z0, z1 in zip(left, left[1:]):
        yield xyz(a, z0), xyz(b, hi), xyz(a, z1)


def shells(key, base, selected, pts):
    """One manifold shell per source ID. Each face has one child owner."""
    edges = {}
    levels = defaultdict(set)
    cells = []
    for cid, unit, region, h, role in selected:
        poly = sh.orient_polygons(sh.transform(region, lambda p: np.round(p @ ROT.T, 6)))
        assert poly.is_valid and poly.area > 1 and h > base
        border = []
        for ring in [poly.exterior, *poly.interiors]:
            for a, b in zip(ring.coords, list(ring.coords)[1:]):
                assert (a, b) not in edges and a != b
                edges[a, b] = h
                levels[a].add(h)
                border.append((a, b))
        sample_z = sample(pts, region, base)[:, 2]
        cells.append((cid, unit, role, h, poly, border, stats(sample_z)))
    children = []
    for cid, unit, role, h, poly, border, obs in cells:
        triangles = []
        for face in sh.get_parts(sh.constrained_delaunay_triangles(poly)):
            ring = list(sh.orient_polygons(face).exterior.coords)[:3]
            triangles.append([xyz(p, h) for p in ring])
            triangles.append([xyz(p, base) for p in ring[::-1]])
        for a, b in border:
            low = edges.get((b, a), base)
            if h > low:
                triangles.extend(wall(a, b, low, h, levels))
        vertices = {}
        faces = [[vertices.setdefault(p, len(vertices)) for p in tri] for tri in triangles]
        children.append(dict(id=f"{key}/C{cid:04d}", unit=f"{key}/U{unit:04d}", role=role, roof_m=h,
                             vertices=list(vertices), triangles=faces, evidence=dict(all_depth=obs)))
    return children


def audit(g, base, children):
    """Test the actual serialized surfaces, including seams after XYZ welding."""
    assert len(set(c["id"] for c in children)) == len(children)
    edges = Counter()
    surfaces = []
    roofs = []
    bottoms = []
    expected = 0.
    for child in children:
        points = np.asarray(child["vertices"])
        faces = np.asarray(child["triangles"])
        assert np.isfinite(points).all() and faces.min() == 0 and faces.max() == len(points) - 1
        tri = points[faces]
        surfaces.append(tri)
        for face in tri:
            a, b, c = map(tuple, face)
            edges.update([(a,b), (b,c), (c,a)])
        nz = np.cross(tri[:,1]-tri[:,0], tri[:,2]-tri[:,0])[:,2]
        assert (tri[nz>0, :, 2] == child["roof_m"]).all() and (tri[nz<0, :, 2] == base).all()
        assert (points[:,2] >= base).all() and (points[:,2] <= child["roof_m"]).all()
        roofs.extend(sh.polygons(tri[nz>0, :, :2]))
        bottoms.extend(sh.polygons(tri[nz<0, :, :2]))
        expected += nz[nz>0].sum() * .5 * (child["roof_m"]-base)
    assert all(n == 1 and edges[b,a] == 1 for (a,b), n in edges.items()), "Open or duplicated edge"
    source = sh.transform(g, lambda p: p @ ROT.T)
    diffs = []
    for layer in (roofs, bottoms):
        joined = sh.union_all(layer)
        delta = source.symmetric_difference(joined).area
        assert delta < .0005 and abs(sum(p.area for p in layer)-joined.area) < 1e-8, delta
        diffs.append(delta)
    tri = np.vstack(surfaces)
    f32 = tri.astype(np.float32)
    assert len(np.unique(f32.reshape(-1,3), axis=0)) == len(set(a for a,b in edges))
    area = np.linalg.norm(np.cross(f32[:,1]-f32[:,0], f32[:,2]-f32[:,0]), axis=1) * .5
    assert min(area) > 1e-6, min(area)
    volume = float((tri[:,0]*np.cross(tri[:,1], tri[:,2])).sum()/6)
    assert abs(volume-expected) < 1e-6
    return dict(children=len(children), groups=len({c["unit"] for c in children}), triangles=len(tri),
                area_m2=source.area, coverage_delta_m2=max(diffs), volume_m3=volume, min_face_m2=float(min(area)))


def caroline(g):
    """Ten frontage bands. Tie long lines into existing rear wing corners."""
    def corner(u, v):
        p = min(g.exterior.coords, key=lambda xy: np.linalg.norm(np.subtract(xy, (u,v))))
        assert np.linalg.norm(np.subtract(p, (u,v))) < .05
        return p

    # Shared corner and T coordinates are literal, not separately rounded.
    lines = [
        [(-10,26.5), corner(-39.48,26.07)],
        [(-10,35.4), corner(-43.62,34.68)],
        [(-10,43), corner(-24.09,42.84)],
        [(-10,53.1), (-24,53.1), corner(-51.40,51.61)],
        [(-24,53.1), corner(-24.09,42.84)],
        [(-10,61.5), (-15.2,61.5), corner(-84.96,59.73)],
        [(-15.2,61.5), (-15.2,72.4), (-18.6,72.4), (-18.6,76)],
        [(-10,76), (-18.6,76), corner(-44.58,75.21)],
        [(-10,82), (-24,82), corner(-44.56,81.43)],
        [(-24,82), (-24,98)],
        [(-10,98), (-24,98), corner(-46.43,96.93)],
        [(-10,106.7), (-22,106.7), (-48,106.7)],
        [(-22,106.7), (-22,98)]]
    # Child ID, estimated frontage group, interior anchor, elevation, mass role.
    regions = [
        (1,1,(-13,17),19.8,"front"), (2,2,(-13,30),20.6,"front"),
        (3,3,(-13,39),18.0,"front"), (4,4,(-13,48),22.9,"front"),
        (5,5,(-13,57),17.0,"front"), (6,6,(-13,67),19.6,"front"),
        (7,7,(-13,79),17.1,"front"), (8,8,(-13,90),19.2,"front"),
        (9,9,(-13,101),22.6,"front"), (10,10,(-13,108),19.1,"front"),
        (11,6,(-25,70),24.5,"setback"), (12,4,(-32,49),15.6,"rear"),
        (13,8,(-36,87),21.1,"rear"), (14,9,(-32,101),15.9,"rear")]
    return lines, regions


CAROLINE = "VGIN:2317350"


def candidate(key, building, pts, lines, regions, note, frontage, digest, sources=None):
    """Only approved decisions reach here. Indices are local to each child."""
    g, base, old_top = building
    selected = partition(g, lines, regions)
    children = shells(key, base, selected, pts)
    for c, (_, _, region, _, _) in zip(children, selected):
        if frontage:
            axis, sign, offset = frontage
            sampled = sample(pts, region, base)
            near = sampled[(sampled[:,axis]-offset)*sign < 11]
            c["evidence"]["front"] = stats(near[:,2])
    check = audit(g, base, children)
    sources = sources or "VGIN 2026 Q4 footprint, clipped in C1. USGS 3DEP Northern Virginia 2022. Roof levels estimated in metres NAVD 88."
    return dict(id=key, source_sha256=digest, children=children,
                evidence=dict(sources=sources, decision=note, previous_roof_m=old_top, base_m=base), checks=check)


def first(building, pts):
    note = ("Ten approximate frontage bands based on earlier 2B roof breaks and VGIN 2026 Q3 parcel transects. "
            "The duplicated parcel records 1045121 to 1045124 share one geometry. "
            "U0006 has a continuous low front with the 24.5 m roof set back about 4 then 7.4 m at station 72.4. "
            "The George end U0010 is provisional due to sparse front returns. "
            "Three coarse rear roof estimates retain major changes in depth. Long slopes are simplified. "
            "Groups describe visible massing, not ownership or surveyed boundaries.")
    return candidate(CAROLINE, building, pts, *caroline(building[0]), note, (0,-1,-10.5), SOURCE_SHA)


def roof_steps(points, bounds):
    """Require two adjacent 2 m strips and stable bins to either side."""
    low = np.floor(np.array(bounds[:2])/2).astype(int)
    high = np.ceil(np.array(bounds[2:])/2).astype(int)
    grid = np.full(high-low, np.nan)
    bins = defaultdict(list)
    for xyz_, ij in zip(points, np.floor(points[:, :2]/2).astype(int)-low):
        bins[tuple(ij)].append(xyz_[2])
    for ij, zs in bins.items():
        if len(zs) >= 6:
            grid[ij] = np.percentile(zs, 60)
    steps = []
    windows = 0
    for axis, cells in enumerate((grid, grid.T)):
        if cells.shape[0] < 4 or cells.shape[1] < 2:
            continue
        windows += int(np.isfinite(np.lib.stride_tricks.sliding_window_view(cells,(4,2))).all(axis=(-2,-1)).sum())
        dz = np.diff(cells,axis=0)
        stable = (abs(dz[1:-1]) >= 2) & (abs(dz[:-2]) <= .9) & (abs(dz[2:]) <= .9)
        pairs = stable[:,1:] & stable[:,:-1] & (dz[1:-1,:-1]*dz[1:-1,1:] > 0)
        for i,j in zip(*np.where(pairs)):
            ij = np.array([i+2,j+1])
            at = (2*((ij[::-1] if axis else ij)+low)).tolist()
            steps.append(dict(uv=at, axis=axis, deltas_m=dz[i+1,j:j+2].round(2).tolist()))
    return steps, windows


def screen(shapes, parcels, nad, pts):
    """Return review candidates without creating any divisions or child IDs.

    shapes maps stable parent IDs to (polygon, base, top), parcels maps state
    record IDs to polygons. nad yields (point, (street,number)). pts is a
    NumPy array of filtered non-ground xyz points. Use one metric frame.
    """
    keys = sorted(parcels)
    index = sh.STRtree([parcels[k] for k in keys])
    leaders = []
    for i,k in enumerate(keys):
        if not any(j<i and parcels[k].equals(parcels[keys[j]]) for j in index.query(parcels[k])):
            leaders.append(i)
    unique = {i:parcels[keys[i]] for i in leaders}
    nad = [(p,label) for p,label in nad if all(label)]
    addresses = sh.STRtree([p for p,label in nad])
    result = {}
    for key, (g,base,top) in sorted(shapes.items()):
        lots = sorted(keys[i] for i in index.query(g) if i in unique and
                      g.intersection(unique[i]).area >= max(25,.05*g.area))
        count = len({nad[j][1] for j in addresses.query(g,predicate="contains")})
        elevated = sample(pts,g,base)
        steps,windows = roof_steps(elevated,g.bounds)
        result[key] = dict(parcels=lots, distinct_addresses=count, coverage_windows=windows,
                           roof=stats(elevated[:,2]), steps=steps, old_top=top,
                           review=len(lots)>=2 or count>=2 or bool(steps))
    return result


def local_sources():
    """Verify the complete VGIN snapshot and the public-domain address source."""
    import pyproj
    sys.path.insert(1,str(ROOT / "Saved/research/review/overturelib"))
    import pyarrow.parquet as pq
    xy = pyproj.Transformer.from_crs(4326,
        "+proj=tmerc +lat_0=38.30369769 +lon_0=-77.45962408 +k=1 +x_0=0 +y_0=0 +ellps=WGS84 +units=m +no_defs",
        always_xy=True)

    def project(geom):
        return sh.transform(geom,lambda a:np.column_stack(xy.transform(*a.T)) @ ROT)

    path = C1 / "divisions/parcels"
    records = read(path / "parcels.json")
    ids = read(path / "ids.json")["objectIds"]
    assert not records.get("exceededTransferLimit") and len(records["features"]) == len(ids) == 286
    parcels = {r["properties"]["OBJECTID"]:sh.make_valid(project(sh.geometry.shape(r["geometry"])))
               for r in records["features"]}
    assert set(parcels) == set(ids)
    rows = pq.read_table(ROOT / "Saved/research/review/address.parquet",
                         columns=["sources","geometry","street","number"])
    for sources in rows["sources"].to_pylist():
        source, = sources
        assert (source["provider"], source["dataset"], source["version"], source["license"]) == (
            "us_dot", "National Address Database", "20260930", "LicenseRef-Public-Domain-US")
    points = project(sh.from_wkb(rows["geometry"].to_pylist()))
    return parcels, list(zip(points, zip(rows["street"].to_pylist(), rows["number"].to_pylist())))



def unique_support(building, lines, regions, pts, frontage):
    """Count exact XYZ only once across overlapping EPT sample files."""
    g, base, _ = building
    result = {}
    for cid, unit, region, z, role in partition(g, lines, regions):
        raw = sample(pts, region, base)
        unique = np.unique(raw,axis=0)
        entry = {"pooled": stats(raw[:,2]), "unique": stats(unique[:,2])}
        if frontage:
            axis,sign,offset = frontage
            for name,points in [("pooled_front",raw),("unique_front",unique)]:
                entry[name] = stats(points[(points[:,axis]-offset)*sign<11,2])
        result[f"C{cid:04d}"] = entry
    return result


def c1(out):
    """Replay approved C1 against the immutable handoff, not a working scene."""
    from c1_divisions import decisions, HOLD
    fixture = OUT / "fixture/current.json"
    if sha(fixture) != SOURCE_SHA:
        raise ValueError("C1 fixture differs from the reviewed source")
    shapes,pins,skipped = inspect(read(fixture))
    assert len(shapes)==221 and not skipped
    pts = cloud(sh.total_bounds([g for g,_,_ in shapes.values()]))
    raw = screen(shapes,*local_sources(),pts)
    dump(out/"screen.json",raw)
    choices = decisions()
    queued = {int(k[5:]) for k,r in raw.items() if r["review"]}
    assert queued == set(choices) | set(HOLD) | {2317350} and len(queued)==47
    assert not set(choices) & set(HOLD)
    report = {}
    for key,building in sorted(shapes.items()):
        oid = int(key[5:])
        q = sample(pts,building[0],building[1])
        unique = np.unique(q, axis=0)
        detections,windows = roof_steps(unique,building[0].bounds)
        info = raw[key]
        assert bool(detections) == bool(info["steps"])
        r = dict(pin=pins[key], pooled=len(q), unique=len(unique), steps=len(detections),
                 unique_windows=windows, review=info["review"], status="not flagged")
        report[key] = r
        if not r["review"]:
            continue
        if oid in HOLD:
            r.update(status="hold", reason=HOLD[oid])
            continue
        if key == CAROLINE:
            lines,regions = caroline(building[0])
            frontage = (0,-1,-10.5)
            output = first(building,pts)
        else:
            lines,regions,note,frontage = choices[oid]
            output = candidate(key,building,pts,lines,regions,note,frontage,SOURCE_SHA)
        target = out / f"{oid}.json"
        dump(target,output)
        verify = read(target)
        assert audit(building[0],building[1],verify["children"]) == verify["checks"]
        r.update(status="reviewed", reason=output["evidence"]["decision"],sha256=sha(target),
                 checks=output["checks"], support=unique_support(building,lines,regions,q,frontage))
    sources = [fixture, C1/"divisions/parcels/ids.json", C1/"divisions/parcels/parcels.json",
               ROOT/"Saved/research/review/address.parquet", ROOT/"tools/phase2b/context.py",
               ROOT/"Saved/phase2b/context.json", BASE/"work/ept_d9_0_play.npy", BASE/"work/ept_d0_9_play.npy"]
    result = dict(inputs={s.relative_to(ROOT).as_posix():sha(s) for s in sources},
                  counts=dict(Counter(r["status"] for r in report.values())), parents=report)
    dump(out/"decisions.json",result)
    print(result["counts"])
    return result



def eligible(seed, current):
    """Retain only parents identical to the trusted unedited seed."""
    def checked(scene):
        bodies, hashes, rejected = inspect(scene)
        for m in scene["meshes"]:
            if not m["kind"].startswith("building"):
                continue
            for obj in m["objects"]:
                key = obj["id"]
                if key in hashes:
                    a = obj.get("start",obj.get("face_start"))
                    faces = m.get("slots",[])[a:a+obj.get("count",obj.get("face_count"))]
                    material = [m["materials"][i] for i in faces]
                    info = [hashes[key],m.get("collision"),m.get("visible"),material]
                    hashes[key] = hashlib.sha256(json.dumps(info,sort_keys=True).encode()).hexdigest()
        return bodies,hashes,rejected
    _, original, _ = checked(seed)
    shells_, current_pins, skipped = checked(current)
    for key in list(shells_):
        if original.get(key) != current_pins[key]:
            skipped[key] = "Changed since seed or absent from approved seed"
            del shells_[key]
    for key in original.keys() - current_pins.keys() - skipped.keys():
        skipped[key] = "Missing from current source"
    return shells_, {k:original[k] for k in shells_}, skipped


def area(seed, current, evidence, out, review=None):
    """Two-pass local handoff for a fresh area. No dependency on C1 inputs."""
    source = sha(current)
    shapes, pins, skipped = eligible(read(seed),read(current))
    data = read(evidence)
    sources = data["sources"]
    if not isinstance(sources,str) or not sources.strip():
        raise ValueError("Document sources, dates and terms")
    parcels = {k:sh.geometry.shape(g) for k,g in data["vgin_parcels"].items()}
    nad = [(sh.Point(x,y),(street,number)) for x,y,street,number in data["nad"]]
    pts = np.unique(np.array(data["usgs_xyz"],dtype=float).reshape(-1,3),axis=0)
    if not np.isfinite(pts).all():
        raise ValueError("Non-finite USGS points")
    rows = screen(shapes,parcels,nad,pts)
    for key,row in rows.items():
        row["pin"] = pins[key]
    context = dict(seed_sha256=sha(seed),evidence_sha256=sha(evidence))
    exports = {}
    if review:
        plan = read(review)
        if any(plan.get(k)!=v for k,v in context.items()):
            raise ValueError("Review references a different seed or evidence set")
        for key, decision in plan["approved"].items():
            if key not in pins:
                skipped.setdefault(key,"Unknown or removed target")
                continue
            if decision.get("pin") != pins[key]:
                skipped[key] = "Review does not match this parent"
                continue
            regions = decision["regions"]
            if not decision["reason"].strip() or len(regions)<2 or any(
                type(c)!=int or type(u)!=int or min(c,u)<1 or role not in ("roof","front","rear","setback")
                for c,u,anchor,h,role in regions):
                raise ValueError(f"Invalid or missing review for {key}")
            value = candidate(key,shapes[key],pts,decision["lines"],regions,
                              decision["reason"],decision.get("frontage"),source,sources)
            target = out / f"{key[5:]}.json"
            dump(target,value)
            exports[key] = sha(target)
    report = dict(**context,source_sha256=source,rows=rows,skipped=skipped,exports=exports)
    dump(out/"review.json",report)
    print(len(rows),"eligible,",len(skipped),"skipped,",len(exports),"exports")
    return report


def main():
    if not __debug__:
        raise SystemExit("Run without -O to retain geometry assertions")
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action",required=True)
    replay = sub.add_parser("c1",help="replay the reviewed C1 fixture")
    replay.add_argument("--out",type=Path,default=OUT)
    future = sub.add_parser("area",help="screen a new area or export reviewed parents")
    for name in ("seed","current","evidence","out"):
        future.add_argument("--"+name,type=Path,required=True)
    future.add_argument("--review",type=Path)
    args = parser.parse_args()
    if not args.out.resolve().is_relative_to(BASE.resolve()):
        parser.error("Output must be in Saved/phase4c")
    if args.action == "c1":
        c1(args.out)
    else:
        area(args.seed,args.current,args.evidence,args.out,args.review)


if __name__ == "__main__":
    main()
