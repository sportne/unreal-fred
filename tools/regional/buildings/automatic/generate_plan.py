"""Rectilinear wings and street setbacks in the survey's local frame.

R11 supplies wall stations. Its roof rectangles overlap, so take only cells
which have not already been assigned to a room when building urban walls.
"""

import sys
from itertools import pairwise
from pathlib import Path

sys.path.append(
    str(Path(__file__).resolve().parents[4] / "Saved/regional-rollout/R9/sites/lib")
)
import numpy as np
import shapely as sh
from r11 import massing as grid
from storefronts.form import require
from urban import massing


def attached_cover(site, reading, decisions):
    """Reserve a mapped front strip only for an independently seen cover."""
    if reading.get("porch") not in ("full", "partial", "canopy"):
        return
    width = site["width"]
    hits = []
    for key in ("neighbors", "auxiliary"):
        for p in site.get(key, []):
            if (
                p.get("addressed", True)
                or not p.get("linked")
                or not p.get("has_owner")
            ):
                continue
            footprint = sh.Polygon(p["footprint"])
            x, y, r, t = footprint.bounds
            if reading["porch"] == "canopy" and (r - x > 2.45 or -y > 1.65):
                continue
            if not (-0.23 <= t <= 0.23 and 0.68 <= -y <= 3.35 and r - x >= 1.35):
                continue
            facing = sh.box(0, y, width, t)
            fraction = min(r, width) - max(0, x)
            if (
                footprint.intersection(facing).area / footprint.area >= 0.88
                and footprint.area / footprint.envelope.area >= 0.90
                and fraction >= width * (0.64 if reading["porch"] == "full" else 0.12)
            ):
                hits.append((p, [-y, max(x, 0), min(r, width)]))
    if len(hits) == 1:
        part, bounds = hits[0]
        decisions.update(porch_id=part["id"], porch_strip=bounds)


def obstacles(site, omit=None):
    return sh.union_all(
        [
            sh.Polygon(other["footprint"])
            for key in ("neighbors", "auxiliary")
            for other in site.get(key, [])
            if other["id"] != omit
        ]
    )


def _rectangles(xs, ys, occupied):
    for low in range(len(occupied)):
        for high in range(low + 1, len(ys)):
            hits = occupied[low:high].all(axis=0)
            edges = np.flatnonzero(np.diff(np.r_[False, hits, False]))
            for a, b in edges.reshape(-1, 2):
                if low and occupied[low - 1, a:b].all():
                    continue
                x, y, r, t = xs[a], ys[low], xs[b], ys[high]
                width, depth = r - x, t - y
                if min(width, depth) > 0.49:
                    yield [x, y, r, t], (slice(low, high), slice(a, b))


def _clear(rooms, blocked):
    """Snap a clipped grid line inward in every room sharing the edge."""
    boxes = np.array(rooms)
    for _ in range(18):
        moves = []
        for box in boxes:
            overlap = sh.box(*box).intersection(blocked)
            for part in sh.get_parts(overlap):
                if part.area <= 1e-7:
                    continue
                bounds = part.bounds
                for j in range(4):
                    if abs(bounds[j] - box[j]) > 1e-5:
                        continue
                    dst = bounds[(j + 2) % 4] + (0.002 if j < 2 else -0.002)
                    step = abs(dst - box[j])
                    if step <= 0.25:
                        moves.append((step, j, box[j], round(dst, 3)))
        if not moves:
            break
        _, j, src, dst = min(moves)
        axis = boxes[:, j % 2 :: 2]
        axis[axis == src] = dst
    require(
        np.all(boxes[:, 2:] - boxes[:, :2] > 0.48), "Too little space beside a neighbor"
    )
    return boxes.tolist()


