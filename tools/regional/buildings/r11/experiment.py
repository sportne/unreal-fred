"""Offline R11 modular fit experiment. Run this file from the project root."""

import json
import math
from functools import lru_cache
from hashlib import sha256
from time import perf_counter

from inventory import BASE, ROLLOUT, ROOT, read, require
from roof_check import AMELIA, CAROLINE, returns

# isort: split
# The preceding import locates the project-local R9 dependencies.
import numpy as np
import shapely as sh
from shapely.geometry import shape

OUT = ROLLOUT / "R11/auto"
CONTROL = {AMELIA: "mist", CAROLINE: "burgundy"}


def write(name, value):
    OUT.mkdir(exist_ok=True, parents=True)
    (OUT / name).write_text(json.dumps(value, allow_nan=False, separators=(",", ":")))


def sample(extended=False):
    pins = json.loads((ROOT / "Art/World/R3a/evidence.json").read_bytes())["pins"]
    queue = json.loads((OUT.parent / "queue/private.json").read_bytes())
    r9 = {s["id"] for s in json.loads((ROLLOUT / "R9/sites/sites.json").read_bytes())}
    require(len(r9) == 238, "R9 experiment list changed")
    eligible = [
        k
        for k, v in queue.items()
        if k not in r9
        and k not in CONTROL
        and v["reason"] == "non-rectangular footprint"
        and 45 <= v["area_m2"] <= 250
    ]
    require(len(eligible) == 697, "R11 pool changed")
    ids = [*CONTROL, *sorted(eligible, key=lambda k: (math.hypot(*queue[k]["center"]), k))[:24]]
    raw = read(BASE + "plan.json", pins)["buildings"]
    plans = {p["id"]: p for p in raw}
    if extended:

        def rank(key):
            return math.dist(queue[key]["center"], (-650, 600)), key

        outside = [k for k in eligible if k not in ids and queue[k]["zone"] == "playable"]
        simple = [
            k
            for k, v in queue.items()
            if v["status"] == "selected" and k not in r9 and len(plans[k].get("footprint", [])) == 4
        ]
        ids += sorted(outside, key=rank)[:24] + sorted(simple, key=rank)[:4]
        require(len(set(ids)) == 54, "Follow-up groups changed")
        require(all(plans[k]["context"]["tile"] == "T_C320" for k in ids[26:]), "Study area changed")
    return sample_sites(plans, ids, pins)


DEFAULT_RADIUS = 12.0
MAX_RADIUS = 20.0


def neighbor_radius(value):
    require(
        type(value) in (int, float) and DEFAULT_RADIUS <= value <= MAX_RADIUS,
        "unsupported neighbor radius",
    )
    return float(value)


def sample_sites(plans, ids, pins, *, radius=DEFAULT_RADIUS):
    radius = neighbor_radius(radius)
    selected = {k: plans[k] for k in ids}
    sites = sh.total_bounds([sh.Polygon(v["footprint"]) for v in selected.values()])
    bounds = sh.box(*sites).buffer(radius + 3)
    outlines = {}
    for p in plans.values():
        if "footprint" in p:
            poly = sh.Polygon(p["footprint"])
        else:
            poly = sh.MultiPoint(np.asarray(p["seed_triangles"])[:, :, :2].reshape(-1, 2)).convex_hull
        if bounds.intersects(poly):
            outlines[p["id"]] = poly
    # Regional02 omits some earlier authored sites. Keep their mapped outlines
    # as conservative clearance checks, even though their current mesh can differ.
    refs = read("Saved/phase4c/references/inventory/buildings.json", pins)
    for u in refs["units"]:
        if u["kind"] == "building" and u["source_feature"] not in plans and u.get("footprint_local"):
            outlines[u["source_feature"]] = sh.make_valid(sh.Polygon(u["footprint_local"]))
    points = returns(selected)
    result = {}
    for k, p in selected.items():
        poly = outlines[k]
        near = [q for key, q in outlines.items() if key != k and sh.dwithin(poly, q, radius)]
        hits = points[sh.contains_xy(poly, points[:, 0], points[:, 1]), :3]
        if k in CONTROL:
            p = dict(p, siding=CONTROL[k])
        result[k] = {
            "plan": p,
            "xyz": hits.tolist(),
            "neighbors": sh.geometry.mapping(sh.union_all(near)),
        }
        # Keep historical 12 m records byte-compatible. Only wider queries
        # authorize any extra reach in the frontage checks.
        if radius > DEFAULT_RADIUS:
            result[k]["neighbor_radius_m"] = radius
    return result


@lru_cache(maxsize=1)
def terrain():
    index = json.loads((ROLLOUT / "R3/grade/index.json").read_bytes())
    parts = []
    for tile in ("C1", "C2", "C320"):
        rec = index[f"SM_WP_{tile}_terrain_block"]["xyz"]
        path = ROOT / rec["path"]
        require(sha256(path.read_bytes()).hexdigest() == rec["sha256"], "Terrain changed")
        parts.append(np.load(path))
    tri = np.concatenate(parts)
    return tri, sh.STRtree(sh.polygons(tri[:, :, :2]))


