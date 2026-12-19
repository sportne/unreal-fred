"""Read-only local metre context and provisional roof estimates for offline previews.

Inputs and reuse: tools/phase4c/PIPELINE.md (VGIN CC0, USGS public domain).
Only the cached play surveys are sampled. No extrapolation to the horizon.
"""
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "Saved/research/lidar/packages"))
import numpy as np
import shapely as sh
from shapely.geometry import shape

info = {}
seeds = {}
_buildings = {}
_grid = None
_base = None


def _read(path, digest=None):
    data = path.read_bytes()
    if digest and hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"Geography digest mismatch at {path}")
    return json.loads(data)


def _scenes(base, manifest):
    for area in ("c1", "c2"):
        yield "T_" + area.upper(), _read(base / area / "blender/publish/current.json")
    for name, record in sorted(manifest["tiles"].items()):
        yield Path(name).stem, _read(base / "c3/geo/final/tiles" / name, record["sha256"])


def _objects(scene):
    instances = defaultdict(list)
    for instance in scene.get("instances", []):
        instances[instance["mesh"]].append(instance)
    for mesh in scene["meshes"]:
        kind = mesh["kind"]
        if kind != "road" and not kind.startswith("building"):
            continue
        triangles = np.asarray(mesh["vertices"])[mesh["faces"]]
        if "instances" in scene:
            instance, = instances[mesh["name"]]
            if instance["yaw"]:
                raise ValueError("Rotated context batch")
            triangles = triangles + instance["position"]
        for obj in mesh["objects"]:
            if "instances" in scene:
                start, count = obj["start"], obj["count"]
            else:
                start, count = obj["face_start"], obj["face_count"]
            yield kind, obj, triangles[start:start + count]


def _outline(tri):
    faces = sh.polygons(tri[:, :, :2])
    faces = faces[sh.area(faces) > 1e-9]
    if len(faces) == 0:
        raise ValueError("Missing context footprint")
    # Most shells have only a top cap. Overlapping caps and grade-separated
    # patches require a full union.
    try:
        poly = sh.coverage_union_all(faces)
    except sh.errors.GEOSException:
        return sh.union_all(faces)
    if not poly.is_valid:
        poly = sh.union_all(faces)
    return poly


def _reason(kind, obj, poly, levels, protected, published):
    key = obj["id"]
    if key in protected or obj.get("authored") or obj.get("yaw"):
        return "protected, authored or divided"
    if published and [p["id"] for p in obj.get("parts", [])] != [key + "/body"]:
        return "nonstandard placement"
    if not (re.fullmatch(r"VGIN:\d+", key) and
            re.fullmatch(r"vgin_(city|[0-9]{3,5})", obj.get("source") or "")):
        return "unsupported provenance"
    if kind != "building":
        return "provisional shell"
    if len(levels) != 2:
        return "shaped body"
    if poly.geom_type != "Polygon" or poly.interiors or len(poly.exterior.coords) != 5:
        return "requires simple quadrilateral"
    sides = np.diff(poly.exterior.coords, axis=0)
    length = np.linalg.norm(sides, axis=1)
    unit = sides / length[:, None]
    if min(length) < 3 or max(length) > 50 or np.max(abs((unit * np.roll(unit, 1, axis=0)).sum(axis=1))) > .12:
        return "size or skew outside simple fit envelope"
    return None


