"""Offline estimates for near-orthogonal regional02 plans, in metres.

The original front edge defines the frame. Boxes may overlap inside the
footprint. All roofs meet at one estimated eave height. No site overrides.
"""

from itertools import pairwise
from typing import NamedTuple

import numpy as np
import shapely as sh


def _grid(ring):
    """Cluster nearly aligned walls. Give longer edges more weight."""
    lines = [[], []]
    for a, b in zip(ring, np.roll(ring, -1, axis=0)):
        delta = abs(b - a)
        j = int(delta.argmin())
        if delta[1 - j] > 0.15 and delta[j] < max(0.2, 0.15 * delta[1 - j]):
            lines[j].append(((a[j] + b[j]) / 2, delta[1 - j]))
    for j, axis in enumerate(lines):
        groups = []
        for pos, length in sorted(axis):
            if not groups or pos - groups[-1][0][0] > 0.25:
                groups.append([])
            groups[-1].append((pos, length))
        if not 2 <= len(groups) <= 16:
            raise ValueError("unsupported wall directions or complexity")
        yield np.array(
            [
                0.0
                if j and any(abs(p) < 1e-6 for p, _ in group)
                else round(sum(p * w for p, w in group) / sum(w for _, w in group), 3)
                for group in groups
            ]
        )


def _clear(boxes, obstacles):
    """Try small inward wall shifts only when a snapped edge crosses a neighbor."""
    # Moving a shared grid line in every rectangle preserves exact cover.
    for _ in range(3):
        shape = sh.union_all([sh.box(*r) for r in boxes])
        overlap = shape.intersection(obstacles).area
        if overlap <= 1e-6 or overlap > shape.boundary.length * 0.03:
            break
        best = boxes
        if not isinstance(shape, sh.Polygon):
            break
        edge = list(sh.orient_polygons(shape).exterior.coords)
        for a, b in pairwise(edge):
            if not sh.LineString([a, b]).intersects(obstacles):
                continue
            j = int(a[1] == b[1])
            move = 0.01 * np.sign((b[0] - a[0]) if j else (a[1] - b[1]))
            trial = np.array(boxes)
            col = trial[:, j::2]
            if np.any((abs(col - a[j]) < 0.04) & (col != a[j])):
                continue
            col[col == a[j]] += move
            candidate = sh.union_all([sh.box(*r) for r in trial])
            area = candidate.intersection(obstacles).area
            if area < overlap:
                best, overlap = trial, area
        boxes = best
    return boxes


def _cover(source, ring, obstacles):
    # Test whole cells in the wall grid, then bound the error against the
    # original shape. Don't invent stairs to fit a diagonal wall.
    x, y = _grid(ring)
    inside = sh.contains_xy(source, (x[1:] + x[:-1]) / 2, (y[1:, None] + y[:-1, None]) / 2)
    area = np.diff(y)[:, None] * np.diff(x)
    candidates = []
    for lo in range(len(inside)):
        for hi in range(lo + 1, len(y)):
            valid = inside[lo:hi].all(axis=0)
            # Maximal horizontal runs common to these rows.
            edges = np.flatnonzero(np.diff(np.r_[False, valid, False]))
            for a, b in edges.reshape(-1, 2):
                if (lo and inside[lo - 1, a:b].all()) or (hi < len(inside) and inside[hi, a:b].all()):
                    continue
                width, depth = x[b] - x[a], y[hi] - y[lo]
                cells = np.zeros_like(inside)
                cells[lo:hi, a:b] = True
                candidates.append(([x[a], y[lo], x[b], y[hi]], cells, min(width, depth)))

    remaining = inside.copy()
    boxes = []
    while remaining.any():
        # Prefer substantial spans over long slivers. Extend wings roughly
        # half their width under the adjoining roof, preserving exact coverage.
        def score(candidate):
            _, cells, span = candidate
            return area[remaining & cells].sum() * span

        (a, b, c, d), cells, span = max(candidates, key=score)
        rows, cols = np.nonzero(remaining & cells)
        inset = span / 2
        boxes.append(
            [
                max(a, x[cols.min()] - inset),
                max(b, y[rows.min()] - inset),
                min(c, x[cols.max() + 1] + inset),
                min(d, y[rows.max() + 1] + inset),
            ]
        )
        remaining[cells] = False
        if len(boxes) > 6:
            raise ValueError("too many wings")

    if not boxes:
        raise ValueError("empty orthogonal fit")
    shift = 0.0
    if obstacles is not None:
        adjusted = _clear(boxes, obstacles)
        shift = round(float(np.max(abs(np.subtract(adjusted, boxes)))), 3)
        boxes = adjusted
    return _check_cover(source, boxes, shift)


