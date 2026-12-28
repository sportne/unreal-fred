"""Porch joinery and covers. The modeller supplies a street-local landing plan."""

import math
from hashlib import sha256
from itertools import pairwise

from storefronts.form import edges, require
from storefronts.form_parts import box, face, roof_face, section

# A single shared profile for Light. Keep the tread at Z=1 and project
# the lip about 2 cm on a 31 cm step. The thin return catches a shadow.
TREAD = section([(0, 0), (1, 0), (1, 1), (-0.07, 1), (-0.07, 0.96), (0, 0.96)])


def place(f, tag, faces, mat, *, loc=(0, 0, 0), solid=False):
    """Content-addressed definitions, shared between repeated placements and fits."""
    key = "porch_" + sha256(repr(faces).encode()).hexdigest()[:12]
    f.parts[key] = faces
    paint = {"trim": mat}
    if any(s == "iron" for s, _, _ in faces):
        paint["iron"] = f.mat.get("porch_roof", f.mat["roof"])
    return f.put(tag, key, loc, paint=paint, solid=solid)


def loft(a, b):
    """Parallel caps, both in the winding order of the *first* exterior face."""
    out = [face("trim", a), face("trim", b[::-1])]
    for i in range(len(a)):
        out.append(face("trim", [a[i - 1], b[i - 1], b[i], a[i]]))
    return out


