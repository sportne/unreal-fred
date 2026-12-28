"""Fit the threshold, landing, stair and optional walk to a street-local house.

All dimensions are metres. Both detail settings share the same walking surfaces,
cover planes and post centres. Grade here is a sampled estimate, not collision.
"""

import math
from itertools import pairwise

from storefronts import form
from storefronts.form import require

if __package__:
    from . import house_sites as sites
    from . import porch_parts as parts
else:
    import house_sites as sites
    import porch_parts as parts


LANDING = -0.03


def _xs(a, b):
    return sorted({a, b, (a + b) / 2, *(x for x in sites.STATIONS if a < x < b)})


def _ys(site, a, b):
    return [a, *(r[0] for r in site["grade_mm"] if a < r[0] < b), b]


def _base(f, name, edges, top):
    """Continuous coursing across all the stepped walls and exposed deck edges."""
    finish = f.mat.get("foundation", "brick")
    bottom = min(min(r[1:]) for r in f.site["grade_mm"]) / 1000 - 0.12
    for i, (a, b) in enumerate(edges):
        tag = f"{name}/{i}"
        run, yaw = math.dist(a, b), form.direction(a, b)
        if finish in ("brick", "limewash"):
            f.panel(tag, a, yaw, 0, run, bottom, top, finish)
        else:
            f.put(
                tag,
                "wall_unit",
                (*a, bottom),
                (run, 1, top - bottom),
                yaw,
                {"cream": finish},
                True,
            )


def _landing(f, tag, outline, exposed, mat):
    """The orthogonal plan can wrap around a projecting room."""
    clearances = []
    for (x, y), (u, v) in form.edges(outline):
        require((x == u) != (y == v), "Use a rectified, nonzero deck edge")
        xs = _xs(min(x, u), max(x, u))
        ys = _ys(f.site, min(y, v), max(y, v))
        clearances.extend(LANDING - sites.grade(f.site, a, b) for a in xs for b in ys)
    # An interior grade station can be higher than the entire perimeter.
    for y, *_ in f.site["grade_mm"]:
        cuts = sorted(
            x for (x, a), (_, b) in form.edges(outline) if min(a, b) <= y < max(a, b)
        )
        for left, right in zip(cuts[::2], cuts[1::2]):
            clearances.extend(
                LANDING - sites.grade(f.site, x, y) for x in _xs(left, right)
            )
    require(min(clearances) > 0.025, f"Buried deck at {tag}")
    z = LANDING - 0.105
    top = [(*p, LANDING) for p in outline]
    if exposed:
        _base(f, tag + "/base", exposed, z)
        cap = parts.loft(top, [(*p, z) for p in outline])
    else:
        # A recessed porch already has foundation walls up to its outside face.
        cap = [parts.face("trim", top)]
    if mat in ("brick", "limewash"):
        cap = parts.metric(cap, (2.16, 1.92))
    parts.place(f, tag + "/deck", cap, mat, solid=True)
    return round(min(clearances), 4)


def _path(site, xs, toe, walk, shift):
    """Track each margin and the centre through grade stations, even on a diagonal."""
    cuts = set(_ys(site, walk, toe))
    if walk < site["walk"][1] < toe:
        cuts.add(site["walk"][1])
    if shift:
        for x in xs:
            for station in sites.STATIONS:
                t = (station - x) / shift
                if 0 < t < 1:
                    cuts.add(toe + t * (walk - toe))
    for y in sorted(cuts):
        offset = shift * (toe - y) / (toe - walk)
        yield [(x + offset, y, sites.grade(site, x + offset, y)) for x in xs]


