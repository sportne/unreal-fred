"""Original extrusions and door parts in the D kit's (slot, vertices, uv) format.

All placements face -Y. Section profiles are drawn in the YZ plane, with the
wall at Y=1. A leaf scales in X and Z only, with its real front surface at Y=0.
These parts can be inspected without importing Blender or its mathutils.
"""

import math


def face(slot, points):
    """Planar UVs. Only the unscaled roof surfaces carry tiled materials."""
    a, b, c = points[:3]
    u = [x - y for x, y in zip(b, a)]
    v = [x - y for x, y in zip(c, a)]
    n = [u[i - 2] * v[i - 1] - u[i - 1] * v[i - 2] for i in range(3)]
    if not math.hypot(*n) > 1e-10:
        raise ValueError(f"Degenerate face {slot} {points}")
    axis = max(range(3), key=lambda i: abs(n[i]))
    uv = [[x for i, x in enumerate(p) if i != axis] for p in points]
    return slot, points, uv


def roof_face(points, finish):
    """Metric U follows the eave. V climbs the slope at true distance."""
    slot, pts, uv = face("iron", points)
    if finish == "slate":
        a, b, c = points[:3]
        s, t = ([x - y for x, y in zip(p, a)] for p in (b, c))
        x, y, z = [s[i - 2] * t[i - 1] - s[i - 1] * t[i - 2] for i in range(3)]
        h = math.hypot(x, y)
        if h > 1e-10:
            n = math.hypot(h, z)
            uv = [[(v * x - u * y) / h, (w * h - (u * x + v * y) * z / h) / n] for u, v, w in points]
        uv = [[u / 2.4, v / 2] for u, v in uv]
    return slot, pts, uv


def section(profile, slot="trim", x0=0, x1=1):
    """Extrude a counterclockwise contour along X. Preserve the relief at both ends."""
    a = [(x0, y, z) for y, z in profile]
    b = [(x1, y, z) for y, z in profile]
    part = [face(slot, a[::-1]), face(slot, b)]
    for i in range(len(a)):
        part.append(face(slot, [a[i - 1], a[i], b[i], b[i - 1]]))
    return part


def box(slot, x0, x1, y0, y1, z0, z1):
    return section([(y0, z0), (y1, z0), (y1, z1), (y0, z1)], slot, x0, x1)


def folded_run(rise, height, width, coping=False):
    """A sloped cap or standing seam. Scale the run along X, preserve metal gauge."""
    if coping:
        profile = [
            (0, 0),
            (width, -0.022),
            (width, height - 0.028),
            (width + 0.009, height - 0.028),
            (width + 0.009, height),
            (0, height),
        ]
    else:
        profile = [(0, -0.002), (width, -0.002), (0.78 * width, height), (0.22 * width, height)]
    run = section(profile, slot="iron")
    return [(slot, [(x, y, z + rise * x) for x, y, z in pts], uv) for slot, pts, uv in run]


def glazed_leaf():
    """Actual opening between stiles, upper rail and a low recessed kick panel."""
    p = []
    a, b = 0.107, 0.893
    for l, r in ((0, a), (b, 1)):
        p.extend(box("door", l, r, 0, 0.061, 0, 1))
    for z, t in ((0, 0.067), (0.193, 0.242), (0.94, 1)):
        p.extend(box("door", a, b, 0, 0.061, z, t))
    p.extend(box("door", a, b, 0.014, 0.054, 0.067, 0.193))
    p.extend(box("glass", a, b, 0.029, 0.045, 0.242, 0.94))
    return p


