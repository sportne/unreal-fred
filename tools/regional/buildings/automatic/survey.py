"""Estimate a street-local site for each requested owner, with no fitted controls.

Desktop Python, local R11 dependencies and the pinned regional inputs. Distances
are metres. +X points right from the named street, +Y inward, Z=0 at the
estimated sill. A measured slab is evidence of paving, not a verified route.
"""

import json
import math
import sys
from functools import cache, lru_cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from manhattan.sites import (
    BASE,
    ROLLOUT,
    ROOT,
    load,
    np,
    read,
    require,
    save,
    sh,
    tile_data,
)
from residential.house_sites import STATIONS, local, world
from residential.site_evidence import GRADE_SHA, MESH_SHA, _checked, _describe, _heights
from roof_check import returns
from storefronts.sites import STATIONS as SHOP_STATIONS

SIDES = ("front", "right", "rear", "left")
ERRORS = (ValueError, KeyError, IndexError, TypeError, OSError, sh.errors.GEOSException)


def _outline(plan):
    """Preserve the original first edge. A minimum seed may include courtyards."""
    if plan.get("footprint"):
        poly = sh.Polygon(plan["footprint"], plan.get("holes"))
    else:
        loops = []
        for a, b, c in plan["seed_triangles"]:
            if a[2] != b[2] or a[2] >= c[2]:
                continue
            if not loops or loops[-1][-1] == loops[-1][0]:
                loops.append([a[:2]])
            require(loops[-1][-1] == a[:2], "Broken seed wall chain")
            loops[-1].append(b[:2])
        require(loops and loops[-1][-1] == loops[-1][0], "Open seed outline")
        poly = sh.Polygon(loops[0], loops[1:])
    require(poly.is_valid and poly.exterior.is_ccw and poly.area > 0, "Invalid outline")
    return poly


def _inventory_obstacle(unit, plans, owners):
    """Keep a collapsed part as an exclusion only. Never repair a principal."""
    ring = unit["footprint_local"]
    poly = sh.Polygon(ring)
    key = unit["source_feature"]
    if (
        unit["kind"] == "part"
        and (unit.get("parent") or "").removeprefix("B:") in plans
        and unit.get("addresses") == []
        and unit.get("area_m2") == 0
        and key not in plans
        and key not in owners
        and len(ring) == 4
        and ring[0] == ring[-1]
    ):
        # The inventory rounds XY to centimetres. If two triangle corners
        # coincide, cover both endpoints and their rounding cells, even after
        # the street-frame millimetre rounding (7.1 + 0.71 mm < 10 mm).
        points = list(dict.fromkeys(map(tuple, ring)))
        if len(points) == 2 and np.isfinite(points).all():
            return sh.LineString(points).buffer(0.01, cap_style="square"), True
    return poly, False


@cache
def _sources():
    pins = load(ROOT / "Art/World/R3a/evidence.json")["pins"]
    owners = read("Saved/regional-rollout/R3a/index.json", pins)
    roads = read("Saved/roads6/plan/region.json", pins)["links"]
    plans = {p["id"]: p for p in read(BASE + "plan.json", pins)["buildings"]}
    units = read("Saved/phase4c/references/inventory/buildings.json", pins)["units"]
    # A malformed neighboring seed can still obstruct a door. Keep its original
    # inventory outline as an obstacle even when it cannot itself be assembled.
    polygons, links = {}, {}
    for unit in units:
        if unit["kind"] in ("building", "part"):
            key = unit["source_feature"]
            parent = (unit.get("parent") or "").removeprefix("B:") or None
            exclusion = False
            if unit.get("footprint_local"):
                polygons[key], exclusion = _inventory_obstacle(unit, plans, owners)
            links[key] = (bool(unit.get("addresses")), parent, exclusion)
    for key, plan in plans.items():
        try:
            polygons[key] = _outline(plan)
        except ERRORS:
            pass
    return (
        plans,
        owners,
        roads,
        list(polygons),
        sh.STRtree(list(polygons.values())),
        links,
    )


@cache
def _street(name):
    words = name.lower().replace(".", "").split()
    suffix = {
        "street": "st",
        "avenue": "ave",
        "road": "rd",
        "lane": "ln",
        "boulevard": "blvd",
        "highway": "hwy",
        "drive": "dr",
        "court": "ct",
        "terrace": "ter",
        "place": "pl",
        "circle": "cir",
        "parkway": "pkwy",
    }
    if words:
        words[-1] = suffix.get(words[-1], words[-1])
    return " ".join(words)