def grade(world_coords):
    pts = np.asarray(world_coords, dtype=float).reshape(-1, 2)
    if not len(pts):
        return []
    tri, tree = terrain()
    i, j = tree.query(sh.points(pts), predicate="intersects")
    t = tri[j]
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    ok = abs(n[:, 2]) > 1e-10
    n, i, t = n[ok], i[ok], t[ok]
    z = t[:, 0, 2] - (n[:, :2] * (pts[i] - t[:, 0, :2])).sum(1) / n[:, 2]
    low = np.full(len(pts), np.inf)
    high = np.full(len(pts), -np.inf)
    np.minimum.at(low, i, z)
    np.maximum.at(high, i, z)
    require(np.isfinite(low).all(), "terrain gap")
    require((high - low).max() <= 0.002, "ambiguous terrain")
    return low.tolist()


def local_site(record):
    plan = record["plan"]
    ring = np.asarray(plan["footprint"])
    i = plan["front"]
    origin = ring[i]
    x = ring[(i + 1) % len(ring)] - origin
    x /= np.linalg.norm(x)
    axes = np.array([x, [-x[1], x[0]]])

    def local_grade(pts):
        return grade(np.asarray(pts).reshape(-1, 2) @ axes + origin)

    return local_grade, sh.transform(shape(record["neighbors"]), lambda xy: (xy - origin) @ axes.T)


def residuals(record, variants):
    """Compare the top skin of the actual kit on common 3DEP samples."""
    from inspect_fit import ROOFS, axes, stock

    plan = record["plan"]
    points = np.asarray(record["xyz"])
    core = sh.Polygon(plan["footprint"]).buffer(-0.35)
    pts = points[sh.contains_xy(core, *points[:, :2].T) & (points[:, 2] > plan["ground"] + 2.2)]
    heights = {}
    if plan["model"] == "flat":
        heights["flat"] = np.full(len(pts), plan["context"]["seed_top"])
    for name, rows in variants.items():
        z = np.full(len(pts), -np.inf)
        for row in rows:
            # Include porch roofs here, but never as proof the enclosed rooms are covered.
            if row["mesh"] not in ROOFS | {"r9_porch_roof"} and not row["id"].endswith("/cap"):
                continue
            triangles = (stock()[row["mesh"]] * row["scale"]) @ axes(row) + row["loc"]
            for a, b, c in triangles:
                uv = np.stack([b - a, c - a])
                if abs(np.linalg.det(uv[:, :2])) < 1e-9:
                    continue
                weights = (pts[:, :2] - a[:2]) @ np.linalg.inv(uv[:, :2])
                inside = (weights.min(1) >= -1e-7) & (weights.sum(1) <= 1 + 1e-7)
                z[inside] = np.maximum(z[inside], a[2] + weights[inside] @ uv[:, 2])
        heights[name] = z
    use = np.isfinite(list(heights.values())).all(0)
    return {k: abs(h[use] - pts[use, 2]) for k, h in heights.items()}, len(pts)


def roof_error(record, variants):
    errors, total = residuals(record, variants)
    return dict(
        samples=len(errors["auto"]),
        total=total,
        **{k: round(float(np.median(v)), 3) for k, v in errors.items() if len(v)},
    )


def run(records, *, infer=None, build=None):
    from assembly import assemble
    from inspect_fit import inspect_fit
    from massing import infer as infer_original

    infer = infer or infer_original

    hand = json.loads((OUT.parent / "fit/placements.json").read_bytes())
    reports, placements = {}, []
    for key, record in records.items():
        local_grade, obstacles = local_site(record)
        plan = record["plan"]
        r = reports[key] = {"control": key in CONTROL, "stage": "outline and roof", "issues": []}
        try:
            m = r["mass"] = infer(plan, record["xyz"], obstacles)
            r["stage"] = "assembly"
            if build:
                rows, r["entry"] = build(record, m, local_grade, obstacles)
            else:
                rows, r["entry"] = assemble(plan, m, local_grade, obstacles)
        except ValueError as exc:
            r["issues"].append(str(exc))
            continue
        r["stage"] = "inspection"
        r["checks"] = inspect_fit(rows, shape(record["neighbors"]), grade)
        r["issues"] = r["checks"]["issues"]
        if r["issues"]:
            continue
        variants = {"auto": rows}
        if key in CONTROL:
            variants["hand"] = [p for p in hand if p["site"] == key]
        r["median_error_m"] = roof_error(record, variants)
        r["stage"] = "visual review"
        placements.extend(rows)
    return reports, placements


if __name__ == "__main__":
    if (OUT / "Automatic.blend").exists():
        raise ValueError("Preserve the existing study and its verification inputs")
    start = perf_counter()
    records = sample()
    write("inputs.json", records)
    t = perf_counter()
    reports, placements = run(records)
    end = perf_counter()
    write("results.json", reports)
    write("placements.json", placements)
    write("timing.json", {"inputs_s": t - start, "fitting_s": end - t})
    for key, r in reports.items():
        print(key, r["issues"] or r["median_error_m"], r.get("checks", {}).get("warnings", []))
    print(len(placements), "placements in", round(end - t, 2), "seconds")
