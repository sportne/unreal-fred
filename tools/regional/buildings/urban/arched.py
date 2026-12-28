"""Round and elliptical heads. Wall, reveals and joinery meet on one arc."""

import math
from itertools import pairwise

from storefronts.form_parts import box, face, section

# These are existing kit slots. Their colors can change on each placement.
TINTS = ("reflect", "linen", "teal", "oxblood", "moss", "zinc", "terra", "navy")
ARC = [
    (round(math.cos(i * math.pi / 24), 10), round(math.sin(i * math.pi / 24), 10))
    for i in range(25)
]
IMPOST = 0.14


def corners():
    """Fill the two spandrels in a unit panel, so f.panel keeps the wall UVs."""
    edge = [((x + 1) / 2, 0, z) for x, z in ARC]
    return [
        face("cream", [q, p, (int(i < 12), 0, 1)])
        for i, (p, q) in enumerate(pairwise(edge))
    ]


def pediment(radius, rise, spring, casing, rich):
    """A shallow gable over an arch, with stepped rakes and two corbels."""
    parts = []
    half = radius + 0.235
    peak = spring + rise + 0.375
    fall = min(0.53, 0.47 * half, 0.5 * rise + 0.12)
    shoulder = peak - fall - 0.156

    def soffit(x):
        return peak - fall * abs(x) / half - 0.156

    # Terminate both extrusions on the center plane. The two slopes share
    # the same profile there, without a pair of overlapping end faces.
    rake = [(-0.155, 0), (0.004, 0), (0.004, 0.156), (-0.235, 0.156)]
    if rich:
        rake += [
            (-0.235, 0.125),
            (-0.212, 0.125),
            (-0.212, 0.106),
            (-0.199, 0.098),
            (-0.182, 0.072),
            (-0.177, 0.052),
            (-0.149, 0.052),
            (-0.149, 0.027),
            (-0.155, 0.027),
        ]
    else:
        rake += [(-0.235, 0.094), (-0.155, 0.094)]
    bracket = [
        (-0.073, -0.283),
        (0.004, -0.283),
        (0.004, 0),
        (-0.201, 0),
        (-0.201, -0.05),
    ]
    if rich:
        bracket += [
            (-0.17, -0.05),
            (-0.17, -0.08),
            (-0.137, -0.10),
            (-0.104, -0.162),
            (-0.092, -0.243),
            (-0.073, -0.243),
        ]
    for sign in (-1, 1):
        ends = sorted((0, sign * half))
        for _, pts, _ in section(rake, "slate", *ends):
            if any(x for x, _, _ in pts):
                parts.append(face("slate", [(x, y, soffit(x) + z) for x, y, z in pts]))
        ends = sorted(sign * (radius + dx) for dx in (0.081, 0.213))
        for _, pts, _ in section(bracket, "slate", *ends):
            # Only the top surface slopes. Keep the corbel base level.
            parts.append(
                face(
                    "slate",
                    [(x, y, shoulder + z if z else soffit(x)) for x, y, z in pts],
                )
            )

    # Fill the tympanum above the architrave. Clip the lower boundary at
    # each real chord crossing so the recess stays open to the glass.
    arc = [
        (x * (radius + casing), spring + z * (rise + casing)) for x, z in reversed(ARC)
    ]
    base = [(-half, shoulder)]
    for (a, z), (b, t) in pairwise(arc):
        if (z - shoulder) * (t - shoulder) < 0:
            base.append((a + (b - a) * (shoulder - z) / (t - z), shoulder))
        if t >= shoulder:
            base.append((b, t))
    if len(base) == 1:
        base.append((0, shoulder))
    base.append((half, shoulder))
    y = -0.035
    for (l, z), (r, t) in pairwise(base):
        quad = [(l, y, z), (r, y, t)]
        if r < half:
            quad.append((r, y, soffit(r)))
        if l > -half:
            quad.append((l, y, soffit(l)))
        parts.append(face("slate", quad))
        if z == t == shoulder:
            parts.append(face("slate", [(r, y, t), (l, y, z), (l, 0, z), (r, 0, t)]))
    return parts


