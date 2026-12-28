"""Roof layout in the house frame. Heights are relative to the wall plate.

Each slope is a plane (constant, dx, dy). The lowest plane in a group wins
at the ridge or hip. The highest of the groups wins at a valley. Keep the
surveyed corners, including re-entrant corners, through both operations.
"""

import math

from storefronts import sites
from storefronts.form import edges, require, side

SEAT = 0.17  # Vertical thickness of the eave above the wall plate.


def outline(walls, overhang, flush):
    """Intersect offset edge lines. Party walls have no lateral projection."""
    require(0.05 <= overhang <= 0.95, "Roof overhang")
    normals = []
    for (x, y), (u, v) in edges(walls):
        d = math.hypot(u - x, v - y)
        require(d > 0.05, "Short roof edge")
        depth = 0 if side((x, y), (u, v)) in flush else overhang
        normals.append(((v - y) / d, (x - u) / d, depth))
    result = []
    for i, (x, y) in enumerate(walls):
        a, b, h = normals[i - 1]
        c, d, k = normals[i]
        det = a * d - b * c
        require(abs(det) > 0.1, "Unresolved eave corner")
        result.append((x + (h * d - k * b) / det, y + (a * k - c * h) / det))
    for (a, b), (p, q) in zip(edges(walls), edges(result)):
        require(
            sum((v - u) * (y - x) for u, v, x, y in zip(a, b, p, q)) > 0,
            "Eave folded back",
        )
    return result


def value(plane, point):
    z, dx, dy = plane
    x, y = point
    return z + x * dx + y * dy


def height(groups, point):
    return max(min(value(p, point) for p in group) for group in groups)


def _x(x, z, pitch):
    return (z - pitch * x, pitch, 0)


def _y(y, z, pitch):
    return (z - pitch * y, 0, pitch)


def _hip(spec):
    # The central hip can end before a lower addition. A cross ridge
    # terminates inside the taller hip, never on the opposite flank.
    l, f, r, b = spec["core"]
    depth, rise = spec["overhang"], spec["rise"]
    start = spec.get("base_rise", SEAT)
    require(r - l > 2 and b - f > 2 and SEAT <= start < rise, "Invalid main hip")
    pitch = (rise - start) / (min(r - l, b - f) / 2 + depth)
    yield [
        _x(l - depth, start, pitch),
        _x(r + depth, start, -pitch),
        _y(f - depth, start, pitch),
        _y(b + depth, start, -pitch),
    ]
    for flank, center, half, high in spec.get("crosses", []):
        require(
            flank in ("left", "right") and half > 0.5 and SEAT < high < rise,
            "Cross gable",
        )
        direction = -1 if flank == "right" else 1
        slope = (high - SEAT) / half
        yield [
            _y(center, high, slope),
            _y(center, high, -slope),
            _x((l + r) / 2, high, -direction * pitch),
        ]


def _slopes(ring, spec):
    kind, high = spec["kind"], spec["rise"]
    require(high > SEAT, "Roof rise must clear fascia")
    if kind == "hip":
        yield from _hip(spec)
        return
    x, y = zip(*ring)
    a, b = min(y), max(y)
    ridge = spec.get("ridge", (a + b) / 2)
    require(a + 0.5 < ridge < b - 0.5, "Ridge outside roof")

    if kind == "gambrel":
        run, z = spec["break_run"], spec["break_rise"]
        back = spec.get("rear_break_rise", z)
        require(
            0.2 < run < min(ridge - a, b - ridge)
            and SEAT < min(z, back)
            and max(z, back) < high,
            "Gambrel break",
        )
        k, h = spec.get("kick_run", 0), spec.get("kick_rise", SEAT)
        require(
            0 <= k < run and (SEAT < h < min(z, back) if k else h == SEAT), "Eave flare"
        )
        slopes = (z - h) / (run - k), (back - h) / (run - k)
        front, rear = (high - z) / (ridge - a - run), (high - back) / (b - ridge - run)
        require(slopes[0] > front and slopes[1] > rear, "Reversed gambrel pitches")
        l, r = _y(a + k, h, slopes[0]), _y(b - k, h, -slopes[1])
        high_pair = [_y(ridge, high, front), _y(ridge, high, -rear)]
        yield [l, *high_pair, r]
        if k:
            pitch = (h - SEAT) / k
            require(pitch < min(slopes), "Reversed eave flare")
            yield [_y(a, SEAT, pitch), *high_pair, r]
            yield [l, *high_pair, _y(b, SEAT, -pitch)]
        return

    require(kind in ("gable", "clipped"), "Unknown house roof")
    front = _y(a, SEAT, (high - SEAT) / (ridge - a))
    end, tail = spec.get("shed_start", b), spec.get("shed_rise", 0)
    require(ridge < end <= b and 0 <= tail < high - SEAT, "Rear shed junction")
    main = [front, _y(ridge, high, (SEAT + tail - high) / (end - ridge))]
    if kind == "clipped":
        d, dz = spec["clip_depth"], spec["clip_drop"]
        require(
            0.1 < d < (max(x) - min(x)) / 2 and 0 < dz < high - SEAT, "Clipped gable"
        )
        main.extend([_x(min(x), high - dz, dz / d), _x(max(x), high - dz, -dz / d)])
    yield main
    if end < b:
        require(tail / (b - end) < -main[1][2], "Rear shed steeper than gable")
        yield [front, _y(b, SEAT, -tail / (b - end))]
    if "rear_gable" in spec:
        center, half, z = spec["rear_gable"]
        require(0.5 < half and SEAT < z <= high, "Rear cross gable")
        slope = (z - SEAT) / half
        yield [_x(center, z, slope), _x(center, z, -slope), front]