def _clear_corners(original, rooms, body, source, blocked, overlap, min_span=0.5):
    """A connected L-shaped overlap can be long on both axes yet shallow."""
    edges = list(pairwise(sh.orient_polygons(body).exterior.coords))
    mapped = source.exterior.buffer(0.05)
    moves = {}
    for part in sh.get_parts(overlap):
        if not part.area:
            continue
        # Every conflict must follow both the mapped perimeter and two
        # perpendicular squared walls. Don't hide an unrelated intrusion.
        spans, axes = [], set()
        for a, b in edges:
            edge = sh.LineString([a, b])
            if edge.intersection(part).length < min_span:
                continue
            j = int(a[1] == b[1])
            sign = np.sign(b[0] - a[0] if j else a[1] - b[1])  # CCW inward
            key = j, a[j]
            if moves.get(key, sign) != sign:
                return rooms
            moves[key] = sign
            spans.append(edge)
            axes.add(j)
        if len(axes) < 2 or not mapped.covers(part):
            return rooms
        if not sh.union_all(spans).buffer(0.05).covers(part):
            return rooms

    # Move whole stations together, including shared room boundaries.
    # Count previous moves of these stations against their 5 cm budget.
    start = np.asarray(rooms)
    delta = np.zeros_like(start)
    for (j, pos), sign in moves.items():
        axis = start[:, j::2]
        if np.any((axis != pos) & (abs(axis - pos) <= 0.1)):
            return rooms
        delta[:, j::2][axis == pos] = sign
    for mm in range(2, 51, 2):
        boxes = np.round(start + delta * (mm / 1000), 3)
        if np.any((delta != 0) & (abs(boxes - original) > 0.050001)):
            break
        if np.min(boxes[:, 2:] - boxes[:, :2]) <= 0.48:
            break
        trial = sh.union_all([sh.box(*box) for box in boxes])
        if trial.distance(overlap) < 0.002:
            continue
        if body.covers(trial) and not trial.intersection(blocked).area:
            return boxes.tolist()
    return rooms


def _clear_edge(original, rooms, body, source, blocked, overlap):
    """Retry a single shallow conflict, leaving every obstacle in place."""
    parts = [p for p in sh.get_parts(overlap) if p.area]
    if len(parts) != 1 or not source.exterior.buffer(0.30).covers(parts[0]):
        return rooms
    part = parts[0]
    contact = part.intersection(body.exterior).length
    if not contact:
        return rooms
    points = sh.get_coordinates(part)
    start = np.asarray(rooms)
    for a, b in pairwise(sh.orient_polygons(body).exterior.coords):
        edge = sh.LineString([a, b])
        j = int(a[1] == b[1])
        sign = np.sign(b[0] - a[0] if j else a[1] - b[1])
        depths = sign * (points[:, j] - a[j])
        if depths.min() < -1e-6:
            continue
        if edge.intersection(part).length >= 1:
            # Let a long wall retreat up to 30 cm. A thin return may
            # continue beyond it, so try the outermost vertex in budget
            # and clear the perpendicular wall separately.
            limit = 0.30
            steps = depths + 0.002
            step = steps[steps <= limit].max(initial=0)
            if step <= 0.25:
                continue
        elif (
            contact <= 0.05
            and part.area <= 0.01
            and source.exterior.buffer(0.05).covers(part)
            and edge.buffer(0.12, cap_style="flat").covers(part)
        ):
            # An oblique tip can cross the end wall just inside a
            # squared side. Move back to the mapped side, never outward.
            limit = 0.12
            step = depths.max() + 0.002
        else:
            continue
        trial = start.copy()
        axis = trial[:, j::2]
        if np.any((axis != a[j]) & (abs(axis - a[j]) <= step + 0.04)):
            continue
        axis[axis == a[j]] = round(a[j] + sign * step, 3)
        if np.min(trial[:, 2:] - trial[:, :2]) <= 0.48:
            continue
        fitted = np.asarray(_clear(trial, blocked))
        movement = abs(fitted - original)
        if (
            not np.array_equal(fitted[:, j::2], trial[:, j::2])
            or np.any((fitted != trial) & (movement > 0.050001))
            or np.any((trial != start) & (movement > limit + 1e-6))
        ):
            continue
        adjusted = sh.union_all([sh.box(*box) for box in fitted])
        if body.covers(adjusted) and not adjusted.intersection(blocked).area:
            return fitted.tolist()
    return rooms