def _route(site, xs, toe, walk, shift):
    """Keep a steep or unverified connection on hold, including at either margin."""
    start = walk if walk is not None else site["curb_y"]
    require(site["curb_y"] <= start < toe, "Stair extends beyond the approach")
    paths = _path(site, xs, toe, start, shift)
    grade = 0
    for a, b in pairwise(paths):
        for u, v in zip(a, b):
            # On a diagonal the bilinear height varies quadratically within a
            # grid cell. Test both endpoint slopes, not just the average.
            mid = sites.grade(site, (u[0] + v[0]) / 2, (u[1] + v[1]) / 2)
            delta = abs(v[2] - u[2]) + 4 * abs(mid - (u[2] + v[2]) / 2)
            grade = max(grade, delta / math.dist(u[:2], v[:2]))
    gap = any(xs[0] + shift <= r and xs[-1] + shift >= l for l, r in site["walk_gaps"])
    paved = (
        walk is not None
        and site["walk"][0] <= walk <= site["walk"][1]
        and not gap
        and grade <= 0.14
        and toe - start > 0.06
    )
    return grade, paved


def _flight(site, x, width, front, tread, walk, target, side=None):
    """Search integer riser counts. The toe moves with the count on a slope."""
    require(0.95 <= width <= 3.2 and 0.24 <= tread <= 0.43, "Stair dimensions")
    l, r = x - width / 2, x + width / 2
    if side:
        # A local frame centred on the end door, looking in from the yard.
        wall, center, sign = side
        cross = [sign * (y - center) for y, *_ in site["grade_mm"]]
        along = [sign * (wall - s) for s in sites.STATIONS]

        def grade_at(u, v):
            return sites.grade(site, wall - sign * v, center + sign * u)
    else:
        cross, along = sites.STATIONS, [row[0] for row in site["grade_mm"]]

        def grade_at(u, v):
            return sites.grade(site, u, v)

    xs = sorted({l, x, r, *(v for v in cross if l < v < r)})
    shift = target - x
    options = []
    for count in range(1, 14):
        toe = front - (count - 1) * tread
        if not side and (
            toe <= site["curb_y"] + 0.1 or (walk is not None and toe <= walk)
        ):
            break
        grade, pave = (None, False) if side else _route(site, xs, toe, walk, shift)
        drops = [LANDING - grade_at(q, toe) - (0.018 if pave else 0) for q in xs]
        rise = (min(drops) + max(drops)) / (2 * count)
        if count > 1:
            # On crossfall share a few extra millimetres among the level treads
            # instead of overstepping at the low corner of the first riser.
            rise = max(rise, (max(drops) - 0.177) / (count - 1))
        toes = [d - (count - 1) * rise for d in drops]
        if not (0.045 <= min(toes) and max(toes) <= 0.180001 and rise <= 0.18):
            continue
        steps = []
        for i in range(1, count):
            near, back = front - i * tread, front - (i - 1) * tread
            z = LANDING - rise * i
            ys = [near, *(v for v in along if near < v < back), back]
            if any(grade_at(u, v) >= z - 0.025 for u in xs for v in ys):
                break
            steps.append({"front": near, "back": back, "z": z})
        else:
            options.append(
                (
                    abs(rise - 0.16),
                    {
                        "left": xs[0],
                        "right": xs[-1],
                        "front": front,
                        "toe_y": toe,
                        "steps": steps,
                        "risers": count,
                        "rise": rise,
                        "toe_rises": toes,
                        "max_grade": grade,
                        "walk_y": walk if pave else None,
                        "walk_x": target if pave else None,
                        "stair_x": x,
                    },
                )
            )
    require(options, "No supported stair at this width and local grade")
    return min(options, key=lambda p: p[0])[1]


def _pave(f, run):
    """Conform the walk to every sampled break between stair and sidewalk."""
    if run["walk_y"] is None:
        return
    xs = _xs(run["left"], run["right"])
    path = []
    for row in _path(
        f.site, xs, run["toe_y"], run["walk_y"], run["walk_x"] - run["stair_x"]
    ):
        # Ease down onto the original paving over the short shared strip.
        inner = f.site["walk"][1]
        overlap = max(0.001, inner - run["walk_y"])
        lift = 0.018 - 0.011 * max(0, inner - row[0][1]) / overlap
        path.append([(x, y, z + lift) for x, y, z in row])
    faces = []
    for a, b in pairwise(path):
        for i in range(1, len(xs)):
            pts = [a[i - 1], a[i], b[i], b[i - 1]]
            faces.extend(
                [parts.face("trim", pts[:3]), parts.face("trim", [*pts[2:], pts[0]])]
            )
    # Short skirts close the exposed sides instead of leaving a floating sheet.
    for seq in (path[0], [p[-1] for p in path], [p[0] for p in reversed(path)]):
        for a, b in pairwise(seq):
            faces.append(
                parts.face("trim", [a, (*a[:2], a[2] - 0.06), (*b[:2], b[2] - 0.06), b])
            )
    parts.place(f, "porch/walk", faces, f.mat.get("walk", "stone"), solid=True)