def _front(poly, address, roads):
    """The named road wins even if the old door faced a yard or cross street."""
    name = _street(address.split(" ", 1)[1])
    matches = []
    for key, road in roads.items():
        if _street(road["name"]) == name:
            line = sh.LineString(road["xy"])
            matches.append((line.distance(poly.centroid), key, line))
    require(matches, "No centerline for " + name)
    distance, road_id, line = min(matches)
    require(0 < distance <= 100, "No nearby centerline for " + name)
    point = line.interpolate(line.project(poly.centroid))
    outward = np.array(point.coords[0]) - poly.centroid.coords[0]
    outward /= distance
    axis = np.array([-outward[1], outward[0]])
    xy = np.array(poly.exterior.coords[:-1])
    delta = np.roll(xy, -1, axis=0) - xy
    lengths = np.linalg.norm(delta, axis=1)
    along = delta @ axis
    depth = (xy + delta / 2) @ outward
    facing = (along > lengths * 0.72) & (lengths >= 1.5)
    require(facing.any(), "No usable wall facing " + name)
    # Treat modest recesses, bays and the other half of a paired front as one
    # elevation. Favor a substantial left bay to give the kit a stable origin.
    near = np.flatnonzero(facing & (depth >= max(depth[facing]) - 1.8))
    major = near[lengths[near] >= 0.4 * max(lengths[near])]
    edge = int(major[(xy[major] @ axis).argmin()])
    right = delta[edge] / lengths[edge]
    frame = {"origin": [*xy[edge].tolist(), 0.0], "right": right.tolist()}
    x = (xy - xy[edge]) @ right
    span = [round(float(min(x[near])), 3), round(float(max(x[(near + 1) % len(x)])), 3)]
    return int(road_id), edge, frame, span


def _local(site, ring):
    return [[round(v, 3) for v in local(site, [*p, 0])[:2]] for p in ring]


def _free_runs(a, u, length, shadow):
    """Project blocked spans onto the actual wall, keeping partly exposed bays."""
    intervals = []
    for patch in sh.get_parts(shadow):
        if patch.area > 1e-6:
            along = (sh.get_coordinates(patch) - a) @ u
            intervals.append((float(min(along)), float(max(along))))
    end = 0.0
    for lo, hi in sorted(intervals):
        if lo - end >= 1.6:
            yield [round(end, 3), round(lo, 3)]
        end = max(end, hi)
    if length - end >= 1.6:
        yield [round(end, 3), round(length, 3)]


def _walls(site):
    """Measure a finite strip, excluding corner contacts and including other wings."""
    obstacles = [sh.Polygon(site["envelope"], site["holes"])]
    obstacles += [
        sh.Polygon(p["footprint"]) for p in site["neighbors"] + site["auxiliary"]
    ]
    blocked = sh.union_all(obstacles)
    ring = site["envelope"]
    walls = []
    for i, a in enumerate(ring):
        b = ring[(i + 1) % len(ring)]
        length = math.dist(a, b)
        require(length >= 0.001, "Zero-length wall")
        u = (np.array(b) - a) / length
        v = np.array([u[1], -u[0]])
        side = SIDES[round(math.atan2(u[1], u[0]) * 2 / math.pi) % 4]
        inset = min(length / 4, 0.25)
        l, r = a + inset * u, b - inset * u
        line = sh.LineString([l, r])
        strip = sh.Polygon([l + v * 0.001, r + v * 0.001, r + v * 10, l + v * 10])
        hit = blocked.intersection(strip)
        clearance = line.distance(hit) if hit.area > 1e-6 else 10.0
        close = sh.Polygon([l, r, r + v * 1.2, l + v * 1.2])
        runs = list(_free_runs(a, u, length, hit.intersection(close)))
        walls.append(
            {
                "index": i,
                "source_index": (i + site["edge"]) % len(ring),
                "a": a,
                "b": b,
                "length": round(length, 3),
                "side": side,
                "clearance": round(clearance, 3),
                "eligible": bool(runs),
                "clear_runs": runs,
            }
        )
    site.update(walls=walls, clearances={}, eligible_sides=[])
    for side in SIDES:
        longest = max(
            (w for w in walls if w["side"] == side),
            key=lambda w: w["length"],
            default=None,
        )
        site["clearances"][side] = longest["clearance"] if longest else 0.0
        if any(w["eligible"] for w in walls if w["side"] == side):
            site["eligible_sides"].append(side)


@cache
def _indexes():
    return (
        json.loads(_checked(ROLLOUT / "R3/grade/index.json", GRADE_SHA)),
        json.loads(_checked(ROLLOUT / "R2-test/mesh_map.json", MESH_SHA)),
    )