def _fit_rooms(rooms, poly):
    shape = sh.union_all([sh.box(*room) for room in rooms])
    iou = shape.intersection(poly).area / shape.union(poly).area
    require(
        isinstance(shape, sh.Polygon) and iou >= 0.89, "Poor fit to the mapped walls"
    )
    return shape, iou


def _rooms(site, blocked):
    outline = site["envelope"]
    holes = site.get("holes", [])
    poly = sh.Polygon(outline, holes)
    require(poly.is_valid and poly.area > 12, "Small or invalid source footprint")
    axes = [grid._grid(np.asarray(ring)) for ring in [outline, *holes]]
    xs, ys = [np.unique(np.concatenate(a)) for a in zip(*axes)]
    occupied = sh.contains_xy(
        poly, (xs[1:] + xs[:-1]) / 2, (ys[1:, None] + ys[:-1, None]) / 2
    )
    rooms = []
    while occupied.any():
        candidates = list(_rectangles(xs, ys, occupied))
        if not candidates:
            break

        def score(candidate):
            x, y, r, t = candidate[0]
            w, d = r - x, t - y
            if rooms:
                return w * d
            # Prefer a substantial street block to a long narrow strip
            # running through it into an offset back addition.
            return w * min(1, d / 4) * min(10, d) ** 0.28 / (1 + max(0, y) / 6)

        box, cells = max(candidates, key=score)
        rooms.append(box)
        occupied[cells] = False
    require(0 < len(rooms) <= 12, "No simple arrangement of adjoining wings")
    original = rooms
    rooms = _clear(original, blocked)
    shape, iou = _fit_rooms(rooms, poly)
    overlap = shape.intersection(blocked)
    if overlap.area >= 1e-6:
        args = original, rooms, shape, poly, blocked, overlap
        retry = _clear_corners(*args)
        if retry == rooms:
            retry = _clear_corners(*args, min_span=0.3)
        if retry == rooms:
            retry = _clear_edge(*args)
        rooms = retry
        shape, iou = _fit_rooms(rooms, poly)
    require(
        shape.intersection(blocked).area < 1e-6, "Squared walls would enter a neighbor"
    )
    return rooms, round(iou, 4)


def samples(site, box):
    x, y, r, t = box
    p = np.asarray(site.get("roof_points", []), dtype=float).reshape(-1, 3)
    u, v, z = p.T
    return p[(x <= u) & (u <= r) & (y <= v) & (v <= t) & (z > 1.8)]


