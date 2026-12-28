"""R11E trial. Estimated approaches in local ENZ metres. No asset writes.

Find the first installed sidewalk over the *whole* mouth, including on a
sideways leg. The caller decides whether inferred R4a paving merits a walk.
Only a caller with independent driveway evidence should request a spur.
"""

import math
from functools import lru_cache

import fit
from fit import np, require, sh


@lru_cache(maxsize=1)
def streets():
    """Use the same pinned R2 readbacks as Sidewalks, including both sides of tile seams."""
    catalog = fit.read(
        fit.checked(
            fit.ROLLOUT / "R2-test/mesh_map.json",
            "8706cb3e05c2cfa1c141c83af6eb94da7ece0ec58a466d30ad4cab03cb14b126",
        )
    )
    parts = []
    for tile in ("C1", "C2", "C320"):
        for kind in ("road", "terrain"):
            obj = catalog[f"SM_WP_{tile}_{kind}_block"]
            rec = obj["readback"]
            buf = np.fromfile(
                fit.checked(fit.ROOT / rec["path"], rec["sha256"]),
                dtype=[("slot", "<i4"), ("xyz", "<f4", (3, 3)), ("uv", "<f4", (6,))],
            )
            if kind == "terrain":
                buf = buf[
                    np.isin(
                        buf["slot"],
                        [obj["labels"].index(s) for s in ("Curb", "Gutter")],
                    )
                ]
            xy = (buf["xyz"][:, :, :2] + np.array(obj["actor_origin_ue_cm"])[:2]) / [
                100,
                -100,
            ]
            shapes = sh.polygons(xy)
            parts.extend(shapes[sh.area(shapes) > 1e-9])
    return sh.STRtree(parts)


def left(direction):
    return np.array([-direction[1], direction[0]])


def sidewalk(walks, base, direction, width, reach):
    """Fit three lateral rays. An oblique edge can shorten just one side of the last panel."""
    offsets = np.arange(-1, 2)[:, None] * (width / 2 + 0.065) * left(direction)
    runs = np.array([walks.first(base + off, direction, reach) for off in offsets])
    require(runs.min() >= 0.50, "already close to sidewalk")
    require(np.ptp(runs) < min(0.70, runs.min() * 0.6), "abrupt sidewalk turn")
    end = base + offsets + runs[:, None] * direction
    start = end[1] + 0.60 * direction
    z, finish = walks.sample(np.vstack((end + 0.0001 * direction, start)))
    apron = sh.Polygon([*end, *(end[::-1] + 0.80 * direction)])
    nearby = walks.tree.query(apron, predicate="intersects")
    pavement = sh.union_all(walks.tree.geometries[nearby])
    require(apron.difference(pavement).area < 0.0001, "incomplete sidewalk mouth")
    return end, z[:3], [*start, z[3]], finish, apron


def leg(a, b, length, distance, material):
    """Mitered end sections meet exactly across the whole width of a bend."""
    pos, cuts = fit.stations(length, material)
    t = (pos / length)[:, None, None]
    xy = a + (b - a) * t
    xy[[0, -1]] = a, b
    lanes = np.arange(-1, 2) * np.linalg.norm(xy[:, 2] - xy[:, 1], axis=1)[:, None]
    along = np.broadcast_to((pos + distance)[:, None], lanes.shape)
    return np.dstack((xy, np.zeros_like(lanes), lanes, along)), cuts


def ribbon(origin, u, v, width, via, end, end_z, finish):
    """Keep a square toe against the tread. Follow grade through either leg."""
    half = np.arange(-1, 2)[:, None] * width / 2
    start = origin + u * half
    if via is None:
        length = np.linalg.norm(end[1] - origin)
        grid, cuts = leg(start, end, length, 0, finish)
    else:
        d1, d2 = via - origin, end[1] - via
        first, last = np.linalg.norm(d1), np.linalg.norm(d2)
        require(min(first, last) >= width, "short turn")
        d1, d2 = d1 / first, d2 / last
        require(d1 @ v > 0.95 and d1 @ d2 > -0.05, "turn doubles back")
        corner = via + half * (left(d1) + left(d2)) / (1 + d1 @ d2)
        g1, c1 = leg(start, corner, first, 0, finish)
        g2, c2 = leg(corner, end, last, first, finish)
        grid, cuts = np.vstack((g1[:-1], g2)), np.r_[c1[:-1], c2]
    grid[:-1, :, 2] = np.array(fit.grade(grid[:-1, :, :2])).reshape(-1, 3)
    grid[-1, :, 2] = end_z
    remaining = grid[-1, 1, 4] - grid[:, 1, 4]
    grid[:, :, 2] += (0.016 - 0.003 * cuts - 0.012 * np.maximum(0, 1 - remaining / 0.85))[:, None]
    return grid, cuts