def hood(radius, rise, spring, door, rich):
    """Sweep a projecting stone eyebrow above the clear opening only.

    The door is tucked close under a sill. Spread its moulding sideways
    while keeping the crown, including the key, below 135 mm.
    """
    parts = []
    width, height, peak = (0.151, 0.081, 0.026) if door else (0.176, 0.169, 0.068)

    def course(fraction, y):
        return [
            (
                (radius + fraction * width) * x,
                y,
                spring + rise * z + fraction * (height * z + peak * (1 - abs(x)) ** 2),
            )
            for x, z in ARC
        ]

    # Walk from the outside shoulder inwards. All transitions have square
    # returns, including the underside between the arch and the wall.
    profile = [(1, 0), (1, -0.149)]
    if rich:
        profile += [
            (0.76, -0.149),
            (0.76, -0.111),
            (0.26, -0.111),
            (0.26, -0.132),
            (0.10, -0.132),
            (0.10, -0.087),
        ]
    profile += [(0, profile[-1][1]), (0, 0)]
    for outer, inner in pairwise([course(*p) for p in profile]):
        for (p, q), (u, v) in zip(pairwise(outer), pairwise(inner)):
            parts.append(face("slate", [p, q, v, u]))

    for sign in (-1, 1):
        l, r = sorted((sign * radius, sign * (radius + width + 0.046)))
        z = spring - IMPOST
        if rich:
            parts += box("slate", l, r, -0.13, 0.004, z, spring - 0.041)
            l, r = (l - 0.026, r) if sign < 0 else (l, r + 0.026)
            z = spring - 0.041
        parts += box("slate", l, r, -0.176, 0.004, z, spring)

    # A small tapered keystone stands clear of the fan glass.
    top = spring + rise
    cap = top + (0.134 if door else 0.271) - (0.029 if rich else 0)
    key = [(-0.062, top + 0.004), (0.062, top + 0.004), (0.096, cap), (-0.096, cap)]
    front = [(x, -0.184, z) for x, z in key]
    back = [(x, 0.003, z) for x, z in key]
    parts.append(face("slate", front))
    for i in range(4):
        parts.append(face("slate", [front[i], front[i - 1], back[i - 1], back[i]]))
    if rich:
        parts += box("slate", -0.112, 0.112, -0.199, 0.004, cap, cap + 0.029)
    return parts


def head(radius, rise, spring, depth, casing, frame, colors, rich):
    """Make the curved returns, architrave, recessed frame and radial lights."""
    parts = []

    def arc(rx, rz, y):
        return [(x * rx, y, spring + z * rz) for x, z in ARC]

    def band(mat, outer, inner):
        for (p, q), (u, v) in zip(pairwise(outer), pairwise(inner)):
            parts.append(face(mat, [p, q, v, u]))

    # From the wall face inwards. The inner edge of the sash ends on the glass.
    glass = depth + 0.092
    rx, rz = radius - frame, rise - frame
    band("dark", arc(radius, rise, 0), arc(radius, rise, depth))
    band("pine", arc(radius, rise, depth), arc(rx, rz, depth))
    band("pine", arc(rx, rz, depth), arc(rx, rz, glass))
    if casing:
        a, b = radius + casing, rise + casing
        # Match the raised bead on the straight jambs at both spring points.
        front = -0.068 if rich else -0.045
        band("trim", arc(a, b, 0), arc(a, b, front))
        if rich:
            band("trim", arc(a, b, front), arc(a - 0.022, b - 0.022, front))
            a, b = a - 0.022, b - 0.022
            band("trim", arc(a, b, front), arc(a, b, -0.045))
        band("trim", arc(a, b, -0.045), arc(radius, rise, -0.045))
        band("trim", arc(radius, rise, -0.045), arc(radius, rise, 0))

    def ring(scale, y=glass):
        return arc(rx * scale, rz * scale, y)

    # Eight wedge lights meet a small half-round hub. The richer fan adds a
    # contrasting perimeter course and stands the leading proud of the panes.
    tints = TINTS[:colors] if colors else ("glass",)
    rim, hub = ring(1), ring(0.22)
    parts.append(face(tints[-1], hub))
    field = ring(0.83) if rich else rim
    for i in range(8):
        a, b = i * 3, i * 3 + 3
        band(tints[i % len(tints)], field[a : b + 1], hub[a : b + 1])
        if rich:
            band(tints[(i + 1) % len(tints)], rim[a : b + 1], field[a : b + 1])

    lead = "iron" if colors else "pine"
    front = glass - (0.025 if rich else 0.009)
    for i in range(3, 24, 3):
        x, z = ARC[i]
        # Tuck the inner ends of the radial bars under the hub moulding.
        width = min(0.011, 0.025 * min(rx, rz))

        def point(scale, sign, y, x=x, z=z, width=width):
            return (
                rx * x * scale - sign * z * width,
                y,
                spring + rz * z * scale + sign * x * width,
            )

        quad = [
            point(s, sign, front)
            for s, sign in ((0.22, -1), (1, -1), (1, 1), (0.22, 1))
        ]
        parts.append(face(lead, quad))
        if rich:
            for p, q in (quad[:2], quad[2:]):
                parts.append(
                    face(lead, [q, p, (p[0], glass, p[2]), (q[0], glass, q[2])])
                )

    for scale in [0.22, 0.83] if rich else [0.22]:
        section = min(0.042, 0.013 / min(rx, rz))
        a, b = scale + section, scale - section
        band(lead, ring(a, front - 0.002), ring(b, front - 0.002))
        if rich:
            band(lead, ring(a), ring(a, front - 0.002))
            band(lead, ring(b, front - 0.002), ring(b))
    return parts