def _check_cover(source, boxes, shift):
    boxes = np.round(boxes, 3).tolist()
    boxes.sort(key=lambda r: -(r[2] - r[0]) * (r[3] - r[1]))
    shape = sh.union_all([sh.box(*r) for r in boxes]).simplify(0)
    if not isinstance(shape, sh.Polygon) or shape.interiors:
        raise ValueError("disconnected outline or courtyard")
    iou = shape.intersection(source).area / shape.union(source).area
    if iou < 0.95 or shape.exterior.hausdorff_distance(source.exterior) > 0.5:
        raise ValueError("poor orthogonal fit")
    outline = sh.orient_polygons(shape).exterior.coords[:-1]
    return [list(p) for p in outline], boxes, iou, shift


class Profile(NamedTuple):
    kind: str
    axis: str
    rise: float
    estimated: np.ndarray
    weight: float
    ridge_fraction: float = 0.5


def _profiles(rect, xy):
    """Candidate roof rises along each ridge axis, including R9 hip proportions."""
    size = np.subtract(rect[2:], rect[:2])
    distance = np.minimum(xy - rect[:2], rect[2:] - xy) / size
    cap = np.full(len(xy), 0.15)
    yield Profile("flat", "x", 0.15, cap, 1.0)
    for i, axis in enumerate("xy"):
        across = 1 - i
        gable = distance[:, across] * 2
        hip = np.minimum(gable, distance[:, i] * (12 / 3.8))
        # Paired R9 sheds can model unequal runs. Penalize the extra
        # freedom so a simple centered D part wins close comparisons.
        t = (xy[:, across] - rect[across]) / size[across]
        offsets = {f: np.minimum(t / f, (1 - t) / (1 - f)) for f in (0.25, 0.375, 0.625, 0.75)}
        for rise in np.arange(0.4, min(6.0, size[across] * 0.55) + 0.01, 0.1):
            g = gable * rise
            yield Profile("gable", axis, rise, g, 1.0)
            if size[i] >= size[across]:
                h = hip * rise
                yield Profile("hip", axis, rise, h, 0.96)
                for f, offset in offsets.items():
                    # Limit discrepancy from the stock centered part to
                    # twice the residual band at the displaced peak.
                    if rise * abs(2 * f - 1) <= 0.9:
                        yield Profile("gable", axis, rise, offset * rise, 0.75, f)


def _roofs(boxes, xy, z, ground):
    # Every return votes for an eave height for each candidate profile.
    # Smooth votes within 0.4 m to tolerate map and point scatter. A group
    # of canopy or wall hits far above or below a roof cannot drag its fit.
    base = ground + 2.85
    n = 101
    scores = np.zeros(n)
    choices = []
    free = z > ground + 2.2
    for i, rect in enumerate(boxes):
        mask = free & ((rect[:2] <= xy) & (xy <= rect[2:])).all(axis=1)
        free[mask] = False  # count overlap once, in the larger body
        values = z[mask]
        profiles = list(_profiles(rect, xy[mask]))
        votes = np.asarray([values - p.estimated for p in profiles])
        indices = np.rint((votes - base) * 10).astype(int)
        bins = np.zeros((len(profiles), n + 10))
        np.add.at(bins, (np.arange(len(profiles))[:, None], np.clip(indices + 5, 0, n + 9)), 1)
        kernel = 1 - (np.arange(-4, 5) / 5) ** 2
        support = np.lib.stride_tricks.sliding_window_view(bins[:, 1:-1], 9, axis=1) @ kernel
        support *= np.array([p.weight for p in profiles])[:, None]
        scores += support.max(axis=0) * (1 if not i else 0.5)
        choices.append((profiles, values, support))

    index = int(scores.argmax())
    eave = round(base + index / 10, 3)
    roofs = []
    for rect, (profiles, values, support) in zip(boxes, choices):
        # Favor a hip or a crossing ridge over two close parallel gables.
        weights = support[:, index].copy()
        for other, roof in zip(boxes, roofs):
            if roof["kind"] == "gable" and sh.box(*rect).overlaps(sh.box(*other)):
                parallel = [p.kind == "gable" and p.axis == roof["axis"] for p in profiles]
                weights[parallel] *= 0.75
        chosen = profiles[weights.argmax()]
        kind, axis, rise, surface, _, fraction = chosen
        hits = int(np.sum(abs(values - surface - eave) <= 0.45))
        # An additional ridge offset needs as much evidence as a standalone
        # roof. A few scattered high returns cannot establish asymmetric runs.
        fallback = bool(roofs and hits < max(8 if fraction != 0.5 else 5, len(values) * 0.2))
        if fallback:
            width, depth = np.subtract(rect[2:], rect[:2])
            kind = "flat" if roofs[0]["kind"] == "flat" else "hip"
            axis = "x" if width >= depth or kind == "flat" else "y"
            rise = 0.15 if kind == "flat" else min(min(width, depth) * 0.25, roofs[0]["peak"] - eave)
            shape = next((p for p in profiles if p.kind == kind and p.axis == axis), None)
            if shape is None:
                raise ValueError("narrow wing")
            hits = int(np.sum(abs(values - shape.estimated * (rise / shape.rise) - eave) <= 0.45))
        roofs.append(
            {
                "kind": kind,
                "axis": axis,
                "peak": round(float(eave + rise), 3),
                "eave": eave,
                "support": hits,
                "samples": len(values),
                "fallback": fallback,
                "ridge_fraction": 0.5 if fallback else fraction,
            }
        )
    count = sum(r["support"] for r in roofs)
    total = sum(r["samples"] for r in roofs)
    if count < max(8, total * 0.2):
        raise ValueError("weak roof support")
    basis = (
        f"2022 3DEP shared eave, {count}/{total} returns within 0.45 m, overlaps assigned to larger box"
    )
    return roofs, basis