# The pinned R2 handoff catalog has only a road mesh for these areas.
# Their complete terrain is in R3. C313, C314, C315 and C320 also need
# the R2 terrain readback for the curb, gutter and site material slots.
R2_ROAD_ONLY = frozenset(
    "C307 C308 C309 C310 C316 C319 C321 C325 C326 C327".split()
)


@lru_cache(maxsize=6)
def _tile(tile):
    """R3 regional terrain plus R2 curb, paving and road readbacks in ENZ."""
    _, meshes = _indexes()
    layers = {"ground": tile_data(tile)}
    for kind in ("terrain", "road"):
        key = f"SM_WP_{tile}_{kind}_block"
        if kind == "terrain" and tile in R2_ROAD_ONLY and key not in meshes:
            continue
        mesh = meshes[key]
        rec = mesh["readback"]
        data = np.frombuffer(
            _checked(rec["path"], rec["sha256"]),
            dtype=[("slot", "<i4"), ("xyz", "<f4", (3, 3)), ("uv", "<f4", 6)],
        )
        for i, label in enumerate(mesh["labels"]):
            if label != "Terrain":
                xyz = data["xyz"][data["slot"] == i]
                layers[label] = (xyz + mesh["actor_origin_ue_cm"]) / [
                    100,
                    -100,
                    100,
                ] + [0, 0, 10]
    return {k: (v, v[:, :, :2].min(1), v[:, :, :2].max(1)) for k, v in layers.items()}


def _layers(site, bounds):
    x, y, r, t = bounds
    xy = np.array([world(site, (u, v, 0))[:2] for u in (x, r) for v in (y, t)])
    lo, hi = xy.min(0), xy.max(0)
    a, b = site["frame"]["right"]
    layers = {}
    for rec in _indexes()[0].values():
        x0, y0, x1, y1 = rec["xy"]
        if rec["far"] or x0 > hi[0] or x1 < lo[0] or y0 > hi[1] or y1 < lo[1]:
            continue
        tile = rec["area"]
        for key, (tri, mn, mx) in _tile(tile).items():
            keep = (mx[:, 0] >= lo[0]) & (mx[:, 1] >= lo[1])
            keep &= (mn[:, 0] <= hi[0]) & (mn[:, 1] <= hi[1])
            if not keep.any():
                continue
            if tile not in site["tiles"]:
                site["tiles"].append(tile)
            local_tri = tri[keep] - site["frame"]["origin"]
            local_tri[:, :, :2] = local_tri[:, :, :2] @ [[a, -b], [b, a]]
            layers.setdefault(key, []).append(local_tri)
    return {k: np.concatenate(v) for k, v in layers.items()}


def _runs(mask):
    return np.flatnonzero(np.diff(np.r_[False, mask, False])).reshape(-1, 2)


def _walk(site, layers, predicted):
    """Trace the near curb and sidewalk on seven sections across the front."""
    left, right = site["front_span"]
    xs = np.linspace(left, right, 9)[1:-1]
    ys = predicted + np.arange(-100, 201) * 0.02
    probes = [(x, y) for x in xs for y in ys]
    runs = {}
    for name in ("Curb", "SiteSlab", "SiteBrick"):
        hits = []
        if name in layers:
            mask = np.isfinite(_heights(layers[name], probes)).reshape(len(xs), -1)
            for section in mask:
                for i, j in _runs(section):
                    a, b = ys[i] - 0.01, ys[j - 1] + 0.01
                    if name == "Curb" and 0.05 < b - a < 0.5:
                        hits.append((a, b))
                    if name != "Curb" and 0.55 < b - a < 3.2:
                        hits.append((a, b))
        runs[name] = hits
    material = max(("SiteSlab", "SiteBrick"), key=lambda k: len(runs[k]))
    curb = float(np.median(runs["Curb"], axis=0)[0]) if runs["Curb"] else predicted
    if runs[material]:
        outer, inner = np.median(runs[material], axis=0).tolist()
        if not runs["Curb"] or not 0.02 < outer - curb < 0.5:
            curb = outer - 0.18
    else:
        # Carry a nominal strip for the common grade adapter, explicitly gapped
        # throughout. Do not turn missing paving into an inferred sidewalk.
        outer, inner = curb + 0.18, curb + 1.4
    require(curb < 0, "Street edge behind front wall")
    probe = np.arange(site["stations"][0], site["stations"][-1] + 0.01, 0.02)
    clear = np.zeros(len(probe), bool)
    if runs[material]:
        xy = [(x, (outer + inner) / 2) for x in probe]
        clear = np.isfinite(_heights(layers[material], xy))
    gaps = [
        [round(float(probe[i]), 2), round(float(probe[j - 1]), 2)]
        for i, j in _runs(~clear)
    ]
    usable = clear & (probe >= left) & (probe <= right)
    walk = any(j - i >= 60 for i, j in _runs(usable))
    site.update(
        curb_y=round(curb, 3),
        walk=[round(outer, 3), round(inner, 3)],
        walk_material=material,
        walk_gaps=gaps,
        approach="walk" if walk else "yard",
        curb_measured=bool(runs["Curb"]),
        walk_measured=bool(runs[material]),
    )


