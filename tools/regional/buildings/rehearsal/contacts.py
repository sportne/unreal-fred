"""M9 approach and ground checks in the original survey frame, in metres.

These offline tests check support and clear widths. Actual collision and
movement still need the assembled world and a packaged walker.
"""

from itertools import pairwise

from automatic import survey
from manhattan.sites import np, require, sh
from wolfe import geometry as wolfe

MAX_SLOPE = np.tan(np.radians(44.765))  # BP_MarketWalker


class ShortJoin(ValueError):
    """The bottom step leaves too little room for a paved sidewalk joint."""


def surfaces(site):
    bounds = [site["stations"][0], site["grade_mm"][0][0],
              site["stations"][-1], site["grade_mm"][-1][0]]
    layers = survey._layers(dict(site, tiles=[]), bounds)
    require("ground" in layers, "Missing R3 terrain")
    return layers


def strip(joint, end, ground, station, spacing=0.5):
    """Keep the Wolfe 8 mm buried return, 14 mm lift and 60 mm skirt.

    When the half-metre spacing cuts into a grade change right at the
    sidewalk, sample 12 cm or 6 cm from the joint before blending inland.
    """
    count = int(np.ceil((end - joint[:, 1].min()) / spacing))
    ys = np.linspace(joint[:, 1], end, count + 1)[1:]
    if station and (ys[0] - joint[:, 1]).min() > station + 0.02:
        ys = np.vstack([joint[:, 1] + station, ys])
    xy = np.column_stack((np.tile(joint[:, 0], len(ys)), ys.ravel()))
    z = survey._heights(ground, xy) + 0.014
    require(np.isfinite(z).all(), "Missing ground under path")
    run = np.column_stack((xy, z)).reshape(len(ys), len(joint), 3)
    buried = joint - [0, 0.008, 0.0015]
    top, skirt = [], []
    edges = list(pairwise(buried))
    for front, rear in pairwise([buried, joint, *run]):
        for (a, b), (d, c) in zip(pairwise(front), pairwise(rear), strict=True):
            top.extend([(a, b, c), (a, c, d)])
        edges.extend([(front[-1], rear[-1]), (rear[0], front[0])])
    low = np.array([0, 0, 0.06])
    for a, b in edges:
        skirt.extend([(a - low, b - low, b), (a - low, b, a)])
    return np.array(top), np.array(skirt)


def apron(site, pad, patch, slab, ground, *, inset=0):
    left, nominal, right, back = patch
    start = sum(site["walk"]) / 2
    end = pad["toe"][1] + 0.01
    require(start < end <= back, "Path misses stair")
    left, right = left + inset, right - inset
    joint = wolfe.sidewalk_edge(slab, left, start, right, end)
    # A path margin can catch the side of a slab by a fraction of a
    # millimetre. Reclip both sides evenly, leaving the door axis fixed.
    if min(np.diff(joint[:, 0])[[0, -1]]) < 0.001:
        inset += 0.005
        left, right = left + 0.005, right - 0.005
        joint = wolfe.sidewalk_edge(slab, left, start, right, end)
    if not end - joint[:, 1].max() > 0.07:
        raise ShortJoin("No clear join between sidewalk and stair nosing")
    xs = np.linspace(left, right, 101)
    boundary = np.interp(xs, joint[:, 0], joint[:, 1])
    seam = np.interp(xs, joint[:, 0], joint[:, 2])
    width = np.column_stack((xs, boundary))
    sidewalk = survey._heights(slab, width - [0, 1e-6])
    require(abs(seam - sidewalk).max() < 0.0001, "Uneven sidewalk joint")
    cover = survey._heights(slab, width - [0, 0.008]) - (seam - 0.0015)
    require(cover.min() > 0, "Exposed path end at sidewalk")
    probes = [(x, y) for x, y0 in width for y in np.linspace(y0 + 0.001, end, 101)]
    grade = survey._heights(ground, probes)
    for station, spacing in ((0, 0.5), (0.12, 0.5), (0.12, 0.25), (0.06, 0.25)):
        if spacing < 0.5 and station == 0.12:
            # A ridge inland can cut through a broad triangle even when the
            # slab is flush. Retain every slab break and fit smaller panels.
            spans = [np.linspace(a, b, int(np.ceil((b[0] - a[0]) / 0.5)), endpoint=False)
                     for a, b in pairwise(joint)]
            joint = np.vstack([*spans, joint[-1]])
            # On long approaches keep the original stations and add probes
            # between them so a short dip cannot hide in a wide interval.
            count = 100 * int(np.ceil(end - boundary.min()))
            if count > 100:
                probes = [(x, y) for x, y0 in width for y in np.linspace(y0 + 0.001, end, count + 1)]
                grade = survey._heights(ground, probes)
        top, skirt = strip(joint, end, ground, station, spacing)
        lift = survey._heights(top, probes) - grade
        if lift.min() > 0 and lift.max() < 0.035:
            break
    else:
        raise ValueError("Check path against grade")
    normals = np.cross(top[:, 1] - top[:, 0], top[:, 2] - top[:, 0])
    slope = np.linalg.norm(normals[:, :2], axis=1) / normals[:, 2]
    lip = 2 * (len(joint) - 1)
    # The margin can wrap around a sidewalk corner. Only retry a steep
    # buried return, keeping the door axis and both 42 cm lanes on concrete.
    if inset < 0.1 and right - left >= 1.15 and np.any(slope[:lip] > MAX_SLOPE):
        return apron(site, pad, patch, slab, ground, inset=0.1)
    require(np.all((slope >= 0) & (slope <= MAX_SLOPE)), "Unwalkable path slope")
    rise = pad["first"] - survey._heights(top, [(x, end - 0.01) for x in xs])
    require(rise.min() > 0 and rise.max() <= 0.22, "Check step above path")
    uv = skirt[:, :, [1, 2]]
    uv[:lip] = skirt[:lip, :, [0, 2]]
    report = dict(
        door=pad["door"], joint=joint.tolist(), overlap_mm=8, inset_each_side_mm=inset * 1000,
        extra_station=bool(station), min_embed_mm=round(float(cover.min()) * 1000, 3),
        nominal_overlap_mm=np.round((np.array([boundary.min(), boundary.max()]) - nominal) * 1000, 2).tolist(),
        lift_mm=np.round([lift.min() * 1000, lift.max() * 1000], 3).tolist(),
        rise_m=np.round([rise.min(), rise.max()], 4).tolist(), probes=len(probes), walk_hits=len(sidewalk),
        steepest_deg=round(float(np.degrees(np.arctan(slope.max()))), 3),
    )
    if spacing < 0.5:
        report["refined_spacing_m"] = spacing
    if station == 0.06:
        report["first_station_m"] = station
    return [("cast", top, top[:, :, :2]), ("cast", skirt, uv)], report