def landing(grid, u, v, material):
    """Substitute a shallow landing for one steep panel, with a clear run-out.

    Keep both existing grades. Raise only the uphill side of a single riser.
    Return None if either side of the proposed step would be too short or tall.
    """
    run = grid[-1, 1, 4]
    if run < 3.0 or (grid[0, 1, 2] - grid[-1, 1, 2]) / run < 0.08:
        return
    front = run - 0.80
    back = front - 1.05
    a, b = grid[0].copy(), grid[0].copy()
    for line, distance in ((a, back), (b, front)):
        line[:, :2] += distance * v
        line[:, 2] = np.array(fit.grade(line[:, :2])) + 0.016
        line[:, 4] = distance
    top = b.copy()
    top[:, 2] = a[:, 2] - 0.012 * (front - back)
    rise = top[:, 2] - b[:, 2]
    if min(rise) < 0.11 or max(rise) > 0.17 or np.ptp(rise) > 0.01:
        return
    if (abs(np.diff(a[:, 2]) / np.diff(a[:, 3])) > 0.03).any():
        return
    # Restore evenly spaced joints on the approach and flare only the last 80 cm.
    first, joints = leg(grid[0, :, :2], a[:, :2], back, 0, material)
    first[:, :, 2] = np.array(fit.grade(first[:, :, :2])).reshape(-1, 3)
    first[:, :, 2] += (0.016 - 0.003 * joints)[:, None]
    width = np.ptp(grid[0, :, 3])
    last, tail = fit.ribbon(
        b[1, :2],
        u,
        v,
        run - front,
        width,
        material,
        grid[-1, :, :2],
        grid[-1, :, 2] - 0.004,
    )
    last[:, :, 4] += front
    last[0] = b
    # Replace the four lip triangles on the upper run with the deck and a true riser.
    faces = fit.triangles(first, joints, material)[:-4]
    faces += fit.triangles(last, tail, material)

    def quad(p, q, r, s, horizontal=None):
        for tri in ((p, q, r), (p, r, s)):
            xyzuv = np.array(tri)
            if horizontal is not None:
                xyzuv[:, 3:] = xyzuv[:, [horizontal, 2]]
            faces.append([material, *xyzuv.ravel().tolist()])

    for j in range(2):
        quad(a[j], top[j], top[j + 1], a[j + 1])
        quad(top[j], b[j], b[j + 1], top[j + 1], 3)
    down = np.array([0, 0, 0.10, 0, 0])
    quad(a[0], a[0] - down, b[0] - down, top[0], 4)
    quad(top[-1], b[-1] - down, a[-1] - down, a[-1], 4)
    return (
        np.vstack((first, top[None], last)),
        int(joints.sum() + tail.sum()),
        faces,
        {
            "steps": 1,
            "riser_m": [float(min(rise)), float(max(rise))],
            "landing_m": round(front - back, 3),
            "step_station_m": front,
        },
    )


