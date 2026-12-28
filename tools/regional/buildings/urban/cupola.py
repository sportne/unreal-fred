"""An editable ridge lantern. Dimensions are fractions of width and height.

The lower flashing follows the two actual slopes. Above that joint the same
lantern part can serve different buildings and different pitches.
"""

import math
from itertools import pairwise

from storefronts.form import edges, require
from storefronts.form_parts import face


def _ring(n, apothem, z):
    """A flat side always faces the gable."""
    radius = apothem / math.cos(math.pi / n)
    return [
        (radius * math.sin(t), -radius * math.cos(t), z)
        for t in ((2 * i - 1) * math.pi / n for i in range(n))
    ]


def _band(n, section, slot="trim"):
    for low, high in pairwise([_ring(n, r, z) for r, z in section]):
        for (a, b), (p, q) in zip(edges(low), edges(high)):
            yield face(slot, [a, b, q, p])


def skirt(bounds, peak, height, surface):
    """Cut the painted plinth and its flashing to the exact roof intersection."""
    l, a, r, b = bounds
    x = (l + r) / 2
    for p, q in edges([(l, a), (x, a), (r, a), (r, b), (x, b), (l, b)]):
        s, t = surface(p), surface(q)
        z, h = peak + 0.07 * height, 0.024 * height
        yield face("iron", [(*p, s), (*q, t), (*q, t + h), (*p, s + h)])
        yield face("trim", [(*p, s + h), (*q, t + h), (*q, z), (*p, z)])


def _louvers(a, b, base, head, rich):
    """Clip horizontal blades against the same arch used for the jambs."""
    dx, dy = b[0] - a[0], b[1] - a[1]

    def pt(x, y, z):
        return (
            a[0] + dx * x - dy * y,
            a[1] + dy * x + dx * y,
            base + z * (head - base),
        )

    left, right, low, spring, high = 0.235, 0.765, 0.11, 0.544, 0.9
    for l, r, bottom, top in (
        (0, left, 0, 1),
        (right, 1, 0, 1),
        (left, right, 0, low),
    ):
        yield face(
            "trim",
            [
                pt(l, 0, bottom),
                pt(r, 0, bottom),
                pt(r, 0, top),
                pt(l, 0, top),
            ],
        )

    n = 12 if rich else 6
    arc = [
        (
            0.5 + (right - 0.5) * math.cos(math.pi * i / n),
            spring + (high - spring) * math.sin(math.pi * i / n),
        )
        for i in range(n + 1)
    ]
    for (r, t), (l, z) in pairwise(arc):
        yield face("trim", [pt(l, 0, z), pt(r, 0, t), pt(r, 0, 1), pt(l, 0, 1)])
    cut = [(left, low), (right, low), *arc]
    yield face("dark", [pt(x, 0.055, z) for x, z in cut])
    for (l, z), (r, t) in edges(cut):
        yield face("trim", [pt(l, 0, z), pt(r, 0, t), pt(r, 0.055, t), pt(l, 0.055, z)])

    def reach(height):
        if height <= spring:
            return right
        for (x, z), (u, t) in pairwise(arc[: n // 2 + 1]):
            if height <= t:
                return x + (u - x) * (height - z) / (t - z)
        return 0.5

    count = 14 if rich else 8
    step = (high - low) / count
    for i in range(count):
        z = low + step * i
        top = z + step * 0.87
        r, t = reach(z), reach(top)
        yield face(
            "zinc",
            [
                pt(1 - r, 0.005, z),
                pt(r, 0.005, z),
                pt(t, 0.049, top),
                pt(1 - t, 0.049, top),
            ],
        )
    if rich:
        for x in (0.055, 0.945):
            for p, q in pairwise(
                [
                    (x - 0.035, 0),
                    (x - 0.035, -0.034),
                    (x + 0.035, -0.034),
                    (x + 0.035, 0),
                ]
            ):
                yield face("trim", [pt(*p, 0), pt(*q, 0), pt(*q, 1), pt(*p, 1)])


def cross(point, closed=True):
    """Painted finial or a grille in front of the recessed circular light."""
    w, r, z = 0.12, 1, 0.61
    shape = [
        (-w, 0),
        (w, 0),
        (w, z),
        (r, z),
        (r, z + 0.074),
        (w, z + 0.074),
        (w, 1),
        (-w, 1),
        (-w, z + 0.074),
        (-r, z + 0.074),
        (-r, z),
        (-w, z),
    ]
    front, back = [[point(x, y, t) for x, t in shape] for y in (0, 1)]
    yield face("trim", front)
    if closed:
        yield face("trim", back[::-1])
    for (a, b), (p, q) in zip(edges(front), edges(back)):
        yield face("trim", [a, p, q, b])


def _lantern(n, finial, rich, ratio):
    # Heights are fractions of total height. Give the cap 0.66 widths and
    # the cross 0.25 widths, preserving the surveyed top and skirt base.
    peak = 1 - 0.25 * ratio if finial else 1
    eave = peak - 0.66 * ratio
    require(eave > 0.22, "Lantern too short for pyramidal cap")

    def level(t):
        return 0.07 + t * (eave - 0.07)

    base, head = level(0.16), level(0.90)
    plinth = [
        (0.5, 0.07),
        (0.5, level(0.07)),
        (0.537, level(0.07)),
        (0.537, level(0.125)),
        (0.46, base),
    ]
    yield from _band(4, plinth)
    yield face("trim", _ring(4, *plinth[-1]))
    for a, b in edges(_ring(n, 0.414, base)):
        yield from _louvers(a, b, base, head, rich)
    rim = [(0.414, head)]
    if rich:
        rim += [
            (0.433, head),
            (0.433, level(0.92)),
            (0.456, level(0.93)),
            (0.461, level(0.95)),
        ]
    rim += [(0.493, level(0.96)), (0.493, eave)]
    yield from _band(n, rim)
    for a, b in edges(_ring(n, *rim[-1])):
        yield face("iron", [a, b, (0, 0, peak)])
    if finial:
        yield from cross(
            lambda x, y, t: (x * 0.076, (y - 0.5) * 0.018, 1 - (1 - t) * 0.254 * ratio)
        )


def add(f, tag, spec, center, peak):
    n, cross = spec.get("sides", 4), spec.get("cross", False)
    require(type(n) is int and n in (4, 8), "Lantern sides")
    ratio = spec["width"] / spec["height"]
    key = f"ur_lantern_{n}_{int(cross)}_{int(f.rich)}_{ratio}"
    f.parts[key] = list(_lantern(n, cross, f.rich, ratio))
    f.put(
        tag,
        key,
        (*center, peak),
        (spec["width"], spec["width"], spec["height"]),
        paint={
            "trim": f.mat["trim"],
            "iron": f.mat.get("spire", f.mat["roof"]),
            "zinc": f.mat.get("louver", "zinc"),
            "dark": "iron",
        },
    )