def load(root: Path):
    """Load all context once so AOI edges do not drop cross-owner occluders."""
    global _base, _grid, _buildings
    _grid = None
    _base = root / "Saved/phase4c"
    _buildings = {}
    info.clear()
    seeds.clear()
    roads = {}
    handoff = _read(_base / "c3/divisions/approved/handoff.json")
    manifest = _read(_base / "c3/geo/final/manifest.json", handoff["manifest_sha256"])
    protected = set(handoff["exports"])
    protected.update(_read(root / "tools/phase4b/ue_registry.json")["changed"])
    for path in (root / "Art/World").glob("*/registry/divisions.json"):
        protected.update(_read(path)["parents"])
    protected.update(f"VGIN:{r['source_id']}" for r in _read(_base / "protect/feature_map.json")
                     if r["rule"].startswith("SUPPRESS"))
    for feature in _read(_base / "protect/ownership_local.geojson")["features"]:
        if feature["properties"]["name"] == "visible_buildings_authored":
            for i, p in enumerate(sh.get_parts(shape(feature["geometry"]))):
                key = f"MarketSquare:{i}"
                _buildings[key] = sh.orient_polygons(p)
                info[key] = dict(tile="MarketSquare", reason="authored", zone="play",
                                 source="ownership", ground=None, seed_top=None)
    for tile, scene in _scenes(_base, manifest):
        for kind, obj, tri in _objects(scene):
            key = obj["id"]
            if kind == "road":
                if obj.get("bridge"):
                    continue
                label = (key, obj.get("name") or "")
                road = _outline(tri)
                roads[label] = road if label not in roads else roads[label].union(road)
                continue
            levels = np.unique(tri[:, :, 2])
            poly = _outline(tri)
            reason = _reason(kind, obj, poly, levels, protected, "instances" in scene)
            if key in _buildings:
                reason = "duplicate owner"
                poly = poly.union(_buildings[key])
            if (kind in ("building", "building_provisional") and len(levels) == 2
                    and reason in (None, "requires simple quadrilateral", "provisional shell",
                                   "size or skew outside simple fit envelope")
                    and not obj.get("canopy") and poly.is_valid):
                seeds[key] = (tri.copy(), poly.geom_type == "Polygon")
            else:
                seeds.pop(key, None)
            if poly.geom_type != "Polygon":
                poly = poly.convex_hull  # conservative obstruction only
            _buildings[key] = sh.orient_polygons(poly)
            info[key] = dict(tile=tile, zone=obj.get("zone"), source=obj.get("source"),
                             ground=float(levels[0]) + .30, seed_top=float(levels[-1]), reason=reason)
    return _buildings, roads


def _index(base):
    """32 m cells point into memory maps. Sort bounded chunks, retain only int32 offsets."""
    grid = defaultdict(list)
    for survey, suffix in [(2, "9_0"), (3, "0_9")]:
        points = np.load(base / f"work/ept_d{suffix}_play.npy", mmap_mode="r")
        for start in range(0, len(points), 500000):
            chunk = points[start:start + 500000]
            rows = np.flatnonzero((chunk[:, 4] == survey) & np.isin(chunk[:, 3], [1, 6]))
            if not len(rows):
                continue
            x, y = np.floor(chunk[rows, :2] / 32).astype(np.int32).T
            order = np.lexsort((x, y))
            bounds = np.flatnonzero(np.diff(x[order]) | np.diff(y[order])) + 1
            offsets = rows[order].astype(np.int32) + start
            for l, r in zip(np.r_[0, bounds], np.r_[bounds, len(order)]):
                i = order[l]
                grid[int(x[i]), int(y[i])].append((points, offsets[l:r]))
    return grid


def _samples(poly, ground):
    global _grid
    if _grid is None:
        _grid = _index(_base)
    inner = poly.buffer(-.35)
    x0, y0, x1, y1 = np.floor(np.array(inner.bounds) / 32).astype(int)
    rows = []
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            for cloud, offsets in _grid.get((x, y), []):
                p = cloud[offsets, :3]
                rows.append(p[(p[:, 2] > ground + 2.2) & sh.contains_xy(inner, *p[:, :2].T)])
    if not rows:
        raise ValueError("outside cached survey coverage")
    return np.unique(np.concatenate(rows), axis=0).astype(float)