def divided_sash(short=False, divided=True):
    """Match the R9 aperture. Divided top sash sits ahead of the lower light."""
    p = []
    w, h = 1.12, 0.86 if short else 1.65
    a, b = -w / 2, w / 2
    for x in (a, b - 0.012):
        p.extend(box("trim", x, x + 0.012, 0, 0.064, 0, h))
    for x in (a, b - 0.062):
        p.extend(box("trim", x, x + 0.062, 0.064, 0.20, 0, h))
    for x in (a - 0.045, b):
        p.extend(box("trim", x, x + 0.045, -0.024, 0.011, 0, h))
    p.extend(box("trim", a - 0.084, b + 0.084, -0.093, 0.206, -0.058, 0))
    p.extend(box("trim", a - 0.044, b + 0.044, -0.022, 0.20, h, h + 0.048))
    a, b = a + 0.062, b - 0.062
    p.extend(box("trim", a, b, 0.057, 0.20, 0, 0.065))
    p.extend(box("trim", a, b, 0.053, 0.20, h - 0.056, h))
    base, top = 0.065 if short else h * 0.5 + 0.032, h - 0.056
    if not short:
        p.extend(box("glass", a, b, 0.183, 0.20, 0.065, base - 0.066))
        p.extend(box("trim", a, b, 0.051, 0.20, base - 0.066, base))
    p.extend(box("reflect", a, b, 0.151, 0.173, base, top))
    if not divided:
        return p
    for j in (1, 2):
        x = a + j * (b - a) / 3
        p.extend(box("trim", x - 0.014, x + 0.014, 0.115, 0.153, base, top))
    z = (base + top) / 2
    p.extend(box("trim", a, b, 0.111, 0.153, z - 0.014, z + 0.014))
    return p


def pull():
    """U-shaped pull, fixed with two feet to the face of a stile."""
    p = []
    for z in (0, 0.254):
        p.extend(box("brass", -0.021, 0.021, -0.013, 0, z - 0.026, z + 0.026))
        p.extend(box("brass", -0.012, 0.012, -0.056, -0.013, z - 0.012, z + 0.012))
    # Smooth-looking octagonal grip. The central vertical length clears the door.
    ring = [
        (math.cos(i * math.pi / 4) * 0.014, math.sin(i * math.pi / 4) * 0.014 - 0.069) for i in range(8)
    ]
    lower, upper = ([(x, y, z) for x, y in ring] for z in (-0.027, 0.281))
    p.extend((face("brass", lower[::-1]), face("brass", upper)))
    for i in range(len(ring)):
        p.append(face("brass", [lower[i - 1], lower[i], upper[i], upper[i - 1]]))
    return p


def bracket():
    """Stepped corbel with a curved throat under the projecting crown."""
    p = section(
        [
            (1, 0),
            (1, 1),
            (0, 1),
            (0, 0.87),
            (0.095, 0.84),
            (0.095, 0.73),
            (0.18, 0.66),
            (0.31, 0.60),
            (0.41, 0.53),
            (0.52, 0.42),
            (0.58, 0.28),
            (0.58, 0.15),
            (0.66, 0.15),
            (0.66, 0.055),
            (0.73, 0),
        ],
        x0=0.1,
        x1=0.9,
    )
    p.extend(box("trim", 0, 1, 0.05, 0.998, 0.82, 0.966))
    p.extend(box("trim", 0.025, 0.975, 0.55, 0.998, 0.115, 0.18))
    return p


def library():
    """Do not include these in a transfer unless they are actually placed."""
    return {
        "sf_leaf": glazed_leaf(),
        "sf_six_over_one": divided_sash(),
        "sf_one_over_one": divided_sash(divided=False),
        "sf_six": divided_sash(True),
        "sf_pull": pull(),
        "sf_bracket": bracket(),
        "sf_ogee": section(
            [
                (1, 0),
                (1, 1),
                (0, 1),
                (0, 0.85),
                (0.1, 0.85),
                (0.15, 0.70),
                (0.25, 0.59),
                (0.42, 0.51),
                (0.55, 0.48),
                (0.70, 0.40),
                (0.79, 0.27),
                (0.8, 0.13),
                (0.8, 0),
            ]
        ),
        "sf_bead": section(
            [
                (1, 0),
                (1, 1),
                (0.41, 1),
                (0.16, 0.87),
                (0, 0.61),
                (0, 0.39),
                (0.16, 0.13),
                (0.41, 0),
            ]
        ),
        "sf_rise": [face("cream", [(0, 0, 0), (1, 0, 0), (1, 0, 1)])],
        "sf_fall": [face("cream", [(0, 0, 0), (1, 0, 0), (0, 0, 1)])],
    }
