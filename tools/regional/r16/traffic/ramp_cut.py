"""Cut an existing triangle soup along ramp shoulders and preserve its rim."""
from collections import Counter
from hashlib import sha256
import json

from ramp import START, REAR, FLAT, CM, np, sh


def grade(ground, site, local, old, overlay):
    # Along-curb grade comes from the signed gutter and walk, independently
    # at each station. Leave the asphalt, the drain and the back walk fixed.
    s, t = local.T
    weight = np.clip((site.extent - abs(s)) / (site.extent - FLAT), 0, 1)
    active = (t > START + 1.e-8) & (t < REAR - 1.e-8) & (weight > 1.e-8)
    pos = s[active]
    toe, a = ground.probe(site.world(np.column_stack((pos, np.full_like(pos, START)))))
    back, b = ground.probe(site.world(np.column_stack((pos, np.full_like(pos, REAR)))))
    if not (np.isfinite(toe).all() and np.isfinite(back).all()):
        raise ValueError("Missing curb profile")
    target = toe + (back - toe) * (t[active] - START) / (REAR - START)
    if overlay:
        target += .008
    result = old.copy()
    result[active] += weight[active] * (target - old[active])
    return result


def divisions(site, local):
    """Node the entire rectangle, including the shoulder ends at the rim."""
    extent = site.extent
    rect = sh.box(-extent, START, extent, REAR)
    cuts = [rect.exterior] + [sh.LineString([(s, START), (s, REAR)]) for s in (-FLAT, 0, FLAT)]
    if site.dense:
        # Limit deviations between different triangulations of one walk.
        mid = (extent + FLAT) / 2
        cuts += [sh.LineString([(s, START), (s, REAR)]) for s in (-mid, -.43, .43, mid)]
        cuts += [sh.LineString([(-extent, t), (extent, t)]) for t in (.715, 1.02, 1.33)]
    for i, poly in enumerate(sh.polygons(local)):
        if not poly.intersects(rect):
            continue
        if not poly.is_valid or poly.area < 1.e-8:
            raise ValueError("Degenerate source")
        graph = sh.node(sh.MultiLineString([poly.exterior, *cuts]))
        parts = [p for p in sh.get_parts(sh.polygonize(sh.get_parts(graph)))
                 if poly.covers(p.representative_point())]
        split = sh.get_parts(sh.constrained_delaunay_triangles(parts))
        if abs(sh.area(split).sum() - poly.area) > 1.e-8:
            raise ValueError("Incomplete cut")
        xy = sh.get_coordinates(sh.orient_polygons(split)).reshape(-1, 4, 2)[:, :3]
        yield i, xy


def rim(points):
    # Coincident source vertices can have independent UV and normal seams.
    # Compare the topological boundary in actual stored float32 positions.
    edges = Counter()
    for face in points:
        a, b, c = map(tuple, face)
        edges.update([tuple(sorted(edge)) for edge in [(a, b), (b, c), (c, a)]])
    return {k for k, v in edges.items() if v == 1}


def cut(site, ground, spec, tri, overlay):
    origin = np.array(spec["origin_cm"])
    xy = (tri["xyz"][:, :, :2] + origin[:2]) / CM[:2]
    lo, hi = np.array(site.footprint().bounds).reshape(2, 2)
    nearby = ((xy.min(1) <= hi) & (xy.max(1) >= lo)).all(1)
    indices = np.flatnonzero(nearby)
    local = site.local(xy[indices])
    pieces = list(divisions(site, local))
    if not pieces:
        return np.empty(0, "<i4"), tri[:0]
    parent = np.concatenate([np.full(len(p), k) for k, p in pieces])
    coords = np.concatenate([p for _, p in pieces])
    if np.linalg.det([site.along, site.out]) < 0:
        coords = coords[:, ::-1]
    dropped = indices[np.unique(parent)].astype("<i4")
    old = tri[indices[parent]]
    # Solve in the source face, including its original UV seams.
    p = local[parent]
    ab = (coords - p[:, :1]) @ np.linalg.inv(p[:, 1:] - p[:, :1])
    w = np.concatenate([1 - ab.sum(2, keepdims=True), ab], axis=2)
    if w.min() < -.00001:
        raise ValueError("Cut escaped parent")
    out = old.copy()
    xyz = w @ old["xyz"]
    height = (xyz[:, :, 2] + origin[2]) / 100 + 10
    z = grade(ground, site, coords.reshape(-1, 2), height.ravel(), overlay).reshape(height.shape)
    xyz[:, :, 2] += (z - height) * 100
    out["xyz"] = xyz
    out["uv"] = w[:, None] @ old["uv"]
    q = out["xyz"].astype(float)
    normal = np.cross(q[:, 2] - q[:, 0], q[:, 1] - q[:, 0])
    if normal[:, 2].min() <= .002:
        raise ValueError(f"Quantized sliver {normal[:,2].min()}")
    out["normal"] = (normal / np.linalg.norm(normal, axis=1)[:, None])[:, None]
    if not overlay and rim(out["xyz"]) != rim(tri[dropped]["xyz"]):
        raise ValueError("Boundary changed or crack inside cut")
    if overlay:
        # The visible trim deliberately ends at the back of the curb.
        # That rim falls with the curb. Keep its projected extent, including
        # pre-existing joints between independently authored walk meshes.
        before, after = [sh.union_all(sh.polygons(t[:, :, :2].astype(float) / 100))
                         for t in (tri[dropped]["xyz"], out["xyz"])]
        if before.symmetric_difference(after).area > .0002:
            raise ValueError("Walk extent changed")
    return dropped, out


def save(folder, key, spec, drop, faces):
    folder.mkdir(exist_ok=True, parents=True)
    added, deleted = faces.tobytes(), drop.astype("<i4").tobytes()
    receipt = dict(spec, input_count=spec["count"], input_sha256=spec["sha256"],
                   count=len(faces), sha256=sha256(added).hexdigest(),
                   drop_count=len(drop), drop_sha256=sha256(deleted).hexdigest())
    (folder / (key + ".bin")).write_bytes(added)
    (folder / (key + ".drop")).write_bytes(deleted)
    (folder / (key + ".json")).write_text(json.dumps(receipt, indent=2))
