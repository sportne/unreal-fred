"""Optional offline retry for shallow overlaps along mapped adjoining edges.

The measurements are screening limits in metres. They do not establish a
party wall. Keep the original plans, neighbors and access tests intact.
"""

import math
from itertools import pairwise

import massing
import numpy as np
import shapely as sh


def _matches(body, source, obstacles):
    # CCW neighbors must traverse the shared span in the opposite direction.
    # Clip to mapped support before joining near-collinear survey segments.
    mapped = source.exterior.buffer(0.04)
    segments = [
        (c, d)
        for poly in sh.get_parts(sh.orient_polygons(obstacles))
        if isinstance(poly, sh.Polygon) and body.intersects(poly)
        for part in sh.get_parts(poly.exterior.intersection(mapped))
        if isinstance(part, sh.LineString)
        for c, d in pairwise(part.simplify(0.002).coords)
    ]
    for a, b in pairwise(body.exterior.coords):
        j = int(a[1] == b[1])  # normal coordinate
        i = 1 - j
        pos = a[j]
        if j == 1 and abs(pos) <= 0.25:  # keep the inherited street line
            continue
        sign = math.copysign(1, (b[i] - a[i]) if j else (a[i] - b[i]))
        for c, d in segments:
            length = d[i] - c[i]
            if length * (b[i] - a[i]) >= 0 or abs(d[j] - c[j]) > 0.03 * abs(length):
                continue
            lo = max(min(a[i], b[i]), min(c[i], d[i]))
            hi = min(max(a[i], b[i]), max(c[i], d[i]))
            if hi - lo < 1.0:
                continue
            ends = [c[j] + (u - c[i]) * (d[j] - c[j]) / length for u in (lo, hi)]
            depth = max(sign * (v - pos) for v in ends)
            if not 0 < depth <= 0.12 or max(abs(v - pos) for v in ends) > 0.25:
                continue
            edge = [(u, v) if j else (v, u) for u, v in zip((lo, hi), ends)]
            if not body.intersects(sh.LineString(edge)):
                continue
            # Round away from contact, leaving 3 mm for placement rounding.
            delta = sign * (math.ceil(depth * 1000) + 3) / 1000
            wall = [(lo, pos), (hi, pos)] if j else [(pos, lo), (pos, hi)]
            # A slanted edge can cross the wall. Keep the two wedges
            # separate so their hull cannot hide a different intrusion.
            yield (j, pos), delta, sh.make_valid(sh.Polygon(edge + wall[::-1]))


def _retry(mass, plan, xyz, body, obstacles, overlap):
    origin, frame, ring, source = massing._front_frame(plan)
    moves, strips = {}, []
    for key, delta, strip in _matches(body, source, obstacles):
        previous = moves.get(key, 0)
        if previous * delta < 0:
            raise ValueError("opposing wall shifts")
        moves[key] = max(previous, delta, key=abs)
        strips.append(strip)
    # Include the small end wedges at oblique corners. Final clearance
    # below is always against the full original geometry.
    if not moves or overlap.difference(sh.union_all(strips).buffer(0.003)).area > 1e-6:
        raise ValueError("overlap outside aligned mapped edges")

    # Move each grid line across all roof boxes without crossing another
    # line. Include the first pass's clearance in the displacement limit.
    boxes = np.array(mass["boxes"])
    for (j, pos), delta in moves.items():
        lines = boxes[:, j::2]
        if np.any((lines != pos) & (abs(lines - pos) < abs(delta) + 0.04)):
            raise ValueError("closely spaced wall lines")
        lines[lines == pos] = round(pos + delta, 3)
    original = massing._cover(source, ring, None)[1]
    shift = round(float(np.max(abs(np.sort(boxes, axis=0) - np.sort(original, axis=0)))), 3)
    if shift > 0.12:
        raise ValueError("wall shift exceeds 12 cm")
    cover = massing._check_cover(source, boxes, shift)
    adjusted = sh.Polygon(cover[0])
    if not body.covers(adjusted) or adjusted.intersection(obstacles).area > 1e-6:
        raise ValueError("unresolved neighbor overlap or outward shift")
    result = massing._fit(plan, xyz, origin, frame, ring, cover)
    return result, [
        {"axis": "xy"[j], "from_m": pos, "delta_m": delta} for (j, pos), delta in sorted(moves.items())
    ]


def infer_shared(plan, xyz, obstacles=None):
    """Return the ordinary mass on a hold so assembly still rejects overlap."""
    mass = massing.infer(plan, xyz, obstacles)
    if obstacles is None:
        return mass
    body = sh.Polygon(mass["outline"])
    overlap = body.intersection(obstacles)
    if overlap.area <= 1e-6:
        return mass
    report = {"initial_overlap_m2": round(overlap.area, 7)}
    try:
        mass, moves = _retry(mass, plan, xyz, body, obstacles, overlap)
        report.update(status="adjusted", moves=moves)
    except ValueError as exc:
        report.update(status="held", reason=str(exc))
    mass["shared_edge"] = report
    return mass