def slope(f, tag, mat, a, b, width, height):
    """A raking timber or rail with plumb ends."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    d = math.hypot(dx, dy)
    x, y = -dy * width / (2 * d), dx * width / (2 * d)
    u, v, z = (t - s for s, t in zip(a, b))
    foot = [(-x, -y, 0), (u - x, v - y, z), (u + x, v + y, z), (x, y, 0)]
    top = [(i, j, k + height) for i, j, k in foot]
    place(f, tag, loft(top, foot), mat, loc=a)


def _cover(f, tag, planes, ceiling=None):
    """Fold a single thick skin. Exposed edges have fascia, shared hips do not."""
    boundary, out = {}, []
    mat = f.mat.get("porch_roof", f.mat["roof"])

    def underside(p):
        return (*p[:2], p[2] - 0.11 if ceiling is None else ceiling)

    for polygon in planes:
        out.append(roof_face(polygon, mat))
        out.append(face("trim", [underside(p) for p in polygon[::-1]]))
        for a, b in edges(polygon):
            if (b, a) in boundary:
                del boundary[b, a]
            else:
                boundary[a, b] = True
    for a, b in boundary:
        p, q = [(*v[:2], v[2] - 0.026) for v in (a, b)]
        out.append(face("dark", [a, p, q, b]))
        out.append(face("trim", [p, underside(a), underside(b), q]))
    place(f, tag, out, f.mat["trim"], solid=True)


def _column(f, tag, x, y, foot, beam):
    """A slight entasis, square plinth and abacus. Extra rings only up close."""
    mat = f.mat["trim"]
    h = beam - foot
    for i, (z, t) in enumerate(((foot, foot + 0.095), (beam - 0.078, beam))):
        f.bar(f"{tag}/plate/{i}", mat, x - 0.181, x + 0.181, y - 0.181, y + 0.181, z, t)
    profile = [(0.138, 0.095), (0.111, h - 0.078)]
    if f.rich:
        profile = [
            (0.163, 0.095),
            (0.163, 0.14),
            (0.132, 0.176),
            (0.132, h * 0.33),
            (0.106, h - 0.301),
            (0.121, h - 0.292),
            (0.121, h - 0.266),
            (0.106, h - 0.259),
            (0.106, h - 0.193),
            (0.151, h - 0.138),
            (0.151, h - 0.078),
        ]
    n = 16 if f.rich else 8
    ring = [(math.cos(math.tau * i / n), math.sin(math.tau * i / n)) for i in range(n)]
    rings = [[(r * a, r * b, z) for a, b in ring] for r, z in profile]
    faces = [
        face("trim", [a[i - 1], a[i], b[i], b[i - 1]])
        for a, b in pairwise(rings)
        for i in range(n)
    ]
    place(f, tag + "/shaft", faces, mat, loc=(x, y, foot), solid=True)


def _balusters(f, tag, a, b, z):
    mat = f.mat.get("balustrade", f.mat["trim"])
    dx, dy = b[0] - a[0], b[1] - a[1]
    run, yaw = math.hypot(dx, dy), math.degrees(math.atan2(dy, dx))
    if run < 0.12:
        return
    for i, (h, t, d) in enumerate(((0.125, 0.191, 0.038), (0.751, 0.832, 0.05))):
        f.bar(f"{tag}/rail/{i}", mat, 0, run, -d, d, z + h, z + t, origin=a, yaw=yaw)
    n = max(1, round(run / (0.139 if f.rich else 0.18)))
    for i in range(n):
        u = run * (i + 0.5) / n
        f.bar(
            f"{tag}/spindle/{i}",
            mat,
            u - 0.021,
            u + 0.021,
            -0.021,
            0.021,
            z + 0.191,
            z + 0.751,
            origin=a,
            yaw=yaw,
        )
    if f.rich:
        f.bar(
            tag + "/cap",
            mat,
            0,
            run,
            -0.064,
            0.064,
            z + 0.832,
            z + 0.862,
            origin=a,
            yaw=yaw,
            mesh="sf_bead",
        )


def _stations(a, b):
    n = max(1, round((b - a) / 2.55))
    return [a + i * (b - a) / n for i in range(n + 1)]


def wrap(f, cfg, pts, beam, landing, run):
    """Turn a hipped canopy around a projecting bay and return to the side wall."""
    cut, left, _, right, end, _, corner, _ = pts
    l, r, y, t, step, s = left[0], right[0], right[1], end[1], corner[1], corner[0]
    require(l < cut[0] < s < r and y < step < 0 < t, "Reversed wrap outline")
    require(
        l <= run["left"] and run["right"] <= cut[0], "Stair misses the inset entrance"
    )
    mat = f.mat["trim"]
    # Ridge runs at the high wall. The return pitch meets the diagonal hip
    # exactly at the projected room corner, even with unequal deck depths.
    xl, xr, yf = l - 0.18, r + 0.18, y - 0.18
    z, rise = beam + 0.22, cfg.get("rise", 0.52)
    require(0.12 <= rise <= 1.2, "Porch rise")
    zc = z + rise * (step - yf) / -yf
    a, b, c = (xl, yf, z), (xr, yf, z), (s, step, zc)
    d = (min(cut[0] - 0.2, xl - 0.65 * yf), 0, z + rise)
    hip = cfg.get("hip_left", True)
    turn = (cut[0], step, zc)
    planes = [
        [a, b, c, turn],
        [a, turn, (cut[0], 0, z + rise), d if hip else (xl, 0, z + rise)],
        [b, (xr, t, z), (s, t, zc), c],
    ]
    if hip:
        planes.append([a, d, (xl, 0, z)])
    _cover(f, "porch/roof", planes, ceiling=beam + 0.125)
    # Keep all structural supports directly over the landing, with the
    # entrance fully clear even at the square capital and plinth.
    xc, yc = r - 0.21, y + 0.21
    xs = cfg.get(
        "posts",
        [
            x
            for x in _stations(l + 0.21, xc)
            if x <= run["left"] - 0.2 or x >= run["right"] + 0.2
        ],
    )
    ys = [yc, *cfg.get("side_posts", _stations(yc, t - 0.21)[1:])]
    require(
        len(xs) >= 2
        and len(ys) >= 2
        and abs(xs[-1] - xc) < 0.09
        and xs[0] >= l + 0.18
        and xs[-1] <= r - 0.18
        and ys[-1] <= t - 0.18
        and all(b - a >= 0.45 for line in (xs, ys) for a, b in pairwise(line)),
        "Wrap post layout",
    )
    require(
        all(x <= run["left"] - 0.19 or x >= run["right"] + 0.19 for x in xs),
        "Post blocks the entry stair",
    )
    xc = xs[-1]
    for i, (x, yy) in enumerate([*((x, yc) for x in xs), *((xc, v) for v in ys[1:])]):
        _column(f, f"porch/column/{i}", x, yy, landing, beam)
    for i, (p, q) in enumerate(
        (
            ((xs[0] - 0.123, yc), (xc + 0.123, yc)),
            ((xc, yc + 0.123), (xc, t)),
            ((xs[0], yc + 0.123), (xs[0], 0)),
            ((xc - 0.123, ys[-1]), (s, ys[-1])),
        )
    ):
        slope(f, f"porch/beam/{i}", mat, (*p, beam), (*q, beam), 0.246, 0.198)
        if f.rich:
            slope(
                f,
                f"porch/crown/{i}",
                mat,
                (*p, beam + 0.088),
                (*q, beam + 0.088),
                0.301,
                0.048,
            )
    if cfg.get("balustrade", True):
        # The stair opening is independent of bay widths.
        for i, (a, b) in enumerate(pairwise(xs)):
            if a < run["left"] < run["right"] < b:
                for j, (p, q, u) in enumerate(
                    (
                        (a + 0.102, run["left"] - 0.05, run["left"] - 0.05),
                        (run["right"] + 0.05, b - 0.102, run["right"] + 0.05),
                    )
                ):
                    tag = f"porch/gate/{j}"
                    f.bar(
                        tag,
                        mat,
                        u - 0.049,
                        u + 0.049,
                        yc - 0.049,
                        yc + 0.049,
                        landing,
                        landing + 0.914,
                    )
                    _balusters(f, tag, (p, yc), (q, yc), landing)
            else:
                _balusters(
                    f, f"porch/front/{i}", (a + 0.102, yc), (b - 0.102, yc), landing
                )
        for i, (a, b) in enumerate(pairwise(ys)):
            _balusters(
                f, f"porch/return/{i}", (xc, a + 0.102), (xc, b - 0.102), landing
            )
        _balusters(f, "porch/end", (xs[0], yc + 0.102), (xs[0], 0), landing)
        _balusters(f, "porch/back", (xc - 0.102, ys[-1]), (s, ys[-1]), landing)
    return {
        "peak": z + rise,
        "posts": [[x, yc] for x in xs] + [[xc, y] for y in ys[1:]],
    }


def side_cover(f, wall, a, b, offset, beam, rise, foot):
    """Separate gabled portico, ridge perpendicular to either end wall."""
    sign = 1 if offset > 0 else -1
    outer = wall + offset
    x, y, z = wall + offset + sign * 0.16, a - 0.16, beam + 0.215
    require(0.18 < rise <= 1.4, "Side gable rise")
    mid, end, peak = (a + b) / 2, b + 0.16, z + rise
    p, q = (x, mid, peak), (wall, mid, peak)
    planes = [[(x, y, z), p, q, (wall, y, z)], [p, (x, end, z), (wall, end, z), q]]
    _cover(f, "porch/side/roof", [p[::sign] for p in planes])
    xc = outer - sign * 0.19
    mat = f.mat["trim"]
    shoulder = z - 0.11 + rise * 0.16 / (mid - y)
    gable = [
        (a, beam + 0.1),
        (b, beam + 0.1),
        (b, shoulder),
        (mid, peak - 0.11),
        (a, shoulder),
    ]
    skin = loft(*[[(u, v, h) for v, h in gable[::sign]] for u in (outer, xc)])
    place(f, "porch/side/pediment", skin, mat)
    f.bar("porch/side/beam", mat, xc - 0.117, xc + 0.117, a, b, beam, beam + 0.10)
    for i, yy in enumerate((a + 0.19, b - 0.19)):
        _column(f, f"porch/side/post/{i}", xc, yy, foot, beam)
        slope(
            f,
            f"porch/side/header/{i}",
            mat,
            (xc, yy, beam),
            (wall, yy, beam),
            0.17,
            0.18,
        )
    return peak


def _square(f, tag, x, y, foot, top):
    mat = f.mat["trim"]
    f.bar(tag, mat, x - 0.091, x + 0.091, y - 0.091, y + 0.091, foot, top, solid=True)
    for i, (z, t) in enumerate(((foot, foot + 0.128), (top - 0.083, top))):
        f.bar(f"{tag}/plate/{i}", mat, x - 0.121, x + 0.121, y - 0.121, y + 0.121, z, t)
        if f.rich:
            f.bar(
                f"{tag}/collar/{i}",
                mat,
                x - 0.128,
                x + 0.128,
                y - 0.128,
                y + 0.128,
                z + 0.017,
                z + 0.049,
            )


def inset(f, cfg, left, foot, pier):
    """A second deck under the house eave. Leave the throat behind the pier open."""
    depth, eave, wall = cfg["inset_left"], cfg["inset_eave"], cfg["inset_end"]
    require(depth > 0.8 and left > 1.0 and eave > 2.1, "Inset porch dimensions")
    require(
        math.dist((pier[0] + 0.15, pier[1] + 0.15), (wall, 0)) >= 0.75,
        "Pier closes the connection to the inset deck",
    )
    mat = f.mat["trim"]
    _square(f, "porch/inset/post", 0.14, 0.14, foot, eave - 0.16)
    f.bar("porch/inset/beam", mat, 0, wall, 0.028, 0.252, eave - 0.16, eave)
    f.bar("porch/inset/return", mat, 0.028, 0.252, 0.252, depth, eave - 0.16, eave)
    # The house soffit ends at the original perimeter. Carry its underside
    # across the recessed room, from the beam tops to both receiving walls.
    ceiling = [(0, 0, eave), (0, depth, eave), (wall, depth, eave), (wall, 0, eave)]
    place(f, "porch/inset/soffit", [face("trim", ceiling)], mat)
    f.bar(
        "porch/inset/end", mat, left - 0.15, left - 0.05, 0.09, 0.19, foot, foot + 0.92
    )
    _balusters(f, "porch/inset/front", (0.23, 0.14), (left - 0.15, 0.14), foot)
    _balusters(f, "porch/inset/left", (0.14, 0.23), (0.14, depth), foot)


def metric(faces, tile):
    return [
        (slot, pts, [(u / tile[0], v / tile[1]) for u, v in uv])
        for slot, pts, uv in faces
    ]


def _gable_face(f, outline, front, back, mat):
    skin = loft(*[[(x, y, z) for x, z in outline] for y in (front, back)])
    place(
        f,
        "porch/pediment",
        metric(skin, (2.4, 1.92)),
        mat.removeprefix("d_"),
        solid=True,
    )


def _arch(f, cfg, l, r, y, beam, z, peak, foot, run):
    """Cut a segmental arch right through the gable face. Return its trim inward."""
    mat = f.mat["trim"]
    center = (l + r) / 2
    inset = cfg.get("inset_left")
    margin = 0.17 if inset else 0.265
    left, right = l + margin, r - margin
    require(
        left + 0.245 < run["left"] and run["right"] < right - 0.245,
        "Brick piers obstruct the stair",
    )
    spring = beam - 0.24
    h = cfg.get("arch_rise", min(0.62, 0.31 + (peak - z) * 0.42))
    half = center - left - (0.115 if inset else 0.172)
    require(0.19 < h < half and spring + h + 0.185 < peak, "Arch outside the gable")
    radius = (half * half + h * h) / (2 * h)
    n = 24 if f.rich else 12
    arc = []
    for i in range(n + 1):
        x = half * (2 * i / n - 1)
        top = spring + h + math.sqrt(radius**2 - x**2) - radius
        require(
            top + 0.108 < peak - (peak - z) * abs(x) / (center - l), "Arch hits rake"
        )
        arc.append((center + x, top))
    outline = [(l, z), (l, spring), *arc, (r, spring), (r, z), (center, peak)]
    _gable_face(f, outline, y, y + 0.26, f.mat.get("pediment", f.mat["front"]))
    # This band follows the void all the way down to the two capstones.
    band = [*arc, *((x, t + 0.097) for x, t in reversed(arc))]
    trim = loft(*[[(x, v, t) for x, t in band] for v in (y - 0.045, y)])
    place(f, "porch/archivolt", trim, mat)
    h, w = (0.46, 0.14) if inset else (spring - foot - 0.09, 0.208)
    pier = metric(box("trim", -w, w, -w, w, 0, h), (2.16, 1.92))
    v = y + (0.121 if inset else 0.21)
    for i, x in enumerate((left, right)):
        tag = f"porch/pier/{i}"
        place(f, tag, pier, f.mat.get("pier", "brick"), loc=(x, v, foot), solid=True)
        cap = w + (0.02 if inset else 0.037)
        f.bar(
            tag + "/cap",
            mat,
            x - cap,
            x + cap,
            v - cap,
            v + cap,
            foot + h,
            foot + h + 0.09,
        )
        f.bar(
            tag + "/beam", mat, x - 0.14, x + 0.14, y + 0.26, 0, beam - 0.079, z + 0.04
        )
        if inset:
            _square(f, tag + "/post", x, v, foot + h + 0.09, spring)
        elif f.rich:
            f.bar(
                tag + "/neck",
                f.mat.get("sill", "stone"),
                x - 0.229,
                x + 0.229,
                v - 0.229,
                v + 0.229,
                spring - 0.144,
                spring - 0.09,
            )
            f.bar(
                tag + "/plinth",
                f.mat.get("sill", "stone"),
                x - 0.235,
                x + 0.235,
                v - 0.235,
                v + 0.235,
                foot,
                foot + 0.132,
            )
        if cfg.get("balustrade", True) and not (inset and i == 0):
            _balusters(f, tag + "/side", (x, v + w), (x, 0), foot)
    return {
        "arch": [arc[0], arc[n // 2], arc[-1]],
        "spring": spring,
        "posts": [[p, v] for p in (left, right)],
    }


def gable(f, cfg, x, span, front, beam, landing, run):
    arch = cfg["kind"] == "arch"
    mat = f.mat["trim"]
    l, r = x - span / 2, x + span / 2
    rise = cfg.get("rise", 0.76 if arch else 0.46)
    require(
        0.2 <= rise <= 1.5 and span > cfg["width"] + 0.36, "Entrance gable dimensions"
    )
    eave = 0.19 if arch else 0.13
    a, b = l - eave, r + eave
    y = front + 0.055 if arch else -cfg.get("hood_depth", 0.88)
    edge, z, peak = y - eave, beam + 0.21, beam + 0.21 + rise
    _cover(
        f,
        "porch/roof",
        [
            [(a, edge, z), (x, edge, peak), (x, 0, peak), (a, 0, z)],
            [(x, edge, peak), (b, edge, z), (b, 0, z), (x, 0, peak)],
        ],
    )
    shoulder = z - 0.11 + rise * eave / (x - a)
    if arch:
        info = _arch(f, cfg, l, r, y, beam, shoulder, peak - 0.11, landing, run)
    else:
        info = {}
        _gable_face(
            f,
            [
                (l, beam + 0.123),
                (r, beam + 0.123),
                (r, shoulder),
                (x, peak - 0.11),
                (l, shoulder),
            ],
            y + 0.063,
            y + 0.152,
            mat,
        )
        f.bar("porch/soffit", mat, l, r, y, 0, beam, beam + 0.123)
        for i, u in enumerate((l + 0.105, r - 0.105)):
            require(
                abs(u - cfg["x"]) > cfg["width"] / 2 + 0.16, "Bracket overlaps casing"
            )
            tag = f"porch/bracket/{i}"
            f.bar(
                tag,
                mat,
                u - 0.082,
                u + 0.082,
                y + 0.039,
                0,
                beam - 0.61,
                beam,
                mesh="sf_bracket",
            )
            if f.rich:
                f.bar(
                    tag + "/foot",
                    mat,
                    u - 0.099,
                    u + 0.099,
                    -0.076,
                    0,
                    beam - 0.693,
                    beam - 0.60,
                    mesh="sf_bead",
                )
        if f.rich:
            f.bar(
                "porch/cyma",
                mat,
                l - 0.048,
                r + 0.048,
                y - 0.072,
                y,
                beam + 0.018,
                beam + 0.123,
                mesh="sf_ogee",
            )
    if f.rich:
        for i, u in enumerate((a, b)):
            slope(
                f,
                f"porch/rake/{i}",
                mat,
                (u, edge, z - 0.155),
                (x, edge, peak - 0.155),
                0.067,
                0.102,
            )
    return dict(info, peak=peak, span=span)