def _stairs(f, run, rail, *, prefix="porch", origin=(0, 0), yaw=0):
    l, r, front = run["left"], run["right"], run["front"]
    bottom = min(min(row[1:]) for row in f.site["grade_mm"]) / 1000 - 0.08
    for i, s in enumerate(run["steps"]):
        y, b, z = s["front"], s["back"], s["z"]
        tag = f"{prefix}/step/{i}"
        mat = f.mat.get("step", "stone")
        mesh = "molding"
        if not f.rich:
            mesh = "porch_plain_tread"
            f.parts[mesh] = parts.TREAD
        f.bar(
            tag,
            mat,
            l,
            r,
            y,
            b,
            bottom,
            z,
            origin=origin,
            yaw=yaw,
            solid=True,
            mesh=mesh,
        )
        if f.rich:
            f.bar(
                tag + "/nosing",
                mat,
                l,
                r,
                y - 0.022,
                y,
                z - 0.043,
                z,
                origin=origin,
                yaw=yaw,
                mesh="sf_bead",
            )
    if rail and run["steps"]:
        for side, x in enumerate((l + 0.067, r - 0.067)):
            tag = f"porch/handrail/{side}"
            mat = f.mat.get("rail", "iron")
            a, b = run["toe_y"] + 0.097, front + 0.097
            dz = run["steps"][-1]["z"] - LANDING
            for j in range(run["risers"]):
                if not f.rich and j not in (0, run["risers"] // 2, run["risers"] - 1):
                    continue
                y = b - j * (b - a) / (run["risers"] - 1)
                z = LANDING - j * run["rise"]
                f.bar(
                    f"{tag}/upright/{j}",
                    mat,
                    x - 0.02,
                    x + 0.02,
                    y - 0.02,
                    y + 0.02,
                    z,
                    z + 0.84,
                )
            for i, h in enumerate((0.82, 0.18) if f.rich else (0.82,)):
                parts.slope(
                    f,
                    f"{tag}/bar/{i}",
                    mat,
                    (x, a, LANDING + h + dz),
                    (x, b, LANDING + h),
                    0.051,
                    0.042,
                )


def _rect(l, r, a, b):
    return [(l, a), (r, a), (r, b), (l, b)]


def _side_cover(f, cfg, beam):
    side = cfg["side"]
    require(side in ("left", "right"), "Unknown side cover")
    start, end = cfg["side_start"], cfg["side_start"] + cfg["reach"]
    d = cfg["return_depth"]
    require(d > 0.75 and end - start > 1.2 and start > 0, "Side cover dimensions")
    left = side == "left"
    x = 0 if left else f.width
    pts = _rect(x - d, x, start, end) if left else _rect(x, x + d, start, end)
    edges = [(a, b) for a, b in form.edges(pts) if not (a[0] == b[0] == x)]
    gap = _landing(f, "porch/side", pts, edges, f.mat.get("deck", "stone"))
    peak = parts.side_cover(
        f, x, start, end, -d if left else d, beam, cfg.get("side_rise", 0.56), LANDING
    )
    out = {"outline": pts, "min_clearance": gap, "peak": peak}
    width = cfg.get("side_stair", 1.10)
    if width:
        sign, center = (-1 if left else 1), cfg.get("side_y", (start + end) / 2)
        require(
            min(center - start, end - center) > width / 2 + 0.38,
            "Side stair hits column",
        )
        run = _flight(
            f.site,
            0,
            width,
            -d,
            cfg.get("side_tread", 0.26),
            None,
            0,
            (x, center, sign),
        )
        _stairs(f, run, False, prefix="porch/side", origin=(x, center), yaw=90 * sign)
        out.update(
            risers=run["risers"],
            toe_rises=run["toe_rises"],
            rise=run["rise"],
            toe=[x - sign * run["toe_y"], center],
            width=width,
        )
    return out


def add(f, cfg):
    """x, width, top describe a door on y=0. An L-shaped cover takes a CCW outline.

    Only specify walk_y for a checked same-side sidewalk. owner is the separately
    mapped part ID, either the wrap or the optional cover beside a hooded house.
    """
    x, w, h, kind = (cfg[k] for k in ("x", "width", "top", "kind"))
    wrap, arch = kind == "wrap", kind == "arch"
    require(kind in ("wrap", "arch", "steps", "hood"), "Unknown porch kind")
    require(w >= 0.75 and h >= 1.9, "Door dimensions")
    _base(f, "foundation", form.edges(f.site["envelope"]), LANDING)
    width = cfg.get("stair", 1.66 if wrap or arch else 1.37)
    center = cfg.get("center", x)
    beam = cfg.get("beam", max(h + 0.18, 2.42))
    require(kind == "steps" or beam >= h + 0.04, "Cover clips door head")
    if wrap:
        pts = cfg["outline"]
        require(len(pts) == 8, "Expected a stepped wrap outline")
        front = pts[2][1]
        exposed = list(pairwise(pts[1:6]))
        l, r = pts[1][0], pts[3][0]
    else:
        depth = cfg.get("depth", {"steps": 0.76, "hood": 0.96, "arch": 0.86}[kind])
        require(0.5 <= depth <= 3, "Landing depth")
        front = -depth
        span = cfg.get("span", 3.08) if arch else max(w + 0.29, width)
        l, r = center - span / 2, center + span / 2
        require(
            0 <= l and r <= f.site.get("frontage", f.width),
            "Landing crosses the frontage",
        )
        pts = _rect(l, r, front, 0)
        exposed = [(a, b) for a, b in form.edges(pts) if not (a[1] == b[1] == 0)]
    stair = cfg.get("stair_x", x)
    require(
        min(x - l, r - x) + 1e-6 >= w / 2
        and min(stair - l, r - stair) + 1e-6 >= width / 2,
        "Stair or door misses landing",
    )
    gap = _landing(f, "porch", pts, exposed, f.mat.get("deck", "stone"))
    run = _flight(
        f.site,
        stair,
        width,
        front,
        cfg.get("tread", 0.31),
        cfg.get("walk_y"),
        cfg.get("walk_x", stair),
    )
    run.update(kind=kind, outline=pts, landing_z=LANDING, min_clearance=gap)
    _pave(f, run)
    _stairs(f, run, cfg.get("handrails", kind != "steps"))
    if wrap:
        run["cover"] = parts.wrap(f, cfg, pts, beam, LANDING, run)
    elif kind != "steps":
        span = cfg.get("span", 3.08 if arch else w + 0.82)
        run["cover"] = parts.gable(f, cfg, center, span, front, beam, LANDING, run)
        if arch and cfg.get("inset_left"):
            end = cfg["inset_end"]
            require(
                l + 0.7 <= end <= x - w / 2 - 0.1,
                "Inset misses the arch or door return",
            )
            inset = _rect(0, end, 0, cfg["inset_left"])
            gap = _landing(f, "porch/inset", inset, [], f.mat.get("deck", "stone"))
            parts.inset(f, cfg, l, LANDING, run["cover"]["posts"][0])
            run["inset"] = {"outline": inset, "min_clearance": gap}
        if kind == "hood" and "side" in cfg:
            run["side"] = _side_cover(f, cfg, cfg.get("side_beam", beam))
    if "owner" in cfg:
        require(wrap or "side" in run, "Separate porch ID without a separate outline")
        run["owner"] = cfg["owner"]
        prefix = f.site["id"] + ("/porch/" if wrap else "/porch/side/")
        for key, row in f.items.items():
            if key.startswith(prefix) and not key.endswith("/walk"):
                row["owner"] = cfg["owner"]
    f.design["approach"] = run