def _front_frame(plan):
    if "footprint" not in plan or not isinstance(plan.get("front"), int):
        raise ValueError("missing frontage or footprint")
    q = np.asarray(plan["footprint"], dtype=float)
    i = plan["front"]
    if q.ndim != 2 or q.shape[1] != 2 or not 0 <= i < len(q) or len(q) < 3:
        raise ValueError("invalid footprint or front")
    u = q[(i + 1) % len(q)] - q[i]
    if np.linalg.norm(u) < 0.25 or not np.isfinite(q).all():
        raise ValueError("invalid street edge")
    u /= np.linalg.norm(u)
    frame = np.column_stack((u, [-u[1], u[0]]))
    ring = (q - q[i]) @ frame
    source = sh.Polygon(ring)
    if not source.is_valid or not source.exterior.is_ccw:
        raise ValueError("expected simple CCW ring")
    return q[i], frame, ring, source


def _fit(plan, xyz, origin, frame, ring, cover):
    outline, boxes, iou, shift = cover
    points = np.asarray(xyz, dtype=float)
    if points.ndim != 2 or points.shape[1] != 3 or not np.isfinite(points).all():
        raise ValueError("missing or invalid roof points")
    ground = plan.get("ground")
    if not isinstance(ground, (int, float)) or not np.isfinite(ground):
        raise ValueError("missing or invalid ground")
    xy = (points[:, :2] - origin) @ frame
    z = points[:, 2]
    roofs, basis = _roofs(boxes, xy, z, ground)
    eave = roofs[0]["eave"]
    height = eave - ground
    levels = max(1, min(round(height / 3.2), int((height - 0.15 + 1e-6) / 2.8)))
    # Possible lower cover at the street edge. A height band alone cannot
    # distinguish canopy, porch, low wing or wall returns.
    x, y = xy.T
    low = x[
        (0 <= x)
        & (x <= ring[(plan["front"] + 1) % len(ring), 0])
        & (0 <= y)
        & (y <= 1.5)
        & (3 <= z - ground)
        & (z - ground <= 4.8)
    ]
    return {
        "outline": outline,
        "boxes": boxes,
        "roofs": roofs,
        "iou": iou,
        "eave": eave,
        "peak": max(r["peak"] for r in roofs),
        "levels": levels,
        "roof_basis": basis,
        "max_wall_shift_m": shift,
        "low_front": len(low),
        "low_front_span": round(float(np.ptp(low)), 3) if len(low) else 0.0,
    }


def infer(plan, xyz, obstacles=None):
    """Use a CCW plan and footprint-clipped 3DEP class 1/6 points in world ENZ.

    Optional Shapely obstacles are in the front-edge frame, like the output.
    """
    origin, frame, ring, source = _front_frame(plan)
    return _fit(plan, xyz, origin, frame, ring, _cover(source, ring, obstacles))
