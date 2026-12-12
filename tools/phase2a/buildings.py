"""Build the four VGIN envelopes from filtered USGS returns. No Overture input."""
from collections import Counter
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT / "Saved/research/lidar"
OUT = ROOT / "Saved/phase2a"
sys.path.insert(0, str(CACHE / "packages"))
import numpy as np
import shapely as sh


# Row vectors in the street frame map to (east, north) via uv @ ROT.
ROT = np.array([[-2, -1], [1, -2]]) / np.sqrt(5)
ORIGIN = [-77.45962408, 38.30369769]
SCALE = [87469.00659678514, 111002.2313198129]


def inputs():
    raw = np.load(CACHE / "returns.npy")
    good = ((raw[:, 6].astype(int) & 4) == 0) & (raw[:, 4] == 0) & ~np.isin(raw[:, 3], [7, 18])
    points = raw[good, :4]
    points[:, :2] = points[:, :2] @ ROT.T
    footprints = {}
    for feature in json.loads((ROOT / "data/footprints.geojson").read_bytes())["features"]:
        ring = np.array(feature["geometry"]["coordinates"][0])
        footprints[int(feature["id"])] = sh.Polygon(((ring - ORIGIN) * SCALE) @ ROT.T)
    return points, footprints


def parts(footprints):
    # Interpret breaks in 1 m transverse and longitudinal median profiles. Box
    # boundaries only divide the source polygons. No snapping the street edges.
    # A ridge is (axis perpendicular to ridge, approximate ridge position).
    for fid, poly in footprints.items():
        left = poly
        cells = []

        def take(name, rect, ridge=None, confidence="medium"):
            nonlocal left
            clip = sh.box(*rect) if isinstance(rect, tuple) else rect
            # Exclude zero-area lines left along a previous cut.
            part = left.intersection(clip).buffer(0)
            assert part.geom_type == "Polygon" and part.area > 1, (name, part)
            cells.append((name, part, ridge, confidence))
            left = left.difference(clip)

        if fid == 2317337:
            take("Alley_North", sh.box(0, 31.9, 60, 45).union(sh.box(44.8, 30.7, 60, 45)))
            take("Caroline_North", (0, 24.5, 20.9, 40))
            take("William_Court", (20.9, 24.5, 44.8, 40), confidence="low")
            take("William_Corner", (0, 0, 33.3, 32))
            take("William_02", (0, 0, 40, 32), (1, 17))
            take("William_03", (0, 0, 46.7, 30), (1, 14.5))
            take("William_04_Rear", (46.7, 21.4, 53.5, 30))
            take("William_04", (0, 0, 53.5, 32), (1, 15.8))
            take("William_05", (0, 0, 61.3, 32), (1, 18.6))
            take("William_06", (0, 0, 68.4, 32), (1, 18.6))
            take("William_West_Rear", (68.4, 24, 80, 30), confidence="low")
            take("William_West", (0, 0, 80, 32), (1, 17))
        elif fid == 2317326:
            take("Alley_South_Gable", (42.5, 40, 60, 52.7), (0, 46.3))
            take("Alley_South_Low", (0, 40, 60, 52.7))
            take("Caroline_01", (0, 40, 60, 60.5))
            take("Caroline_02", (0, 40, 60, 68.8), (0, 16.8))
            take("Caroline_03", (0, 40, 60, 84.8), (0, 16))
            take("Caroline_04_Rear", (23.5, 84.8, 50, 92.9))
            take("Caroline_04", (0, 84.8, 24, 92.9), (0, 16.7))
            take("George_Low", (0, 106.4, 60, 120))
            take("Caroline_05", (0, 92.9, 21.5, 107), (0, 15.8))
            take("George_Court", (21.5, 92.9, 50, 98), confidence="low")
            take("George_Rear", (21.5, 98, 50, 107), (1, 102.6))
        elif fid == 2317314:
            take("Museum_North", (75, 20, 95, 34.4), (0, 85.2), "high")
            take("Museum_Center", (75, 20, 95, 49.1), (0, 85.2), "high")
            take("Museum_South", (75, 20, 95, 60), (0, 85.2), "high")
        elif fid == 2317305:
            take("Church_Nave", (59.8, 90, 95, 110), (1, 100), "high")
            take("Church_East", (50, 89.8, 60, 110), (0, 57))
            take("Church_Link", (50, 69.7, 70, 91), (0, 57))
            take("Church_Hall", (50, 55, 70.8, 70), (1, 65.4))
            take("Church_Annex", (70.8, 55, 77.7, 68), (1, 63.5), "low")
            take("Church_West", (77.7, 55, 95, 68), (1, 63.6))
        assert left.area < 1e-6, (fid, left.area)
        assert abs(sum(cell[1].area for cell in cells) - poly.area) < 1e-6
        for cell in cells:
            yield fid, *cell


