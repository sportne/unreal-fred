"""Close the top of a street-local house at the fitted wall plate.

All lengths are in metres. Roof rise and break_rise start at cfg['eave'].
Dormer and stack tops are absolute local elevations relative to the landing.
Light and Detailed share the roof skin, attic openings and masonry.
"""

import math
from copy import copy, deepcopy
from itertools import pairwise

from storefronts import form, form_parts
from storefronts.form import edges, require

if __package__:
    from . import house_sites
    from . import roof_openings as attic
    from . import roof_planes as planes
else:
    import house_sites
    import roof_openings as attic
    import roof_planes as planes


def _lerp(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def _edge_profile(a, b, groups, vertices):
    """Retain every change of slope along the overhang, omitting flat splits."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    marks = {0, 1}
    for x, y in vertices:
        u, v = x - a[0], y - a[1]
        if abs(u * dy - v * dx) <= 1e-7:
            t = round((u * dx + v * dy) / (dx * dx + dy * dy), 10)
            if 0 < t < 1:
                marks.add(t)
    result = []
    for t in sorted(marks):
        h = planes.height(groups, _lerp(a, b, t))
        if len(result) >= 2:
            (u, p), (v, q) = result[-2:]
            if abs((h - p) * (v - u) - (q - p) * (t - u)) < 1e-9:
                result.pop()
        result.append((t, h))
    return result


def _gable(f, tag, a, b, z, p, q):
    """Use the wall kit's mapped rectangles and sloping panels up to the soffit."""
    side = form.side(a, b)
    mat = f.mat.get("attic", f.mat[side])
    run, yaw = math.dist(a, b), form.direction(a, b)
    low, high = min(p, q), max(p, q)
    if low > z + 1e-6:
        f.panel(tag + "/base", a, yaw, 0, run, z, low, mat)
    if high > low + 1e-6:
        mesh = "sf_rise" if p < q else "sf_fall"
        f.panel(tag + "/slope", a, yaw, 0, run, low, high, mat, mesh)


def _flush(faces, a, b, u, v, eave, profile):
    """The wall and fascia are collinear here but can have different lengths.

    At an inside corner the receiving wall continues under the adjacent
    overhang. At an outside corner only the fascia continues past the wall.
    """
    length = math.dist(u, v)

    def station(p):
        return sum((x - y) * (z - y) for x, y, z in zip(p, u, v)) / length**2

    start, end = station(a), station(b)
    left, right = (eave + h - planes.SEAT for _, h in (profile[0], profile[-1]))
    if start < -1e-7:
        yield a, u, left, left
    for (t, h), (w, k) in pairwise(profile):
        marks = [t, *(s for s in (start, end) if t + 1e-7 < s < w - 1e-7), w]
        for s, r in pairwise(marks):
            p, q = _lerp(u, v, s), _lerp(u, v, r)
            z, top = (eave + h + (k - h) * (i - t) / (w - t) for i in (s, r))
            if (s + r) / 2 < start:
                lo = hi = left
            elif (s + r) / 2 > end:
                lo = hi = right
            else:
                lo, hi = z - planes.SEAT, top - planes.SEAT
                yield p, q, lo, hi
            require(lo < z and hi < top, "Flush roof cuts adjacent soffit")
            faces.append(
                form_parts.face("trim", [(*p, lo), (*q, hi), (*q, top), (*p, z)])
            )
    if end > 1 + 1e-7:
        yield v, b, right, right


def _overhang(faces, a, b, u, v, eave, profile, rich):
    depths = [(0, 0), (0, 0.047), (0.1, 0.047)]
    if rich:
        depths += [
            (0.1, 0.059),
            (0.15, 0.076),
            (0.23, 0.088),
            (0.28, 0.105),
            (0.28, 0.123),
            (0.215, 0.133),
            (0.215, 0.15),
        ]
    depths += [(depths[-1][0], planes.SEAT), (1, planes.SEAT)]

    def section(station):
        t, h = station
        outer, inner = _lerp(u, v, t), _lerp(a, b, t)
        return [(*_lerp(outer, inner, d), eave + h - z) for d, z in depths]

    for start, end in pairwise(profile):
        left, right = section(start), section(end)
        for (p, q), (r, s) in zip(pairwise(left), pairwise(right)):
            # Sloping soffits along skewed walls can twist. Choose one diagonal.
            faces.append(form_parts.face("trim", [p, q, s]))
            faces.append(form_parts.face("trim", [p, s, r]))
        p, q = left[-1], right[-1]
        yield p[:2], q[:2], p[2], q[2]


def _rim(f, walls, ring, groups, cells, eave, spec):
    """Directly connect the roof perimeter to the matching wall perimeter.

    Interpolate between both mitres so every segment has a continuous return,
    even on skew walls. At a flush party wall the rake is in the wall plane.
    """
    vertices = {tuple(p) for poly, _ in cells for p in poly}
    faces = []
    pending = list(spec.get("end_windows", []))
    for i, ((a, b), (u, v)) in enumerate(zip(edges(walls), edges(ring), strict=True)):
        cuts = []
        for rec in list(pending):
            side, center, sill, w, h, vent, *pair = rec
            if side == form.side(a, b) and min(a[1], b[1]) < center < max(a[1], b[1]):
                pending.remove(rec)
                stations = (
                    [center]
                    if not pair
                    else [center - pair[0] / 2, center + pair[0] / 2]
                )
                cuts.extend((c, sill, w, h, vent) for c in stations)
        polygons = []
        profile = _edge_profile(u, v, groups, vertices)
        if abs((u[0] - a[0]) * (b[1] - a[1]) - (u[1] - a[1]) * (b[0] - a[0])) < 1e-7:
            sections = _flush(faces, a, b, u, v, eave, profile)
        else:
            sections = _overhang(faces, a, b, u, v, eave, profile, f.rich)
        for j, (p, q, z, t) in enumerate(sections):
            if cuts:
                polygons.append([(*p, eave), (*q, eave), (*q, t), (*p, z)])
            else:
                _gable(f, f"roof/edge/{i}/{j}", p, q, eave, z, t)
        if cuts:
            mat = f.mat.get("attic", f.mat[form.side(a, b)])
            attic.wall(
                f,
                f"edge/{i}",
                a,
                b,
                polygons,
                mat,
                2 if spec["kind"] == "hip" else 1,
                cuts,
            )
    require(not pending, "Attic end opening has no receiving wall")
    attic.place(f, "fascia", faces, {"trim": f.mat["cornice"]})


def _dormer(f, spec, eave, ring, groups, cells, rear):
    """Cut cheek to cheek. Unless a separate head is specified, extend the
    upper gambrel slope in one plane right to the dormer's projecting lip.
    """
    name = "rear_dormer" if rear else "dormer"
    rec = spec[name]
    sign = -1 if rear else 1
    l, r = rec["margin"], f.width - rec["margin"]
    y0, y1 = min(y for _, y in ring), max(y for _, y in ring)
    a = y1 - rec["setback"] if rear else rec["setback"]
    b = (y1 if rear else y0) + sign * spec["break_run"]
    lip = a - sign * 0.19
    base = eave + planes.height(groups, (l, a))
    peak = eave + (
        spec.get("rear_break_rise", spec["break_rise"]) if rear else spec["break_rise"]
    )
    ridge = spec.get("ridge", (y0 + y1) / 2)
    pitch = (eave + spec["rise"] - peak) / (ridge - b)
    head = rec.get("top", peak + pitch * (lip - b) - planes.SEAT)
    require(0 < l < r and (b - a) * sign > 0.35, "Dormer outside lower gambrel")
    require(base < head < peak - planes.SEAT, "Dormer head at gambrel break")
    cells = planes.cut(cells, (l, min(a, b), r, max(a, b)))
    wall = copy(f)
    finish = f.mat.get("dormer", f.mat.get("attic", f.mat["front"]))
    wall.mat = dict(f.mat, front=finish, rear=finish)
    windows = dict(rec["windows"])
    windows["sill"] += eave - base
    first, last = (r, l) if rear else (l, r)
    form.window_row(
        wall,
        "roof/" + name,
        1,
        "rear" if rear else "front",
        (first, a),
        (last, a),
        base,
        head,
        windows,
    )
    if windows.get("paired_shutters"):
        w, h, centers = windows["width"], windows["height"], windows["centers"]
        require(
            not rear and len(centers) % 2 == 0 and not windows.get("shutters"),
            "Pair dormer shutters",
        )
        for j, (x, y) in enumerate(zip(centers[::2], centers[1::2])):
            flap, gap = 0.48 * w, 0.5 * w + 0.072
            require(
                x - gap - flap > l and y + gap + flap < r,
                "Shutter crosses dormer cheek",
            )
            for k, pos in enumerate((x - gap - flap, y + gap)):
                mat = f.mat["shutter"]
                f.put(
                    f"roof/dormer/pair/{j}/shutter/{k}",
                    "shutter" if f.rich else "r9_shutter",
                    (pos, a, base + windows["sill"]),
                    (flap / (0.42 if f.rich else 0.39), 1, h / 1.65),
                    paint={"pine": mat, "dark": "dark"}
                    if f.rich
                    else {"iron": mat, "glass": mat},
                )

    pitch = (peak - head - planes.SEAT) / (b - lip)
    cap = (peak - eave - pitch * b, 0, pitch)
    cells.append(([(first, lip), (last, lip), (last, b), (first, b)], cap))
    faces = []
    for x, direction in ((first, -1), (last, 1)):
        cheek = [(x, a, base), (x, a, head), (x, b, peak)]
        if direction == 1:
            cheek.reverse()
        faces.append(
            (
                "cream",
                cheek,
                [[sign * direction * y / 2.4, z / 1.92] for _, y, z in cheek],
            )
        )
        side = [
            (x, lip, head),
            (x, lip, head + planes.SEAT),
            (x, b, peak),
            (x, a, head),
        ]
        faces.append(form_parts.face("trim", side if direction < 0 else side[::-1]))
    faces.append(
        form_parts.face(
            "trim",
            [
                (first, lip, head),
                (last, lip, head),
                (last, lip, head + planes.SEAT),
                (first, lip, head + planes.SEAT),
            ],
        )
    )
    faces.append(
        form_parts.face(
            "trim",
            [(first, lip, head), (first, a, head), (last, a, head), (last, lip, head)],
        )
    )
    attic.place(
        f, name + "/cheeks", faces, {"cream": finish, "trim": f.mat["cornice"]}, True
    )
    if f.rich:
        origin, yaw = (first, a), 180 if rear else 0
        for i, x in enumerate((-0.008, r - l - 0.096)):
            f.bar(
                f"roof/{name}/corner/{i}",
                f.mat["trim"],
                x,
                x + 0.104,
                -0.044,
                0,
                base,
                head,
                origin=origin,
                yaw=yaw,
            )
        f.bar(
            "roof/" + name + "/bed",
            f.mat["cornice"],
            0,
            r - l,
            -0.15,
            0,
            head - 0.074,
            head,
            origin=origin,
            yaw=yaw,
            mesh="sf_ogee",
        )
    return cells


def _stack(f, index, cfg, eave, cells):
    """A stepped brick shaft, supported at the street or let into the roof."""
    x, y, w, d, z, *foot = cfg
    require(len(foot) <= 1 and min(w, d) >= 0.36, "Chimney dimensions")
    tag = f"roof/chimney/{index}"
    l, r, a, b = x - w / 2, x + w / 2, y - d / 2, y + d / 2
    points = [(l, a), (r, a), (r, b), (l, b)]
    samples = [*points, (x, y), *(_lerp(p, q, 0.5) for p, q in edges(points))]
    heights = []
    for u, v in samples:
        hits = [
            planes.value(plane, (u, v))
            for poly, plane in cells
            if all(
                (j - i) * (v - p) - (q - p) * (u - i) >= -1e-8
                for (i, p), (j, q) in edges(poly)
            )
        ]
        require(hits or foot, "Chimney misses actual roof")
        if hits:
            heights.append(eave + max(hits))
        if foot and "grade_mm" in f.site:
            require(
                foot[0] <= house_sites.grade(f.site, u, v), "Floating exterior chimney"
            )
    require(heights, "Detached chimney")
    bottom = foot[0] if foot else min(heights) - 0.25
    require(
        bottom < min(heights) and z > max(heights) + 0.23, "Chimney support or height"
    )
    for i, (p, q) in enumerate(edges(points)):
        f.panel(
            f"{tag}/{i}",
            p,
            form.direction(p, q),
            0,
            math.dist(p, q),
            bottom,
            z - 0.15,
            "brick",
        )
    f.bar(
        tag + "/crown", "stone", l - 0.065, r + 0.065, a - 0.065, b + 0.065, z - 0.15, z
    )
    f.bar(tag + "/flue", "iron", l + 0.09, r - 0.09, a + 0.09, b - 0.09, z, z + 0.008)
    if f.rich:
        f.bar(
            tag + "/neck",
            "cedar",
            l - 0.036,
            r + 0.036,
            a - 0.036,
            b + 0.036,
            z - 0.23,
            z - 0.15,
        )


def add(f, cfg):
    """Fit the current roof to the same ordered outline used to place the walls."""
    spec, eave = cfg["roof"], cfg["eave"]
    walls = f.site["envelope"]
    ring, groups, cells = planes.layout(walls, spec, attic.aprons(spec, eave))
    _rim(f, walls, ring, groups, cells, eave, spec)
    for name in ("dormer", "rear_dormer"):
        if name in spec:
            require(spec["kind"] == "gambrel", "Band dormer requires a gambrel")
            cells = _dormer(f, spec, eave, ring, groups, cells, name == "rear_dormer")
    for i, dims in enumerate(spec.get("dormers", [])):
        cells = attic.dormer(f, i, dims, eave, cells)

    faces = []
    for polygon, plane in cells:
        pts = [(x, y, eave + planes.value(plane, (x, y))) for x, y in polygon]
        faces.append(form_parts.roof_face(pts, f.mat["roof"]))
    attic.place(f, "skin", faces, {"iron": f.mat["roof"]}, True)
    for i, stack in enumerate(spec.get("chimneys", [])):
        _stack(f, i, stack, eave, cells)
    f.design["roof"] = dict(deepcopy(spec), eave=eave, peak=eave + spec["rise"])