def _model(v, points):
    if len(points) < 50:
        raise ValueError("insufficient unique roof returns")
    axis = v[1] - v[0]
    axis /= np.linalg.norm(axis)
    frame = np.array([axis, [-axis[1], axis[0]]])
    corners = (v - v.mean(axis=0)) @ frame.T
    xy = (points[:, :2] - v.mean(axis=0)) @ frame.T
    z = points[:, 2]
    hold = (np.floor(xy[:, 0]) + 2 * np.floor(xy[:, 1])) % 4 == 0
    if hold.sum() < 10 or (~hold).sum() < 35:
        raise ValueError("insufficient spatial holdout")
    ones = np.ones(len(xy))

    def solve(a):
        mask = ~hold
        for _ in range(5):
            c, _, rank, _ = np.linalg.lstsq(a[mask], z[mask], rcond=None)
            if rank < len(c):
                raise ValueError("degenerate roof evidence")
            err = abs(z - a @ c)
            mask = (~hold) & (err < max(.12, 3 * np.median(err[~hold])))
        return float(np.median(err[~hold])), c, err

    score, c, err = solve(ones[:, None])
    model, pitch, ridge = "flat", 0., None
    plane, coeff, residual = solve(np.column_stack((ones, xy)))
    if plane + .015 < score and np.linalg.norm(coeff[1:]) <= .16:
        score, c, err = plane, coeff, residual
        model, pitch = "shed", float(np.linalg.norm(c[1:]))
    if score > .075:
        for j in range(2):
            width = np.ptp(corners[:, j])
            for offset in np.linspace(-.12 * width, .12 * width, 13):
                dist = xy[:, j] - offset
                loss, coeff, residual = solve(np.column_stack((ones, abs(dist))))
                if loss + (.05 if ridge is None else 0) < score and .17 <= -coeff[1] <= 1:
                    score, c, err = loss, coeff, residual
                    model, pitch, ridge = "gable", float(-c[1]), (j, offset)
    median, p90 = np.percentile(err[hold], [50, 90])
    good = err < .25
    if median > .16 or p90 > .55 or good.mean() < .78:
        raise ValueError("unsupported roof profile or excessive residuals")
    if np.any(np.ptp(xy[good], axis=0) < .65 * np.ptp(corners, axis=0)):
        raise ValueError("inadequate roof coverage")
    if ridge is not None:
        j, offset = ridge
        if min(np.count_nonzero(good & (sign * (xy[:, j] - offset) > 0)) for sign in [-1, 1]) < .2 * len(z):
            raise ValueError("insufficient evidence on both roof slopes")
    metrics = dict(returns=len(z), holdout=int(hold.sum()), median_m=float(median), p90_m=float(p90),
                   inliers=int(good.sum()), coefficients=c.tolist(),
                   ridge_axis=None if ridge is None else j, ridge_offset_m=None if ridge is None else float(offset))

    def lift(p):
        local = (p - v.mean(axis=0)) @ frame.T
        h = c[0]
        if model == "shed":
            h += local @ c[1:]
        if ridge is not None:
            h += c[1] * abs(local[j] - offset)
        return [*p.tolist(), float(h)]

    eaves = []
    for i, p in enumerate(v):
        n = (i + 1) % 4
        edge = [lift(p)]
        if ridge is not None:
            a, b = corners[[i, n], j] - offset
            if a * b < 0:
                edge.append(lift(p + (v[n] - p) * a / (a - b)))
        eaves.append(edge + [lift(v[n])])
    if ridge is None:
        a, b, d, e = map(lift, v)
        roof = [[a, b, d], [a, d, e]]
    else:
        if len(eaves[j]) != 3 or len(eaves[j + 2]) != 3:
            raise ValueError("ridge does not span opposite walls")
        a, l, b = eaves[j]
        d, r, e = eaves[j + 2]
        roof = [[a, l, r], [a, r, e], [l, b, d], [l, d, r]]
    return dict(model=model, pitch=pitch, lidar=metrics, eaves=eaves, roof=roof)


def fit(id: str):
    """Estimate a simple roof. Ground uses the seed's nominal 30 cm foundation allowance."""
    if id not in info:
        raise ValueError("unknown building")
    meta = info[id]
    if meta["reason"]:
        raise ValueError(meta["reason"])
    poly = _buildings[id]
    v = np.asarray(poly.exterior.coords)[:-1]
    ground = meta["ground"]
    result = _model(v, _samples(poly, ground))
    heights = np.asarray(result["roof"])[:, :, 2]
    if heights.min() < ground + 2.5 or abs(heights.max() - meta["seed_top"]) > 3:
        raise ValueError("low eaves or inconsistent seed height")
    return dict(id=id, footprint=v.tolist(), ground=ground, **result)