def inspect(faces, origin, v, direction, corner, steps):
    """Exact cover at terrain breaks. Resolve slopes in the local axes of each leg."""
    xyz = np.array([f[1:] for f in faces]).reshape(-1, 3, 5)[:, :, :3]
    up = np.cross(xyz[:, 1] - xyz[:, 0], xyz[:, 2] - xyz[:, 0])[:, 2]
    require(up.min() > -1e-9, "reversed path")
    top = xyz[up > 1e-9]
    # Include grooves in the collision check. The packaged walker's limit is 44.765 degrees.
    slopes = fit.planes(top)
    require(
        (np.linalg.norm(slopes, axis=1) < math.tan(math.radians(44.765))).all(),
        "unwalkable path triangle",
    )
    skin = sh.polygons(top[:, :, :2])
    base, tree = fit.terrain()
    i, j = tree.query(skin, predicate="intersects")
    overlap = sh.intersection(skin[i], tree.geometries[j])
    require(abs(sh.area(overlap).sum() - sh.area(skin).sum()) < 0.0001, "unsupported path")
    points, k = sh.get_coordinates(overlap, return_index=True)
    cover = fit.heights(top[i[k]], points) - fit.heights(base[j[k]], points)
    limit = 0.085
    if steps["steps"]:
        # Only the landing has deeper sides. Its ordinary skirts still need to be buried.
        remaining = steps["step_station_m"] - (points - origin) @ v
        lift = np.where(remaining < -1e-6, 0, np.clip(1 - remaining / steps["landing_m"], 0, 1))
        limit = np.minimum(0.19, limit + lift * max(steps["riser_m"]))
    require(
        cover.min() > 0.001 and (cover < limit).all(),
        "ground bleed or exposed underside",
    )
    panel = np.array([f[0] != "joint" for f in faces])[up > 1e-9]
    slopes = slopes[panel]
    along = np.tile(direction, (len(slopes), 1))
    if corner is not None:
        centers = top[panel, :, :2].mean(axis=1)
        along[(centers - corner) @ (v + direction) < 0] = v
    across = along[:, ::-1] * [-1, 1]
    return {
        "cover_mm": [round(float(fn(cover) * 1000), 2) for fn in (min, max)],
        "max_running_pct": round(float(abs((slopes * along).sum(axis=1)).max() * 100), 2),
        "max_cross_pct": round(float(abs((slopes * across).sum(axis=1)).max() * 100), 2),
    }


def approach(
    site,
    step,
    origin,
    u,
    v,
    width,
    material,
    walks,
    context,
    route,
    row,
    direction,
    reach,
    via=None,
    target=None,
    allow_steps=False,
):
    base = origin if via is None else via
    if target is None:
        end, end_z, start, finish, apron = sidewalk(walks, base, direction, width, reach)
        kind = "turn" if via is not None else "straight" if direction @ v > 0.999999 else "diagonal"
    else:
        end = target + np.arange(-1, 2)[:, None] * width / 2 * left(direction)
        end_z, start, finish, apron, kind = (
            fit.grade(end),
            None,
            None,
            sh.Polygon(),
            "spur",
        )
    material = material or finish
    require(material in ("brick", "concrete"), "unsupported material")
    if kind == "straight":
        run = (end[1] - origin) @ v
        grid, cuts = fit.ribbon(origin, u, v, run, width, material, end, end_z)
    else:
        grid, cuts = ribbon(origin, u, v, width, via, end, end_z, material)
        run = grid[-1, 1, 4]
    require(
        all(i * route["pitch_m"] > (end[1] - origin) @ v + 0.80 for i in route["missing"]),
        "missing R11E ground before sidewalk",
    )
    raised = landing(grid, u, v, material) if allow_steps and kind == "straight" else None
    if raised:
        grid, joints, faces, steps = raised
    else:
        joints, faces, steps = (
            int(cuts.sum()),
            fit.triangles(grid, cuts, material),
            {"steps": 0},
        )
    plan = sh.Polygon([*grid[:, 0, :2], grid[-1, 1, :2], *grid[::-1, -1, :2]])
    require(plan.is_valid, "twisted path")
    nearby = walks.tree.query(plan, predicate="intersects")
    require(
        sh.area(sh.intersection(walks.tree.geometries[nearby], plan)).sum() < 0.0001,
        "path crosses paving",
    )
    area = plan.union(apron)
    require(
        not len(streets().query(area, predicate="dwithin", distance=0.01)),
        "road, curb or gutter",
    )
    context.clear(site, step, area)
    rise = row["tread_z_m"] - grid[0, :, 2]
    require(rise.min() > 0.04 and rise.max() <= 0.22, "unsupported first rise")
    first_dir = v if via is None else (via - origin) / np.linalg.norm(via - origin)
    stats = inspect(faces, origin, first_dir, direction, via, steps)
    spine = grid[:, 1, :3].tolist()
    corner = None if via is None else min(spine, key=lambda p: math.dist(p[:2], via))
    hard = context.hard(base, left(direction), direction, np.linalg.norm(end[1] - base), width)
    if via is not None:
        first = np.linalg.norm(via - origin)
        hard += (
            (context.hard(origin, left(first_dir), first_dir, first, width) - hard) * first / run
        )
    return dict(
        row,
        status="fit",
        reason="",
        material=material,
        kind=kind,
        via=corner,
        **steps,
        end=spine[-1],
        toe=spine[0],
        sidewalk=start,
        sidewalk_material=finish,
        hard_fraction=round(float(hard), 3),
        run_m=run,
        joints=joints,
        first_rise_m=[float(rise.min()), float(rise.max())],
        centerline=spine,
        tri=faces,
        slope_pct=round((spine[-1][2] - spine[0][2]) * 100 / run, 2),
        **stats,
    ), plan


