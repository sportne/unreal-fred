"""Attic sash and louvres in real openings, including across a change of pitch."""

import math
from hashlib import sha256

from storefronts import form, form_parts
from storefronts.form import edges, require

if __package__:
    from . import roof_planes as planes
else:
    import roof_planes as planes


def place(f, tag, faces, paint, solid=False):
    mesh = "hr_" + sha256(repr(faces).encode()).hexdigest()[:12]
    f.parts[mesh] = faces
    f.put("roof/" + tag, mesh, (0, 0, 0), paint=paint, solid=solid)


def _vent(f, tag, loc, yaw, w, h):
    x, y, z = loc
    a, b = -w / 2, w / 2
    trim = f.mat["trim"]

    def bar(key, mat, *bounds):
        f.bar(tag + "/" + key, mat, *bounds, origin=(x, y), yaw=yaw)

    bar("back", "iron", a, b, 0.085, 0.101, z, z + h)
    for i, u in enumerate((a, b)):
        bar(f"jamb/{i}", trim, u - 0.031, u + 0.031, -0.022, 0.085, z, z + h)
    for i, t in enumerate((z, z + h)):
        bar(
            f"rail/{i}", trim, a - 0.032, b + 0.032, -0.044, 0.086, t - 0.028, t + 0.028
        )
    count = 8 if f.rich else 4
    for i in range(count):
        t = z + (i + 1) * h / (count + 1)
        bar(f"slat/{i}", trim, a + 0.03, b - 0.03, -0.006, 0.08, t - 0.011, t + 0.011)


def _sash(f, tag, side, level, center, loc, yaw, w, h):
    row = f.put(
        tag,
        "sf_six_over_one",
        loc,
        (w / 1.12, 1, h / 1.65),
        yaw,
        {"trim": f.mat["sash"]},
        True,
    )
    f.design["windows"].append(
        {
            "id": row["id"],
            "level": level,
            "side": side,
            "center": center,
            "loc": list(loc),
            "yaw": row["yaw"],
            "width": w,
            "height": h,
            "sill": loc[2],
            "pattern": "six_over_one",
        }
    )


def wall(f, tag, a, b, polygons, mat, level, openings=()):
    """Cut along local wall distance. Reuse the wall kit's global course origins."""
    axis = form.side(a, b)
    yaw, length = form.direction(a, b), math.dist(a, b)
    dx, dy = ((v - u) / length for u, v in zip(a, b))
    origin = a[0] * dx + a[1] * dy
    tile = 2.16 if mat in ("brick", "limewash") else 2.4

    def xyz(u, z):
        return (a[0] + u * dx, a[1] + u * dy, z)

    sections = []
    for pts in polygons:
        ring = [((x - a[0]) * dx + (y - a[1]) * dy, z) for x, y, z in pts]
        poly = [p for p, q in edges(ring) if math.dist(p, q) > 1e-7]
        if len(poly) > 2:
            sections.append(poly)
    for j, (center, sill, w, h, vent) in enumerate(openings):
        u = (center - a[0]) / dx if abs(dx) > abs(dy) else (center - a[1]) / dy
        require(0.45 < w < 2.5 and 0.7 < h < 2.6, "Attic sash dimensions")
        cuts = [(sill, w, h)]
        if vent:
            cuts.append((sill + h + vent - 0.245, 0.44, 0.49))
        for k, (z, width, height) in enumerate(cuts):
            opening = planes.rectangle((u - width / 2, z, u + width / 2, z + height))
            result, area = [], 0
            for polygon in sections:
                outside, inside = planes._subtract(polygon, opening)
                result.extend(outside)
                if inside:
                    area += sum(x * v - y * t for (x, y), (t, v) in edges(inside)) / 2
            require(
                abs(area - width * height) < 1e-6, f"Opening misses attic wall at {tag}"
            )
            sections = result
            if k:
                _vent(f, f"roof/{tag}/vent/{j}", xyz(u, z), yaw, width, height)
            else:
                _sash(
                    f,
                    f"roof/{tag}/opening/{j}",
                    axis,
                    level,
                    center,
                    xyz(u, z),
                    yaw,
                    width,
                    height,
                )
    faces = [
        (
            "cream",
            [xyz(*p) for p in poly],
            [[(origin + u) / tile, z / 1.92] for u, z in poly],
        )
        for poly in sections
    ]
    if faces:
        place(f, tag + "/wall", faces, {"cream": mat}, True)