def paving(model, layers):
    """Start the slab search at mid-walk, not M8's straightened inside edge."""
    site = model["site"]
    walks, checks = [], []
    for patch in site["surround"].get("paving", []):
        require(site["walk_material"] in layers, "Missing measured sidewalk")
        candidates = [p for p in model["design"]["landings"]
                      if p["yaw"] == 0 and patch[0] < p["toe"][0] < patch[2]]
        require(len(candidates) == 1, "Ambiguous path destination")
        pieces, report = apron(site, candidates[0], patch, layers[site["walk_material"]],
                               np.concatenate(list(layers.values())))
        walks.extend(pieces)
        checks.append(report)
    return walks, checks


def feet(model, layers, kit):
    # M8 can move the sill below its nominal datum. The next stack of
    # panels may also have z<0, but only the course at the base touches grade.
    base = model["site"]["foundation"]
    bottom = [p for p in model["economy"]
              if p["mesh"] != "wall_unit" or abs(p["loc"][2] - base) < 1e-6]
    require(any(p["mesh"] == "wall_unit" for p in bottom), "Missing base walls")
    return wolfe.foundation(dict(model, economy=bottom), layers, kit)


def openings(model, ground, rows):
    """Check the actual projecting sill corners, including exposed side windows."""
    spots, levels, keys = [], [], []
    for win in model["design"]["windows"]:
        part = rows[win["id"]]
        faces = model["definitions"][part["mesh"]]
        points = np.concatenate([np.asarray(v) for _, v, _ in faces])
        xyz = (points * part["scale"]) @ wolfe.axes(part) + part["loc"]
        low = xyz[:, 2].min()
        corners = np.unique(xyz[xyz[:, 2] == low, :2], axis=0)
        spots.extend(corners)
        levels.extend([low] * len(corners))
        keys.extend([win["id"]] * len(corners))
    if not spots:
        return {"windows": 0}
    clearance = levels - survey._heights(ground, spots)
    worst = keys[clearance.argmin()]
    require(np.isfinite(clearance).all() and clearance.min() > 0,
            f"Window foot meets terrain at {worst}, clearance {clearance.min():.3f} m")
    return {"windows": len(model["design"]["windows"]), "corners": len(spots),
            "min_cover_above_grade_m": round(float(clearance.min()), 4), "lowest": worst}