def design(xy, ridge):
    if ridge:
        axis, center = ridge
        return np.column_stack([np.ones(len(xy)), np.abs(xy[:, axis] - center)])
    return np.column_stack([np.ones(len(xy)), xy])


def fit(points, poly, ridge):
    # Inset for the edge of the laser footprint and small roof/wall offsets.
    mask = sh.contains_xy(poly.buffer(-0.55), *points[:, :2].T) & (points[:, 3] != 2)
    pts = points[mask, :3]
    assert len(pts) >= 10
    candidates = [None]
    if ridge:
        axis, center = ridge
        candidates = [(axis, round(center + delta, 2)) for delta in np.arange(-0.6, 0.61, 0.1)]
    best = None
    for crease in candidates:
        mat = design(pts[:, :2], crease)
        z = pts[:, 2]
        beta = np.linalg.lstsq(mat, z, rcond=None)[0]
        beta[0] += np.median(z - mat @ beta)
        for _ in range(8):
            # Robust IRLS. Roof vents, wall hits and shadowed yards are frequent.
            w = 1 / np.maximum(0.12, np.abs(z - mat @ beta))[:, None] ** 0.5
            beta = np.linalg.lstsq(mat * w, z * w[:, 0], rcond=None)[0]
        err = np.abs(z - mat @ beta)
        loss = np.minimum(err, 1.0).mean()
        if best is None or loss < best[0]:
            best = loss, crease, beta, err
    _, crease, beta, err = best
    return crease, beta, dict(returns=len(err), median_error_m=round(float(np.median(err)), 3),
                              within_50cm=round(float(np.mean(err <= 0.5)), 3))


def shell(poly, bottom, crease, beta):
    # Split the upper surface *at* the ridge. Triangulate the matching base
    # and close only the outside edges, leaving no wall inside a gable.
    halves = [poly]
    if crease:
        axis, r = crease
        cut = sh.box(0, 0, r, 150) if axis == 0 else sh.box(0, 0, 150, r)
        halves = [poly.intersection(cut), poly.difference(cut)]
    lookup, top, edges = {}, [], set()
    for half in halves:
        for tri in sh.constrained_delaunay_triangles(half).geoms:
            face = []
            for xy in sh.orient_polygons(tri).exterior.coords[:-1]:
                face.append(lookup.setdefault(xy, len(lookup)))
            top.append(face)
            for a, b in zip(face, face[1:] + face[:1]):
                if (b, a) in edges:
                    edges.remove((b, a))
                else:
                    edges.add((a, b))
    n = len(lookup)
    roof = np.array(list(lookup))
    z = design(roof, crease) @ beta
    assert z.min() > bottom
    vertices = np.column_stack([np.tile(roof, (2, 1)), np.r_[z, np.full(n, bottom)]])
    faces = top + [[k+n, j+n, i+n] for i, j, k in top]
    for a, b in sorted(edges):
        faces.extend([[b, a, a+n], [b, a+n, b+n]])
    return vertices, faces


def mesh(name, confidence, vertices, faces, **stats):
    kind = name.split("_")[0].lower()
    xyz = np.asarray(vertices, dtype=float)
    xyz[:, :2] = xyz[:, :2] @ ROT
    xyz = xyz.round(5)
    edges = Counter((a,b) for face in faces for a,b in zip(face,face[1:]+face[:1]))
    assert all(edges[b,a] == count == 1 for (a,b),count in edges.items()), name
    a,b,c = xyz[faces].transpose(1,0,2)
    normals = np.cross(b-a,c-a)
    assert np.linalg.norm(normals,axis=1).min() > 1e-7, name
    assert (a*normals).sum() > 0, name
    print(name, len(xyz), np.round(xyz[:,2].max(),2), stats)
    return dict(name=name, confidence=confidence, vertices=xyz.tolist(), faces=faces,
                kind=kind if kind in ("museum","church") else "building", evidence=stats)