def _frame(side, center, station):
    """A front or side dormer uses the same outward-facing elevation."""
    require(side in ("front", "left", "right"), "Unknown dormer side")
    return {
        "front": ((center, station), (1, 0), (0, 1)),
        "left": ((station, center), (0, -1), (1, 0)),
        "right": ((station, center), (0, 1), (-1, 0)),
    }[side]


def _slope(frame, height, pitch, inward=False):
    (x, y), right, deep = frame
    u, v = deep if inward else right
    return (height - pitch * (u * x + v * y), pitch * u, pitch * v)


def aprons(spec, eave):
    """The pitched apron below a forward pediment tapers into its two hips."""
    for side, kind, c, w, s, sill, *_ in spec.get("dormers", []):
        if kind == "pediment":
            frame = _frame(side, c, s)
            low = sill - eave - 0.38
            yield [
                _slope(frame, low, 0.49, True),
                _slope(frame, low, -0.50, True),
                _slope(frame, w / 2 + 0.20, 1),
                _slope(frame, w / 2 + 0.20, -1),
            ]


def dormer(f, index, dims, eave, cells):
    """Clip the cap into the host roof. Plumb returns follow the old surface
    at every intersection, including where a cheek crosses the hip.
    """
    side, kind, c, w, s, sill, head, peak, window = dims
    tag = f"dormer/{index}"
    require(kind in ("pediment", "hip", "gable") and w > window + 0.38, "Dormer shape")
    frame = _frame(side, c, s)
    origin, right, deep = frame
    half, rise = w / 2, peak - eave
    shoulder = head + 0.34 if kind == "hip" else peak - 0.8 * half
    require(sill < head < peak and shoulder < peak, "Dormer heights")
    pitch = (peak - shoulder) / half
    # A narrow gable has a correspondingly short ridge. Letting it run as
    # deep as a large pediment can expose its cheek again past a crossing hip.
    run = min(4, rise, w if kind == "gable" else 4)
    roof = [
        _slope(frame, rise, pitch),
        _slope(frame, rise, -pitch),
        _slope(frame, rise + 1.6 * run, -1.6, True),
    ]
    if kind == "hip":
        roof.append(_slope(frame, shoulder - eave, pitch, True))
    limits = [
        (_slope(frame, 0, -1, True), (0, 0, 0)),
        (_slope(frame, -half, -1), (0, 0, 0)),
        (_slope(frame, -half, 1), (0, 0, 0)),
    ]
    returns = []
    cells = list(planes.overlay(cells, roof, limits, returns))

    def point(u, v):
        return tuple(p + u * r + v * d for p, r, d in zip(origin, right, deep))

    ends = [
        (point(-half, 0), point(half, 0)),
        (point(-half, 1), point(-half, 0)),
        (point(half, 0), point(half, 1)),
    ]
    polygons = [[], [], []]
    for i, a, b, old, new in returns:
        polygons[i].append(
            [
                (*p, eave + planes.value(q, p))
                for p, q in ((a, old), (b, old), (b, new), (a, new))
            ]
        )
    span = sum(math.dist(p[0][:2], p[1][:2]) for p in polygons[0])
    require(abs(span - w) < 1e-6, f"Partial dormer front at {tag}")
    mat = f.mat.get("dormer", f.mat["front"])
    for i, (a, b) in enumerate(ends):
        cuts = [(c, sill, window, head - sill, 0)] if not i else []
        wall(f, f"{tag}/{i}", a, b, polygons[i], mat, 2, cuts)

    # Project a short rake over the face. Neither side of the lip is open.
    faces = []
    cap = shoulder if kind == "hip" else peak
    for u, v, z, t in ((-half, 0, shoulder, cap), (0, half, cap, shoulder)):
        a, b, p, q = [
            (*point(i, j), h)
            for i, j, h in ((u, -0.18, z), (v, -0.18, t), (u, 0, z), (v, 0, t))
        ]
        A, B, P, Q = [(*x[:2], x[2] - 0.155) for x in (a, b, p, q)]
        faces.append(form_parts.roof_face([a, b, q, p], f.mat["roof"]))
        faces.append(form_parts.face("trim", [a, A, B, b]))
        faces.append(form_parts.face("trim", [A, P, Q, B]))
        end = [p, P, A, a] if u else [b, B, Q, q]
        faces.append(form_parts.face("trim", end))
    place(f, tag + "/rake", faces, {"trim": f.mat["cornice"], "iron": f.mat["roof"]})
    return cells