def candidates(origin, u, v, limit, width, allow_offset):
    yield v, limit, None
    if not allow_offset:
        return
    # Small oblique joins first. Never project the search past the near road edge.
    for ratio in (0.15, 0.30, 0.45):
        for side in (1, -1):
            direction = (v + side * ratio * u) / math.hypot(1, ratio)
            yield direction, limit / (direction @ v), None
    # Search along the street from a setback near the centre of a typical sidewalk.
    for setback in (1.35, 1.10, 1.60):
        if limit - setback >= width:
            via = origin + (limit - setback) * v
            for side in (1, -1):
                yield side * u, 4.5, via


def solve(
    site,
    rows,
    route,
    walks,
    context,
    *,
    width_m=None,
    material=None,
    allow_offset=True,
    allow_steps=True,
    _spur=None,
):
    """Return (fit-compatible row, footprint), or a diagnostic hold with no geometry."""
    row = {"status": "hold", "road": route.get("road"), "steps": 0}
    try:
        step, origin, u, v = fit.lowest(rows)
        width = min(step["scale"][0], 1.22) if width_m is None else width_m
        require(0.90 <= width <= 1.50, "unsupported walk width")
        row.update(
            normal=v.tolist(),
            width_m=width,
            step=step["id"],
            toe=[*origin, fit.grade([origin])[0]],
            tread_z_m=step["loc"][2] + step["scale"][2],
        )
        require(np.linalg.norm(origin - route["toe"]) < 0.002, "step and route disagree")
        require(
            route.get("mode") == "road" and route.get("destination"),
            "no road destination",
        )
        delta = route["destination"] - origin
        limit = delta @ v
        require(limit > 0 and limit >= abs(delta @ u), "street behind or beside entrance")
        require(
            not route["obstacles"] and not route["blocking_surfaces"],
            "blocked R11E route",
        )
        args = site, step, origin, u, v, width, material, walks, context, route, row
        if _spur is not None:
            target, via = _spur
            d = target - (origin if via is None else via)
            run = np.linalg.norm(d)
            require(
                0.50 <= run <= 8 and 0 < (target - origin) @ v < limit,
                "spur outside yard",
            )
            require(via is not None or d @ v >= 0.65 * run, "excessive spur angle")
            return approach(*args, d / run, run, via, target)
        for direction, reach, via in candidates(origin, u, v, limit, width, allow_offset):
            try:
                return approach(*args, direction, reach, via, allow_steps=allow_steps)
            except ValueError as exc:
                row.setdefault("reason", str(exc))
                if str(exc) == "already close to sidewalk":
                    break
    except ValueError as exc:
        row["reason"] = str(exc)
    return row, None


def spur(
    site,
    rows,
    route,
    walks,
    context,
    target,
    *,
    width_m=1.0,
    material="concrete",
    via=None,
):
    """End a short connection on a caller-selected driveway at grade, before any sidewalk."""
    points = np.asarray(target)[:2], None if via is None else np.asarray(via)[:2]
    return solve(
        site,
        rows,
        route,
        walks,
        context,
        width_m=width_m,
        material=material,
        _spur=points,
    )