def _clip(poly, p, q):
    """Keep p <= q. A shared boundary has no area of its own."""
    if not poly:
        return []
    distances = [value(p, v) - value(q, v) for v in poly]
    if max(distances) <= 1e-9:
        return poly
    if min(distances) >= -1e-9:
        return []
    result = []
    for i, b in enumerate(poly):
        a, s, t = poly[i - 1], distances[i - 1], distances[i]
        if s * t < 0 and min(abs(s), abs(t)) > 1e-9:
            result.append(tuple(u + (v - u) * s / (s - t) for u, v in zip(a, b)))
        if t <= 1e-9:
            result.append(b)
    return result


def _subtract(poly, tests):
    """Remove the convex region satisfying every p <= q. Return both sides."""
    original = poly
    outside = []
    for p, q in tests:
        if not poly:
            break
        keep = _clip(poly, p, q)
        if keep is not poly:
            outside.append(_clip(poly, q, p))
        poly = keep
    # A missed cut should not leave extra subdivisions in the original face.
    return (outside, poly) if poly else ([original], [])


def overlay(cells, group, limits=(), returns=None):
    """Merge pitched surfaces. Optional plumb cuts leave walls down to the old slope."""
    for polygon, old in cells:
        outside, domain = _subtract(polygon, [*((old, p) for p in group), *limits])
        for poly in outside:
            yield poly, old
        if domain:
            for plane in group:
                poly = domain
                for q in group:
                    poly = _clip(poly, plane, q)
                if poly:
                    if returns is not None:
                        for a, b in edges(poly):
                            for i, (p, q) in enumerate(limits):
                                if all(
                                    abs(value(p, t) - value(q, t)) < 1e-7
                                    for t in (a, b)
                                ):
                                    returns.append((i, a, b, old, plane))
                    yield poly, plane


def rectangle(bounds):
    l, a, r, b = bounds
    return [
        (p, (0, 0, 0)) for p in (_x(l, 0, -1), _x(r, 0, 1), _y(a, 0, -1), _y(b, 0, 1))
    ]


def cut(cells, bounds):
    """Make a true hole for a dormer through one or several adjacent cells."""
    l, a, r, b = bounds
    tests = rectangle(bounds)
    area = 0
    result = []
    for polygon, plane in cells:
        outside, removed = _subtract(polygon, tests)
        result.extend((p, plane) for p in outside)
        if removed:
            area += sum(x * v - y * u for (x, y), (u, v) in edges(removed)) / 2
    require(abs(area - (r - l) * (b - a)) < 1e-6, "Dormer crosses edge of roof")
    return result


def layout(walls, spec, extra=()):
    flush = set(spec.get("flush", []))
    if spec.get("party"):
        flush.update(("left", "right"))
    ring = outline(walls, spec["overhang"], flush)
    groups = [*_slopes(ring, spec), *extra]
    # A steep hip can run out before reaching low rear additions.
    cells = [(tri, (SEAT, 0, 0)) for tri in sites._triangles(ring)]
    for group in groups:
        cells = list(overlay(cells, group))
    groups.append([(SEAT, 0, 0)])
    return ring, groups, cells