def _break(points, y, t, front):
    """A sustained low strip beside a much higher roof, not just a low eave."""
    if len(points) < 12:
        return
    _, v, z = points.T
    candidates = []
    for b in np.arange(
        y + (1.2 if front else 4), min(y + 4.1, t - 4) if front else t - 1.7, 0.2
    ):
        d = (v - b) if front else (b - v)
        side = z[d < 0]
        left = (d < 0) & (d >= -1.65)
        right = (0 <= d) & (d < 1.65)
        low, high = z[left], z[right]
        if min(len(low), len(high)) < 3 or len(side) < 5:
            continue
        gap = np.median(high) - np.median(low)
        if (
            gap > 1.48
            and 2.25 < np.median(side) < 4.15
            and np.quantile(side, 0.67) < 4.5
        ):
            # Two adjacent bands on a steep roof can have very different
            # typical heights. Demand a jump even in the nearest third of
            # both bands after allowing for a continuous rising slope.
            def near(mask, distance=d):
                index = np.flatnonzero(mask)
                at = index[np.argsort(abs(distance[index]))[: max(3, len(index) // 3)]]
                return np.median(distance[at]), np.median(z[at])

            a, z0 = near(left)
            c, z1 = near(right)
            if z1 - z0 < 0.58 + 0.85 * (c - a):
                continue
            candidates.append((gap, b))
    if candidates:
        return round(float(max(candidates)[1]), 3)


def _porch_tip(site, main, tip, front):
    """Check whether a narrow side of the mapped porch became its own room."""
    l, y, r, _ = main
    x, a, t, d = tip
    width = t - x
    # Keep a deeper return, any sampled structure, and every separately
    # mapped part. Only the principal's own plan rectangles are considered.
    if not (a == y and (x == r or t == l) and width <= 0.6 and 0 <= d - front <= 1.5 * width):
        return
    if len(samples(site, tip)):
        return
    band = [r - 0.6, y, r, front] if x == r else [l, y, l + 0.6, front]
    heights = samples(site, band)[:, 2]
    if len(heights) < 2 or max(heights) > 4.15:
        return
    # Measure the remaining envelope including the porch, before setback.
    mapped = sh.Polygon(site["envelope"], site.get("holes", []))
    body = sh.box(*main)
    iou = body.intersection(mapped).area / body.union(mapped).area
    if iou >= 0.98:
        return round(iou, 4)


def rooms(site, reading, blocked, decisions):
    boxes, decisions["outline_iou"] = _rooms(site, blocked)
    main = boxes[0]
    x, y, r, t = main
    require(r - x >= 2.2 and t - y >= 2.5, "No usable street block")
    points = samples(site, main)
    front = _break(points, y, t, True)
    rear = _break(points, y, t, False)
    if rear and rear - (front or y) >= 4:
        boxes.append([x, rear, r, t])
        main[3] = rear
    # Recess a full porch only with a low strip in the scan or if the
    # observed cover and stair would otherwise run out into the walk.
    porch = reading.get("porch") or "unknown"
    clear_front = all(b[1] >= y or b[2] <= x or b[0] >= r for b in boxes[1:])
    setback = 0
    clear_front = clear_front and not decisions.get("porch_id")
    if clear_front and front and porch in ("full", "unknown"):
        porch = "full"
        setback = front - y
    elif clear_front and porch == "full":
        setback = min(2.1, max(0, 2.72 - (y - site["walk"][1])))
    if setback and main[3] - y - setback >= 3.1:
        if front and reading.get("porch") == "full" and len(boxes) == 2:
            iou = _porch_tip(site, main, boxes[1], front)
            if iou is not None:
                decisions.update(outline_iou=iou, omitted_porch_tip_m=boxes.pop())
        main[1] = round(y + setback, 3)
    decisions.update(
        low_front_m=front,
        rear_break_m=rear,
        setback_m=round(main[1] - y, 3),
        porch=porch if porch != "unknown" else "none",
    )
    return boxes


def strip(side, plane, left, right, depth):
    """Outward rectangle, skipping the wall itself and any shared edge."""
    if side == "front":
        return sh.box(left, plane - depth, right, plane - 0.001)
    if side == "rear":
        return sh.box(left, plane + 0.001, right, plane + depth)
    if side == "left":
        return sh.box(plane - depth, left, plane - 0.001, right)
    return sh.box(plane + 0.001, left, plane + depth, right)


def exposed(volumes, index, blocked, side, distance):
    """Visible intervals after projecting all other wings and nearby neighbors."""
    plane, a, b, *_ = dict(massing.faces(volumes[index]))[side]
    span = strip(side, plane, a, b, distance)
    own = [sh.box(*v["box"]) for j, v in enumerate(volumes) if j != index]
    shadow = sh.union_all([blocked, *own]).intersection(span)
    axis = int(side in ("left", "right"))
    start = a
    for p in sorted(sh.get_parts(shadow), key=lambda p: p.bounds[axis]):
        if p.is_empty:
            continue
        lo, hi = p.bounds[axis], p.bounds[axis + 2]
        if lo > start:
            yield start, lo, plane
        start = max(hi, start)
    if start < b:
        yield start, b, plane