def steps(door, pad, rows, grade, walk):
    """Measure every solid stair course. Compare the first riser to the actual path."""
    key, n = door["id"], pad["steps"]
    right, inward = wolfe.axes(door)[:2, :2]
    toe = np.array(pad["toe"])
    width = pad["extent"]
    edges = toe + np.outer(np.linspace(-width / 2, width / 2, 25), right)
    high = survey._heights(grade, edges)
    if walk is not None:
        high = np.maximum(high, survey._heights(walk, edges))
    require(np.isfinite(high).all(), "Missing ground at " + key)
    rises = []
    for i in reversed(range(n)):
        name = key + "/steps/" + ("landing" if i == 0 else f"step/{i}")
        part = rows[name]
        require(part["mesh"] == "molding" and part["solid"] and part["yaw"] == pad["yaw"],
                "Invalid stair solid " + name)
        extent, length, height = part["scale"]
        top = part["loc"][2] + height
        front = part["loc"][:2] + right * extent / 2
        tread = door["landing"].get("tread", 0.32)
        center = door["loc"][:2] - inward * (pad["depth"] + i * tread)
        expected = door["loc"][2] - 0.012 - i * pad["step"]
        require(abs(top - expected) < 2e-6 and abs(extent - width) < 2e-6
                and abs(length - (tread if i else pad["depth"])) < 2e-6
                and np.linalg.norm(front - center) < 2e-6
                and (i != n - 1 or np.linalg.norm(front - toe) < 2e-6),
                "Shifted or missing tread " + name)
        lo, hi = float((top - high).min()), float((top - high).max())
        require(0 < lo and hi <= 0.22, f"Riser at {name} is {lo:.3f} to {hi:.3f} m")
        rises.append([round(lo, 4), round(hi, 4)])
        high = np.full(len(high), top)
    return rises


def approach(model, door, pad, ground, path, traffic=None):
    """Follow center, capsule lanes and outer margins from the start to the toe."""
    site = model["site"]
    right, inward = wolfe.axes(door)[:2, :2]
    toe = np.array(pad["toe"])
    start = toe[1] - sum(site["walk"]) / 2 if path is not None else 1.0
    # A nominal yard can end directly at a road. Keep the capsule and
    # both offset lanes off the curb, even when a stair faces sideways.
    if traffic is not None and not traffic.is_empty:
        run = sh.LineString([toe, toe - start * inward])
        obstruction = run.intersection(traffic.buffer(0.43))
        if not obstruction.is_empty:
            require(path is None, "Paving enters a curb, gutter or road")
            start = float(sh.Point(toe).distance(obstruction)) - 0.005
            require(start >= 0.45, "No clear yard start before the curb")
    require(start > 0.06, "Insufficient room in front of stair")
    line = sh.LineString([toe, toe - start * inward])
    claimed = model["decisions"].get("porch_id")
    for other in site["auxiliary"] + site["neighbors"]:
        if other["id"] == claimed or not other.get("has_owner", True):
            continue
        if sh.Polygon(other["footprint"]).distance(line) < 0.42:
            raise ValueError("Approach enters neighboring owner " + other["id"])
    offsets = np.array([-0.42, -0.08, 0.0, 0.08, 0.42])
    stations = np.linspace(0.06, start, max(2, int(np.ceil(start / 0.05)) + 1))
    xy = toe + offsets[:, None, None] * right - stations[None, :, None] * inward
    probes = xy.reshape(-1, 2)
    z = survey._heights(ground, probes)
    if path is not None:
        z = np.maximum(z, survey._heights(path, probes))
    require(np.isfinite(z).all(), "Missing support along the approach")
    lanes = z.reshape(len(offsets), -1)
    rise = pad["first"] - lanes[:, 0]
    change = float(abs(np.diff(lanes, axis=1)).max())
    require(change <= 0.45 and rise.min() > 0 and rise.max() <= 0.45,
            f"Unsupported grade or buried stair on {door['id']}")
    require(change / (stations[1] - stations[0]) <= MAX_SLOPE,
            f"Review abrupt change in grade on {door['id']}")
    return {"surface": "walk" if path is not None else "yard", "length_m": round(float(start), 4),
            "samples": len(z), "start_elevation_m": round(float(lanes[2, -1]), 4),
            "max_change_m": round(change, 4)}


def check(model, kit, layers):
    rows = {p["id"]: p for p in model["economy"]}
    design = model["design"]
    doors = {d["id"]: d for d in design["doors"]}
    pads = {p["door"]: p for p in design["landings"]}
    require(len(rows) == len(model["economy"]) and doors.keys() == pads.keys()
            and len(doors) == len(design["doors"]) == len(design["landings"]) > 0,
            "Duplicate placement or missing landing")
    ground = np.concatenate(list(layers.values()))
    traffic = sh.union_all([
        sh.union_all(sh.polygons(tri[:, :, :2]))
        for name, tri in layers.items() if name in {"Curb", "Gutter", "Asphalt"}
    ])
    walks, reports = paving(model, layers)
    paths = {r["door"]: walks[2 * i][1] for i, r in enumerate(reports)}
    require(len(paths) == len(reports) and paths.keys() <= doors.keys(), "Unmatched approach")
    stairs = {}
    for key, door in doors.items():
        path = paths.get(key)
        rises = steps(door, pads[key], rows, ground, path)
        run = approach(model, door, pads[key], ground, path, traffic)
        stairs[key] = dict(run, rises_m=rises)
    return walks, {"paths": reports, "stairs": stairs, "foundation": feet(model, layers, kit),
                   "openings": openings(model, ground, rows),
                   "path_triangles": sum(len(t) for _, t, _ in walks)}