def _terrain(site, road):
    """Sample the highest supported surface, preserving the adapter's curb break."""
    left, right = site["front_span"]
    center = sum(site["front_span"]) / 2
    line = sh.LineString(_local(site, road["xy"]))
    cross = line.intersection(sh.LineString([(center, 0), (center, -125)]))
    if cross.is_empty:
        # A bend or a segment end can leave the perpendicular just beyond the link.
        pt = sh.Point(center, 0)
        center_y = line.interpolate(line.project(pt)).y
    else:
        center_y = cross.bounds[3]
    curb = center_y + road["width"] / 2
    require(curb < 0, "No road outside front wall")
    x0, y0, x1, y1 = sh.Polygon(site["envelope"]).bounds
    x0, x1 = min(x0, left) - 4, max(x1, right) + 4
    xs = sorted(
        set(STATIONS + SHOP_STATIONS + [-12, -10, 20])
        | {i / 2 for i in range(math.floor(x0 * 2), math.ceil(x1 * 2) + 1)}
    )
    site["stations"] = xs
    layers = _layers(site, [xs[0], min(curb - 13, y0 - 3), xs[-1], y1 + 4])
    require("ground" in layers, "No regional terrain")
    _walk(site, layers, curb)
    outer, inner = site["walk"]
    curb = site["curb_y"]
    ys = [curb - 10, curb - 5, curb - 0.5, outer + 0.2, inner - 0.2, inner]
    ys += [
        i / 2
        for i in range(math.ceil(inner * 2), math.ceil(y1 * 2) + 7)
        if i / 2 > inner + 0.05
    ]
    # Steep cross-falls need headroom at either end of the first landing.
    front = [(x, y) for x in np.linspace(left, right, 15) for y in (-1.1, -0.5, 0)]
    xy = [(x, y) for y in ys for x in xs]
    z = _heights(np.concatenate(list(layers.values())), xy + front)
    require(np.isfinite(z).all(), "Incomplete terrain coverage")
    ground = z[len(xy) :]
    sill = round(float(max(np.median(ground) + 0.35, ground.max() + 0.16)), 3)
    site["frame"]["origin"][2] = sill
    grid = z[: len(xy)].reshape(-1, len(xs)) - sill
    site["grade_mm"] = [
        [round(y, 3), *row]
        for y, row in zip(ys, np.rint(grid * 1000).astype(int).tolist(), strict=True)
    ]
    subset = grid[np.array(ys) >= y0 - 1][
        :, (np.array(xs) >= x0 + 3) & (np.array(xs) <= x1 - 3)
    ]
    site["foundation"] = round(float(min(-0.25, subset.min() - 0.2)), 3)


def _roof(site, poly, cloud, plan):
    """Same flight, classes, 35 cm inset and 2.2 m clearance as R11."""
    x0, y0, x1, y1 = poly.bounds
    x, y, z = cloud[:, :3].T
    pts = cloud[
        (x >= x0) & (x <= x1) & (y >= y0) & (y <= y1) & (z > plan["ground"] + 2.2), :3
    ]
    pts = pts[sh.contains_xy(poly.buffer(-0.35), *pts[:, :2].T)]
    points = np.array([local(site, p) for p in pts.astype(float)])
    site["roof_points"] = points.round(5).tolist()
    if len(points):
        site["lidar"] = _describe(points)
        low, mid, high = site["lidar"]["z10_50_90_m"]
    else:
        site["lidar"] = {"count": 0, "z10_50_90_m": None, "highest_xyz_m": None}
        high = plan["context"]["seed_top"] - site["frame"]["origin"][2]
        low = mid = high * 0.8
    # Estimates for callers without a roof fit. Mixed returns include occluders.
    eave = max(2.65, min(mid, max(low, mid - 1.25)) - 0.12)
    site.update(
        eave=round(eave, 3),
        height=round(max(high, eave), 3),
        floor_count=max(1, min(4, round(eave / 3.05))),
    )