def rings(center, count, profile):
    # Each row gives the elevation and radius to a face. Four sides give the
    # square clock tower. Eight give a faceted copper spire.
    theta = (np.arange(count) + 0.5) * 2*np.pi/count
    unit = np.column_stack([np.cos(theta),np.sin(theta)]) / np.cos(np.pi/count)
    vertices, faces = [], []
    for z, radius in profile:
        offset = len(vertices)
        vertices.extend([x,y,z] for x,y in center + unit * radius)
        for i in range(count):
            if offset:
                a = offset + i
                b = offset + (i+1) % count
                faces.extend([[a-count,b-count,b], [a-count,b,a]])
    for j in range(1,count-1):
        faces.extend([[0,j+1,j], [offset,offset+j,offset+j+1]])
    return vertices,faces


def landmarks(points):
    u,v,z = points[:, :3].T
    # High isolated clusters at the ends of Old Town Hall's three ridges.
    # Widths inferred from photographs. Only the southmost stack lacks a hit.
    for label,y,base in [("North",27.1,27), ("Center_N",34.7,31),
                         ("Center_S",48.8,31), ("South",54.9,27)]:
        mask = (np.abs(u-85.2)<0.85) & (np.abs(v-y)<0.75) & (z>base+1.9)
        height = float(np.median(z[mask])) if mask.any() else 29.7
        stack = sh.box(84.5,y-0.31,85.9,y+0.31)
        verts,faces = shell(stack,base,None,np.array([height,0,0]))
        yield mesh("Museum_Stack_"+label, "medium" if mask.any() else "low", verts, faces,
                   source=2317314, returns=int(mask.sum()))

    center = np.array([86.9,100.0])
    # The square tower projects beyond the generalized nave rectangle.
    tower = [(16.5,3.04),(36.9,3.04),(37.15,3.18),(37.38,3.18),
             (37.45,3.00),(41.2,3.00),(41.65,3.47),(41.9,3.47),(47.65,1.87)]
    yield mesh("Church_Tower", "medium", *rings(center,4,tower), source=2317305)
    # Four gabled dormers project over the sloping hip. Their size is approximate.
    for side in range(4):
        dormer = sh.box(0.5,-1.04,2.93,1.04)
        verts,faces = shell(dormer,42.1,(1,0),np.array([47.35,-1.35]))
        verts[:,:2] = center + verts[:,:2] @ np.linalg.matrix_power([[0,1],[-1,0]],side)
        yield mesh(f"Church_Belfry_{side+1}", "low", verts,faces,source=2317305)

    # The last laser hit is below the taper's inferred tip. Regress radii
    # against elevation, trimming the tiny top cross and hip from this fit.
    radius = np.hypot(u-center[0], v-center[1])
    mask = (radius < 3) & (z > 49) & (z < 62)
    slope, intercept = np.polyfit(z[mask], radius[mask], 1)
    tip = -intercept/slope
    assert 62 < tip < 73
    profile = [(47.5, (intercept+slope*47.5)*0.96), (tip,0.04)]
    yield mesh("Church_Spire","medium", *rings(center,8,profile), source=2317305,
               returns=int(mask.sum()), tip_estimate_m=round(float(tip),2))


def build():
    points, footprints = inputs()
    meshes = []
    for fid,name,poly,ridge,confidence in parts(footprints):
        crease, beta, stats = fit(points, poly, ridge)
        near = sh.contains_xy(poly.buffer(6), *points[:, :2].T) & (points[:, 3] == 2)
        base = min(points[near, 2], default=11.3) - 1.5
        vertices, faces = shell(poly, base, crease, beta)
        meshes.append(mesh(name, confidence, vertices, faces, source=fid,
                           ridge=crease, coefficients=beta.round(4).tolist(), **stats))
    meshes.extend(landmarks(points))
    return meshes


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    shapes = build()
    (OUT / "buildings.json").write_text(json.dumps({"meshes": shapes}, separators=(",", ":")))