def _one(row, poly, cloud, sources):
    plans, owners, roads, keys, tree, links = sources
    key = row["id"]
    plan = plans[key]
    link, edge, frame, span = _front(poly, row["address"], roads)
    road = roads[str(link)]
    ring = list(poly.exterior.coords[:-1])
    site = {
        "id": key,
        "ref": row["ref"],
        "address": row["address"],
        "frame": frame,
        "edge": edge,
        "tiles": [],
        "road": link,
        "street": road["name"],
        "front_span": span,
        "surround": {"ground": "grass"},
        "deck": 0,
        "neighbors": [],
        "auxiliary": [],
        "owner": owners[key],
    }
    outline = _local(site, ring[edge:] + ring[:edge])
    holes = [_local(site, h.coords[:-1]) for h in poly.interiors]
    require(sh.Polygon(outline, holes).is_valid, "Invalid millimetre outline")
    site.update(envelope=outline, footprint=outline, width=outline[1][0], holes=holes)
    aux = set(row.get("auxiliary_ids", []))
    require(key not in aux, "Owner cannot also be its own auxiliary")
    near = {
        keys[i]: tree.geometries[i]
        for i in tree.query(poly, predicate="dwithin", distance=10)
    }
    for owner in sorted(aux - near.keys()):
        require(owner in keys, "Missing associated outline " + owner)
        near[owner] = tree.geometries[keys.index(owner)]
    for owner in sorted(near.keys() - {key}):
        shape = sh.orient_polygons(near[owner])
        require(shape.is_valid, "Invalid neighboring outline " + owner)
        coords = _local(site, shape.exterior.coords[:-1])
        # Treat missing address records conservatively when inferring porches.
        addressed, parent, exclusion = links.get(owner, (True, None, False))
        part = {
            "id": owner,
            "footprint": coords,
            "overlap_m2": round(shape.intersection(poly).area, 6),
            "addressed": addressed,
            "inventory_parent": parent,
            "linked": parent == key,
            "has_owner": bool(owners.get(owner, {}).get("near")),
        }
        if exclusion:
            require(sh.Polygon(coords).is_valid, "Invalid local exclusion " + owner)
            part["exclusion"] = "Collapsed inventory triangle with 1 cm margin"
        site["auxiliary" if owner in aux else "neighbors"].append(part)
        if owner in aux and not exclusion and shape.dwithin(poly, 0.1):
            for x, y in coords:
                if abs(y) < 0.1:
                    span[0], span[1] = min(span[0], x), max(span[1], x)
    site["frontage"] = round(span[1] - span[0], 3)
    _walls(site)
    _terrain(site, road)
    _roof(site, poly, cloud, plan)
    sill = frame["origin"][2]
    for part in site["neighbors"] + site["auxiliary"]:
        prior = plans.get(part["id"], {}).get("context", {})
        part["eave"] = round(prior.get("seed_top", sill + 3) - sill, 3)
    site["source"] = {
        "data": "VGIN Q4 2026 footprints and Q3 roads, CC0. USGS 3DEP 2022-12-27 and US NAD 2026-09-30, public domain.",
        "grade": "R2 sidewalk and road readbacks, R3 terrain. Straightened curb and estimated sill.",
        "outline": "regional02" if plan.get("footprint") else "seed walls",
        "prior_ground": round(plan["ground"], 3),
        "seed_top": round(plan["context"]["seed_top"], 3),
        "prior_street": (plan.get("access") or {}).get("road"),
    }
    return site


def survey(rows, out=None):
    """Return every requested ID, including an explicit hold on unsupported sites."""
    rows = list(rows)
    require(len({r["id"] for r in rows}) == len(rows), "Duplicate requested owner")
    sources = _sources()
    plans, owners = sources[:2]
    result, outlines = {}, {}
    for row in rows:
        key = row["id"]
        result[key] = {k: row.get(k) for k in ("id", "ref", "address")}
        try:
            require(key in plans, "No regional02 plan for this owner")
            require(
                key in owners and owners[key]["near"], "No regional02 near owner spans"
            )
            outlines[key] = _outline(plans[key])
        except ERRORS as exc:
            result[key]["hold"] = str(exc)
    if outlines:
        cloud = returns(
            {k: {"footprint": p.exterior.coords} for k, p in outlines.items()}
        )
        for row in rows:
            key = row["id"]
            if key in outlines:
                try:
                    result[key] = _one(row, outlines[key], cloud, sources)
                except ERRORS as exc:
                    result[key]["hold"] = str(exc)
    if out is not None:
        save(Path(out) / "sites.json", result)
    return result
