"""Intersecting gables and stepped parapets. Coordinates are in building metres.

Roof rise starts at the wall plate. A gable's ridge follows +Y by default.
Set axis to "x" to run it across the street elevation. Loft centres are in
building coordinates, sill heights above the plate. Returns are measured in
from the front corners. List abutting edges in flush to suppress projections.

For a +Y ridge, wing=[far_x, near_y, far_y, ridge_y] adds a right arm.
For a +X ridge, rear_start and rear_ridge describe a crossing roof to the
back of the box. The optional bay=[left, right, front_y, eave_z, pitch]
extends towards the street. A flat roof can follow a rectilinear outline.
"""

import math
from copy import copy, deepcopy
from hashlib import sha256
from itertools import pairwise

from residential import house_roofs, roof_openings, roof_planes
from storefronts import form, form_parts, sites
from storefronts.form import edges, require
from urban import cupola, urban_openings

SIDES = ("front", "right", "rear", "left")
NORMAL = dict(zip(SIDES, [(0, -1), (1, 0), (0, 1), (-1, 0)]))


def _mesh(f, tag, faces, paint, solid=False):
    key = "ur_" + sha256(repr(faces).encode()).hexdigest()[:12]
    f.parts[key] = faces
    f.put(tag, key, (0, 0, 0), paint=paint, solid=solid)


def _molding(points, sides, profile, coping=False):
    """Sweep (outward distance, elevation) round exposed edges with mitres.

    Adjacent runs share a section at the corner. Cap a free end square.
    The invisible face against the receiving wall is left off.
    """
    directions = [form.side(p, q) for p, q in edges(points)]

    def end(p, side, neighbor):
        nx, ny = NORMAL[side]
        dx, dy = NORMAL[neighbor] if neighbor in sides else (0, 0)
        return [(p[0] + d * (nx + dx), p[1] + d * (ny + dy), z) for d, z in profile]

    for i, (a, b) in enumerate(edges(points)):
        side = directions[i]
        if side not in sides:
            continue
        previous, following = directions[i - 1], directions[(i + 1) % len(points)]
        left, right = end(a, side, previous), end(b, side, following)
        if previous not in sides:
            yield form_parts.face("trim", left)
        if following not in sides:
            yield form_parts.face("trim", right[::-1])
        if coping:  # The roof skin already covers the foot of the parapet.
            left, right = left[:-1], right[:-1]
        require(
            all(
                sum((q[j] - p[j]) * (b[j] - a[j]) for j in (0, 1)) > 0
                for p, q in zip(left, right)
            ),
            "Cornice folded at inside corner",
        )
        for (p, q), (r, s) in zip(pairwise(left), pairwise(right)):
            yield form_parts.face("trim", [p, r, s, q])


def _cornice(f, tag, points, top, available, spec):
    sides = spec.get("sides", ["front"])
    require(set(sides) <= set(SIDES), "Unknown cornice side")
    sides = set(sides) & available
    if not sides:
        return
    d, h = spec.get("depth", 0.36), spec.get("height", 0.48)
    n = spec.get("brackets", 0)
    require(0.1 <= d <= 1 and 0.12 <= h <= 1.5, "Cornice dimensions")
    require(type(n) is int and n >= 0, "Cornice bracket count")
    # Lower bead, flat frieze, ogee and a deep ledge. Keep the same principal
    # projections when the finer shadow lines are omitted in the light model.
    profile = [(0, 0), (0.38, 0), (0.38, 0.1), (0.25, 0.1)]
    if f.rich:
        profile += [
            (0.25, 0.14),
            (0.31, 0.16),
            (0.32, 0.19),
            (0.25, 0.2),
            (0.25, 0.51),
            (0.36, 0.51),
            (0.36, 0.55),
            (0.46, 0.60),
            (0.65, 0.64),
            (0.75, 0.68),
            (0.79, 0.75),
            (0.79, 0.77),
        ]
    else:
        profile += [(0.25, 0.56), (0.78, 0.77)]
    profile += [(1, 0.77), (1, 1), (0, 1)]
    trim = f.mat["cornice"]
    outline = [(x * d, top + (z - 1) * h) for x, z in profile]
    _mesh(f, tag, list(_molding(points, sides, outline)), {"trim": trim})
    for i, (a, b) in enumerate(edges(points)):
        if form.side(a, b) not in sides or not n:
            continue
        length = math.dist(a, b)
        require(length >= 0.32 * n, "Cornice brackets too close")
        for j in range(n):
            x = length / 2 if n == 1 else 0.16 + (length - 0.32) * j / (n - 1)
            f.bar(
                f"{tag}/{i}/bracket/{j}",
                trim,
                x - 0.094,
                x + 0.094,
                -0.91 * d,
                -0.25 * d,
                top - 0.8 * h,
                top - 0.23 * h,
                origin=a,
                yaw=form.direction(a, b),
                mesh="sf_bracket" if f.rich else "molding",
            )


def _equipment(f, tag, cells, z, spec, fan=False):
    """An estimated housing on a low curb, with a recessed-looking intake."""
    x, y, w, d, h = spec
    require(min(w, d) > 0.4 and h > 0.32, "Equipment dimensions")
    l, a, r, b = x - w / 2, y - d / 2, x + w / 2, y + d / 2
    try:
        free = roof_planes.cut(cells, (l - 0.25, a - 0.25, r + 0.25, b + 0.25))
    except ValueError as exc:
        raise ValueError(f"{tag} overlaps a parapet or another unit") from exc
    f.bar(tag + "/curb", "iron", l + 0.04, r - 0.04, a + 0.04, b - 0.04, z, z + 0.12)
    f.bar(tag + "/housing", "zinc", l, r, a, b, z + 0.12, z + h, solid=True)
    if f.rich and fan:
        # Reuse the top grille across the bank of smaller condenser housings.
        if "ur_grille" not in f.parts:
            angles = [i * math.tau / 12 for i in range(12)]
            ring = [(0.39 * math.cos(t), 0.39 * math.sin(t), 0.012) for t in angles]
            grille = [form_parts.face("iron", ring)]
            for a, b in edges(ring):
                grille.append(form_parts.face("iron", [a, (*a[:2], 0), (*b[:2], 0), b]))
            for v in (-0.21, 0, 0.21):
                lobe = math.sqrt(0.39**2 - v**2)
                grille.append(
                    form_parts.face(
                        "trim",
                        [
                            (-lobe, v - 0.014, 0.018),
                            (lobe, v - 0.014, 0.018),
                            (lobe, v + 0.014, 0.018),
                            (-lobe, v + 0.014, 0.018),
                        ],
                    )
                )
            f.parts["ur_grille"] = grille
        f.put(
            tag + "/grille",
            "ur_grille",
            (x, y, z + h),
            (w, d, 1),
            paint={"trim": "zinc"},
        )
    elif f.rich:
        f.bar(
            tag + "/lid",
            "stone",
            l - 0.02,
            r + 0.02,
            a - 0.02,
            b + 0.02,
            z + h - 0.04,
            z + h + 0.014,
        )
        f.bar(
            tag + "/intake",
            "iron",
            l + 0.08,
            r - 0.08,
            a - 0.01,
            a,
            z + 0.17,
            z + h - 0.08,
        )
        for i in range(1, 5):
            t = z + 0.17 + (h - 0.25) * i / 5
            f.bar(
                f"{tag}/slat/{i}",
                "zinc",
                l + 0.08,
                r - 0.08,
                a - 0.03,
                a - 0.01,
                t - 0.007,
                t + 0.007,
            )
    return free


def _plant_deck(f, tag, eave, cells, rec):
    """Sink a level condenser deck into one pitch, lining all four cuts.

    Retain the deck in the skin for height checks. Keep it out of the
    standing-seam runs and size the repeated units for the available slots.
    """
    l, a, r, b = rec["box"]
    z, count = rec["z"], rec["count"]
    require(type(count) is int and count > 0 and l < r and a < b, "Plant deck layout")
    tests = roof_planes.rectangle(rec["box"])
    slopes = {s for poly, s in cells if roof_planes._subtract(poly, tests)[1]}
    require(len(slopes) == 1, "Plant deck crosses a valley or ridge")
    (plane,) = slopes
    cut = roof_planes.cut(cells, rec["box"])
    points = [(l, a), (r, a), (r, b), (l, b)]
    levels = [eave + roof_planes.value(plane, p) for p in points]
    require(eave <= z < min(levels) - 0.09, "Plant deck breaks through eave")
    returns = []
    for (p, q), (s, t) in zip(edges(points), edges(levels)):
        returns.append(
            form_parts.face("iron", [(*p, s), (*q, t), (*q, t - 0.08), (*p, s - 0.08)])
        )
        returns.append(
            form_parts.face("trim", [(*p, s - 0.08), (*q, t - 0.08), (*q, z), (*p, z)])
        )
    _mesh(f, tag + "/lining", returns, {"iron": "zinc", "trim": "iron"}, True)
    width, depth = r - l, b - a
    step = max(width, depth) / count
    size = min(min(width, depth) - 0.52, step - 0.52, 0.96)
    require(size > 0.4, "Too many units for plant deck")
    floor = [(points, None)]
    for i in range(count):
        x = l + (step * (i + 0.5) if width > depth else width / 2)
        y = a + (step * (i + 0.5) if width <= depth else depth / 2)
        unit = [x, y, size, size, rec.get("height", 0.96)]
        floor = _equipment(f, f"{tag}/unit/{i}", floor, z, unit, fan=True)
    _, deck, uv = form_parts.roof_face([(*p, z) for p in points], f.mat["roof"])
    return cut, ("zinc", deck, uv)


def _flat(f, tag, box, eave, spec, flush):
    parapet = spec.get("parapet", 0.42)
    require(parapet == 0 or 0.08 <= parapet <= 2, "Parapet height")
    exposed = set(SIDES) - flush
    roof = f.mat["roof"]
    x, y, r, b = box
    points = spec.get("outline", [(x, y), (r, y), (r, b), (x, b)])
    require(
        len(points) >= 4 and all(x <= u <= r and y <= v <= b for u, v in points),
        "Flat roof bounds",
    )
    for a, b in edges(points):
        require(
            (a[0] == b[0]) != (a[1] == b[1]) and math.dist(a, b) > 0.48,
            "Flat roof requires rectilinear outline",
        )
    cells = [(tri, None) for tri in sites._triangles(points)]
    skin = [form_parts.roof_face([(*p, eave) for p in tri], roof) for tri, _ in cells]
    _mesh(f, tag + "/skin", skin, {"iron": roof}, True)
    top = eave + parapet
    if parapet and exposed:
        for i, (a, b) in enumerate(edges(points)):
            side = form.side(a, b)
            if side in exposed:
                f.panel(
                    f"{tag}/parapet/{i}",
                    a,
                    form.direction(a, b),
                    0,
                    math.dist(a, b),
                    eave,
                    top - 0.045,
                    f.mat[side],
                )
        # The coping turns down on the roof side to close the parapet.
        cap = [
            (0, top - 0.045),
            (0.034, top - 0.045),
            (0.034, top),
            (-0.22, top),
            (-0.22, top - 0.045),
            (-0.18, top - 0.045),
            (-0.18, eave),
            (0, eave),
        ]
        _mesh(
            f,
            tag + "/coping",
            list(_molding(points, exposed, cap, True)),
            {"trim": f.mat["cornice"]},
        )
    _cornice(
        f,
        tag + "/cornice",
        points,
        top - (0.06 if parapet else 0),
        exposed,
        spec.get("cornice", {}),
    )
    for i, unit in enumerate(spec.get("equipment", [])):
        cells = _equipment(f, f"{tag}/equipment/{i}", cells, eave, unit)
    return eave, max([top] + [eave + u[4] for u in spec.get("equipment", [])])


def _line(axis, low, high, rise):
    """Plane starting at the eave, extrapolated through the ridge."""
    require(abs(high - low) > 0.36, "Ridge too near eave")
    slope = (rise - roof_planes.SEAT) / (high - low)
    return (
        roof_planes.SEAT - slope * low,
        slope if axis == 0 else 0,
        slope if axis else 0,
    )


def _slopes(box, spec, flush):
    """Intersect a primary gable with an optional T wing at the same height.

    Each cross roof is limited to the far slope of the host. Its third plane
    falls faster than the host past the shared peak so no valley reappears
    through the opposite slope.
    """
    x, y, r, b = box
    axis = spec.get("axis", "y")
    rise, d = spec["rise"], spec.get("overhang", 0.23)
    require(axis in ("x", "y") and rise > roof_planes.SEAT, "Gable axis or rise")
    wing, rear = spec.get("wing"), spec.get("rear_start")
    require(not wing or axis == "y", "Right wing requires a Y ridge")
    require((rear is not None) == ("rear_ridge" in spec), "Incomplete rear ridge")
    require(rear is None or (axis == "x" and y < rear < b), "Rear wing bounds")
    points = [(x, y), (r, y)]
    if wing:
        right, start, end, cross = wing
        require(r < right and y < start < cross < end < b, "Side wing bounds")
        points.extend([(r, start), (right, start), (right, end), (r, end)])
    points += [(r, b), (x, b)]
    ring = roof_planes.outline(points, d, flush)
    (l, a), (u, _), (_, v) = ring[0], ring[1], ring[-1]
    if axis == "y":
        c = spec.setdefault("ridge", (x + r) / 2)
        require(x < c < r, "Ridge outside gable")
        groups = [[_line(0, l, c, rise), _line(0, u, c, rise)]]
        ridges = [((c, a), (c, v))]
        if wing:
            groups.append(
                [
                    _line(1, ring[2][1], cross, rise),
                    _line(1, ring[4][1], cross, rise),
                    _line(0, (l + c) / 2, c, rise),
                ]
            )
            ridges.append(((c, cross), (ring[3][0], cross)))
    else:
        limit = b if rear is None else rear
        c = spec.setdefault("ridge", (y + limit) / 2)
        require(y < c < limit, "Ridge outside gable")
        groups = [
            [_line(1, a, c, rise), _line(1, v if rear is None else rear, c, rise)]
        ]
        ridges = [((l, c), (u, c))]
        if rear is not None:
            cross = spec["rear_ridge"]
            require(x < cross < r, "Rear ridge outside gable")
            groups.append(
                [
                    _line(0, l, cross, rise),
                    _line(0, u, cross, rise),
                    _line(1, (a + c) / 2, c, rise),
                ]
            )
            ridges.append(((cross, c), (cross, v)))
    cells = [
        (triangle, (roof_planes.SEAT, 0, 0)) for triangle in sites._triangles(ring)
    ]
    for group in groups:
        cells = list(roof_planes.overlay(cells, group))
    return points, ring, groups, ridges, cells


def _oculus(f, tag, xyz, u, z, radius, wall, spec):
    """Fill the four corners outside the circular cut. Return to recessed glass."""
    count = 32
    circle = [
        (math.cos(i * math.tau / count), math.sin(i * math.tau / count))
        for i in range(count)
    ]
    rim = [(u + radius * x, z + radius * y) for x, y in circle]
    square = [
        (u + radius * x / max(abs(x), abs(y)), z + radius * y / max(abs(x), abs(y)))
        for x, y in circle
    ]
    for i in range(count):
        polygon = [square[i - 1], square[i], rim[i], rim[i - 1]]
        wall.append([p for p, q in edges(polygon) if math.dist(p, q) > 1e-8])

    def ring(r, depth):
        return [xyz(u + r * x, z + r * y, depth) for x, y in circle]

    section = [(radius + 0.108, 0), (radius + 0.108, -0.065)]
    if f.rich:
        section += [
            (radius + 0.08, -0.065),
            (radius + 0.072, -0.088),
            (radius + 0.049, -0.088),
        ]
    section += [(radius - 0.02, -0.065), (radius - 0.026, 0.14)]
    faces = []
    for a, b in pairwise([ring(*p) for p in section]):
        for i in range(count):
            faces.append(form_parts.face("trim", [a[i - 1], a[i], b[i], b[i - 1]]))
    faces.append(form_parts.face("glass", ring(*section[-1])))
    _mesh(
        f,
        tag + "/oculus",
        faces,
        {"trim": f.mat["trim"], "glass": spec.get("glazing", f.mat["glazing"])},
    )
    if spec.get("cross"):
        # The back of the inset cross meets the pane, behind the reveal.
        clear = radius - 0.026
        f.parts["ur_oculus_cross"] = list(
            cupola.cross(lambda x, y, t: (x, y, t - 0.5), closed=False)
        )
        f.put(
            tag + "/oculus/cross",
            "ur_oculus_cross",
            xyz(u, z, 0.074),
            (0.58 * clear, 0.066, 1.52 * clear),
            paint={"trim": f.mat["trim"]},
        )


def _openings(f, tag, a, b, eave, sections, rows, oculus, ridge):
    """Cut each sash even when a cluster crosses the line below the peak."""
    side, yaw, length = form.side(a, b), form.direction(a, b), math.dist(a, b)
    dx, dy = ((v - u) / length for u, v in zip(a, b))
    origin = a[0] * dx + a[1] * dy
    mat = f.mat.get("attic", f.mat[side]).removeprefix("d_")

    def xyz(u, z, depth=0):
        return (a[0] + dx * u - dy * depth, a[1] + dy * u + dx * depth, z)

    cells = []
    for p, q, z, t in sections:
        l, r = math.dist(a, p), math.dist(a, q)
        polygon = [(l, eave), (r, eave), (r, t), (l, z)]
        poly = [u for u, v in edges(polygon) if math.dist(u, v) > 1e-7]
        if len(poly) > 2:
            cells.append((poly, None))

    # Check the projected casings against each other as well as the rake.
    available = cells

    def cut(u, z, w, h, horizontal, vertical):
        nonlocal available, cells
        require(z - vertical >= eave, "Sill or casing below gable")
        l, r = u - w / 2, u + w / 2
        try:
            available = roof_planes.cut(
                available,
                (l - horizontal, z - vertical, r + horizontal, z + h + vertical),
            )
        except ValueError as exc:
            raise ValueError(f"Opening or casing outside clear gable at {tag}") from exc
        cells = roof_planes.cut(cells, (l, z, r, z + h))

    for i, row in enumerate(rows):
        w, h = row["width"], row["height"]
        pattern = row.get("pattern", "glass" if "panes" in row else "two_over_two")
        require(0.35 <= w <= 2.5 and 0.45 <= h <= 3 and row["centers"], "Loft sash")
        z = eave + row["sill"]
        for j, c in enumerate(row["centers"]):
            u = (c - a[0]) / dx if dx else (c - a[1]) / dy
            cut(u, z, w, h, 0.083, 0.10)
            rec = {
                "kind": "sash",
                "x": u,
                "station": c,
                "z": z,
                "top": z + h,
                "width": w,
                "level": row.get("level", 1),
                "pattern": pattern,
                "sash": row.get("sash", f.mat["sash"]),
                "casing": True,
            }
            if pattern in ("six", "nine"):
                rec.update(kind="glass", panes=3, rows=2 if pattern == "six" else 3)
            elif pattern == "glass":
                require("panes" in row and "rows" in row, "Incomplete loft grid")
                rec.update(kind="glass", panes=row["panes"], rows=row["rows"])
            urban_openings.place(
                f, f"{tag}/row/{i}/opening/{j}", rec, mat, list(xyz(u, z)), yaw, side
            )
    if oculus:
        r, z, u = oculus["radius"], eave + oculus["center"], ridge - a[0]
        require(0.16 <= r <= 1.6, "Oculus radius")
        cut(u, z - r, 2 * r, 2 * r, 0.11, 0.11)
    wall = [poly for poly, _ in cells]
    if oculus:
        _oculus(f, tag, xyz, u, z, r, wall, oculus)
    tile = 2.16 if mat in ("brick", "limewash") else 2.4
    faces = [
        (
            "cream",
            [xyz(*p) for p in poly],
            [[(origin + u) / tile, z / 1.92] for u, z in poly],
        )
        for poly in wall
    ]
    _mesh(f, tag + "/wall", faces, {"cream": mat}, True)


def _returns(f, tag, a, b, eave, length, depth, flush):
    """Carry the rake back over a short flat cornice at each shoulder."""
    w, yaw = math.dist(a, b), form.direction(a, b)
    require(0.12 <= length < w / 2, "Gable return length")
    trim = f.mat["cornice"]
    i = SIDES.index(form.side(a, b))
    for j in (0, 1):
        if SIDES[(i - 1 + 2 * j) % 4] in flush:
            continue
        l, r = (w - length, w + depth) if j else (-depth, length)
        key = f"{tag}/return/{j}"
        f.bar(
            key + "/shelf", trim, l, r, -depth, 0, eave - 0.13, eave, origin=a, yaw=yaw
        )
        f.bar(
            key + "/bed",
            trim,
            l,
            r,
            -0.72 * depth,
            0,
            eave - 0.31,
            eave - 0.13,
            origin=a,
            yaw=yaw,
            mesh="sf_ogee" if f.rich else "molding",
        )
        if f.rich:
            f.bar(
                key + "/bead",
                trim,
                l,
                r,
                -0.31 * depth,
                0,
                eave - 0.345,
                eave - 0.31,
                origin=a,
                yaw=yaw,
                mesh="sf_bead",
            )


def _rake(faces, a, b, u, v, eave, profile, rich):
    """Only the two mitres extend past the wall. A ridge or valley between
    them returns square to its true station, even on an asymmetric roof.
    """

    def station(t):
        if t == 0:
            return a, u
        if t == 1:
            return b, v
        p = tuple(x + t * (y - x) for x, y in zip(u, v))
        return tuple(x if x == y else z for x, y, z in zip(a, b, p)), p

    for (start, low), (end, high) in pairwise(profile):
        p, outer_p = station(start)
        q, outer_q = station(end)
        require(
            sum((q[j] - p[j]) * (b[j] - a[j]) for j in (0, 1)) > 0,
            "Ridge outside wall below overhang",
        )
        yield from house_roofs._overhang(
            faces, p, q, outer_p, outer_q, eave, [(0, low), (1, high)], rich
        )


def _rim(f, tag, eave, spec, flush, points, ring, groups, cells):
    """Use the same mitres and wall seat as the residential roof assembler."""
    vertices = {tuple(p) for poly, _ in cells for p in poly}
    faces = []
    pending = list(spec.get("loft", []))
    sides = spec.get("return_sides", ["front"])
    require(set(sides) <= set(SIDES), "Unknown return side")
    for i, ((a, b), (u, v)) in enumerate(zip(edges(points), edges(ring), strict=True)):
        side = form.side(a, b)
        key = f"{tag}/edge/{i}"
        profile = house_roofs._edge_profile(u, v, groups, vertices)
        if i == 0 and spec.get("bay"):
            # Only the outer portions of the host eave meet the projecting bay.
            l, r = spec["bay"][:2]
            for left, right, p, q in [
                (a, (l, a[1]), u, (l, u[1])),
                ((r, b[1]), b, (r, v[1]), v),
            ]:
                list(
                    house_roofs._overhang(
                        faces, left, right, p, q, eave, profile, f.rich
                    )
                )
            continue
        if side in flush:
            sections = list(house_roofs._flush(faces, a, b, u, v, eave, profile))
        else:
            sections = list(_rake(faces, a, b, u, v, eave, profile, f.rich))
        if max(z for _, z in profile) <= roof_planes.SEAT + 1e-7:
            continue
        rows = [row for row in pending if row["side"] == side]
        for row in rows:
            pending.remove(row)
        roundel = spec.get("oculus") if i == 0 else None
        if rows or roundel:
            _openings(f, key, a, b, eave, sections, rows, roundel, spec["ridge"])
        else:
            for j, (p, q, z, t) in enumerate(sections):
                house_roofs._gable(f, f"{key}/{j}", p, q, eave, z, t)
        if side in sides and side not in flush and spec.get("returns"):
            _returns(f, key, a, b, eave, spec["returns"], spec["overhang"], flush)
    require(not pending, "Loft has no gable end")
    _mesh(f, tag + "/fascia", faces, {"trim": f.mat["cornice"]})


def _shed(f, tag, box, eave, spec, cells, rec=None):
    """A shallow cap dies into the existing slope. Follow it with both cheeks.

    The long central projection has its own room below the cap. Ordinary
    dormers start on the roof and have an inserted sash or pair of sashes.
    """
    x, y, r, _ = box
    bay = rec is None
    if bay:
        l, right, station, base, pitch = spec["bay"]
        require(
            x < l < right < r and station < y - spec["overhang"] and base > eave,
            "Bay bounds",
        )
        center, half, side = (l + right) / 2, (right - l) / 2, "front"
        head = base
    else:
        side, center = rec["side"], rec["center"]
        count, w, gap = (
            rec.get("count", 1),
            rec.get("width", 0.85),
            rec.get("gap", 0.18),
        )
        pitch, inset = rec.get("pitch", 0.12), rec.get("inset", 0.5)
        require(
            side in ("front", "left", "right")
            and inset > 0
            and type(count) is int
            and count in (1, 2, 3)
            and gap >= 0.166,
            "Dormer layout",
        )
        station = {"front": y + inset, "left": x + inset, "right": r - inset}[side]
        half = (count * w + (count - 1) * gap) / 2 + 0.21
        sill, h = eave + rec.get("sill", 1.02), rec.get("height", 1.53)
        head = sill + h + 0.16
    frame = roof_openings._frame(side, center, station)
    origin, across, inward = frame

    def point(u, v):
        return tuple(a + u * b + v * c for a, b, c in zip(origin, across, inward))

    ridge = spec["ridge"] if side == "front" else spec.get("rear_ridge", spec["ridge"])
    reach = (ridge - station) * (-1 if side == "right" else 1)
    require(0 <= pitch <= 0.65 and reach > 0.3, "Shed pitch or reach")
    lip = 0.18
    # A finite limit at the ridge keeps a cheek from reappearing beyond it.
    slope = roof_openings._slope
    cap = slope(frame, head + roof_planes.SEAT - eave, pitch, True)
    limits = [
        (slope(frame, h0, k, along), (0, 0, 0))
        for h0, k, along in (
            (0, -1, True),
            (-half, -1, False),
            (-half, 1, False),
            (-reach, 1, True),
        )
    ]
    returns = []
    cells = list(roof_planes.overlay(cells, [cap], limits, returns))
    faces, front = [], []

    def height(plane, p):
        return eave + roof_planes.value(plane, p)

    def cheek(p, q, z, t):
        pts = [(*p, z), (*q, t), (*q, height(cap, q)), (*p, height(cap, p))]
        pts = [a for a, b in edges(pts) if math.dist(a, b) > 1e-7]
        faces.append(form_parts.face("cream", pts))

    for i, p, q, old, _ in returns:
        require(i != 3, f"Shed fails to meet main slope at {tag}")
        if i == 0:
            front.append((p, q, height(old, p), height(old, q)))
        elif bay:
            marks = (
                [p, (p[0], y), q] if min(p[1], q[1]) < y < max(p[1], q[1]) else [p, q]
            )
            for a, b in pairwise(marks):
                if (a[1] + b[1]) / 2 < y:
                    cheek(a, b, base, base)
                else:
                    cheek(a, b, height(old, a), height(old, b))
        else:
            cheek(p, q, height(old, p), height(old, q))

    p, q = point(-half, 0), point(half, 0)
    mat = f.mat.get("dormer", f.mat["trim"])
    if bay:
        seam = y - spec["overhang"]
        l, right = (p[0], seam), (q[0], seam)
        cells.append(([p, q, right, l], cap))
        cheek(l, p, base, base)
        cheek(q, right, base, base)
    else:
        span = sum(math.dist(a, b) for a, b, _, _ in front)
        require(
            abs(span - half * 2) < 1e-6, f"Missing or overlapping dormer front at {tag}"
        )
        base = front[0][2]
        require(
            all(abs(v - base) < 1e-6 for _, _, z, t in front for v in (z, t)),
            "Shed across valley",
        )
        centers = [center + (i - (count - 1) / 2) * (w + gap) for i in range(count)]
        row = dict(
            rec,
            centers=centers,
            sill=sill - base,
            height=h,
            width=w,
            level=rec.get("level", 3),
        )
        frame_fit = copy(f)
        frame_fit.mat = dict(f.mat, attic=mat)
        _openings(frame_fit, tag, p, q, base, [(p, q, head, head)], [row], None, ridge)
    # A continuous roof lip with visible rake ends, front fascia and soffit.
    l, right = point(-half, -lip), point(half, -lip)
    cells.append(([l, right, q, p], cap))
    top = [(*a, height(cap, a)) for a in (l, right, q, p)]
    bottom = [(a, b, z - roof_planes.SEAT) for a, b, z in top]
    faces.append(form_parts.face("trim", bottom[::-1]))
    for j in (0, 1, 2):
        faces.append(
            form_parts.face("trim", [top[j - 1], bottom[j - 1], bottom[j], top[j]])
        )
    _mesh(f, tag + "/cheeks", faces, {"trim": f.mat["cornice"], "cream": mat}, True)
    if f.rich:
        f.bar(
            tag + "/bed",
            f.mat["cornice"],
            0,
            half * 2,
            -lip * 0.63,
            0,
            head - 0.08,
            head,
            origin=p,
            yaw=form.direction(p, q),
            mesh="sf_ogee",
        )
    return cells


def _tower(f, tag, eave, spec, groups, cells, ridges):
    unit = spec["cupola"]
    (x, y), (_, end) = ridges[0]
    half, h = unit["width"] / 2, unit["height"]
    center = (x, spec["box"][1] + unit["setback"])
    a, b = center[1] - half, center[1] + half
    require(
        spec.get("axis", "y") == "y"
        and half > 0.25
        and h > 1
        and a > y + 0.04
        and b < end - 0.04,
        "Cupola bounds",
    )
    bounds = x - half, a, x + half, b
    peak = eave + spec["rise"]

    def surface(p):
        return eave + roof_planes.height(groups, p)

    require(
        all(
            abs(surface((x + s, y)) - surface((x + s, t))) < 1e-6
            for s in (-half, half)
            for t in (a, b)
        ),
        "Cupola crosses a valley",
    )
    faces = list(cupola.skirt(bounds, peak, h, surface))
    _mesh(f, tag + "/seat", faces, {"trim": f.mat["trim"], "iron": f.mat["roof"]}, True)
    cupola.add(f, tag + "/lantern", unit, center, peak)
    unit["center"] = list(center)
    ridges[:1] = [((x, y), (x, a)), ((x, b), (x, end))]
    return roof_planes.cut(cells, bounds)


def _metal(f, tag, eave, spec, cells, ridges, groups):
    """Lay the seams across each roof slope. Join spans split by triangulation."""
    pitch = spec.get("seam_pitch", 0)
    require(not pitch or 0.25 <= pitch <= 0.95, "Standing seam pitch")
    if not pitch:
        return
    paint = {"iron": f.mat["roof"]}
    for i, (a, b) in enumerate(ridges):
        # Fold both edges down to their own pitch. In the section's local
        # coordinates positive Y faces left when looking along the ridge.
        axis = 2 if a[1] == b[1] else 1
        group = next(g for g in groups if g[0][axis])
        left, right = [abs(p[axis]) for p in group[:2]]
        if axis == 1:
            left, right = right, left
        profile = [
            (-0.086, -0.086 * left - 0.002),
            (0, -0.002),
            (0.086, -0.086 * right - 0.002),
            (0.086, 0.03 - 0.086 * right),
            (0, 0.046),
            (-0.086, 0.03 - 0.086 * left),
        ]
        key = "ur_ridge_" + sha256(repr(profile).encode()).hexdigest()[:12]
        f.parts[key] = form_parts.section(profile, slot="iron")
        f.put(
            f"{tag}/ridge/{i}",
            key,
            (*a, eave + spec["rise"]),
            (math.dist(a, b), 1, 1),
            form.direction(a, b),
            paint,
        )
    if not f.rich:
        return
    slopes = {}
    for poly, plane in cells:
        slopes.setdefault(plane, []).append(poly)
    for i, (plane, polys) in enumerate(slopes.items()):
        axis = int(abs(plane[1]) > abs(plane[2]))
        span = [p[axis] for poly in polys for p in poly]
        lo, hi = min(span), max(span)
        count = max(1, round((hi - lo) / pitch))
        for j in range(1, count):
            station = lo + (hi - lo) * j / count
            segments = []
            for poly in polys:
                hits = []
                for p, q in edges(poly):
                    a, b = p[axis], q[axis]
                    if min(a, b) <= station < max(a, b):
                        t = (station - a) / (b - a)
                        hits.append(p[1 - axis] * (1 - t) + q[1 - axis] * t)
                if hits:
                    segments.append((min(hits), max(hits)))
            merged = []
            for a, b in sorted(segments):
                if merged and a <= merged[-1][1] + 1e-7:
                    merged[-1] = merged[-1][0], max(b, merged[-1][1])
                else:
                    merged.append((a, b))
            for k, (a, b) in enumerate(merged):
                if b - a < 0.24:
                    continue
                length = b - a - 0.14
                x, y = (
                    (a + 0.07, station - 0.012) if axis else (station + 0.012, a + 0.07)
                )
                z = eave + roof_planes.value(plane, (x, y))
                rise = round(length * plane[2 - axis], 6)
                key = f"ur_seam_{rise}"
                if key not in f.parts:
                    f.parts[key] = form_parts.folded_run(rise, 0.03, 0.024)
                f.put(
                    f"{tag}/seam/{i}/{j}/{k}",
                    key,
                    (x, y, z),
                    (length, 1, 1),
                    0 if axis else 90,
                    paint,
                )


def add(f, tag, box, eave, spec):
    """Fit an independently tagged wing. All detail tiers share the same skin."""
    x, y, r, b = box
    require(x < r and y < b and all(math.isfinite(v) for v in [*box, eave]), "Roof box")
    spec = dict(deepcopy(spec), tag=tag, box=list(box), eave=eave)
    f = copy(f)
    f.mat = {**f.mat, **spec.get("finishes", {})}
    flush = set(spec.get("flush", []))
    require(flush <= set(SIDES), "Unknown flush side")
    if spec["kind"] == "flat":
        peak, top = _flat(f, tag, box, eave, spec, flush)
    else:
        require(spec["kind"] == "gable", "Unknown urban roof")
        spec.setdefault("overhang", 0.23)
        require(
            not spec.get("oculus") or spec.get("axis", "y") == "y",
            "Oculus requires a front gable",
        )
        points, ring, groups, ridges, cells = _slopes(box, spec, flush)
        _rim(f, tag, eave, spec, flush, points, ring, groups, cells)
        peak = top = eave + spec["rise"]
        if "bay" in spec:
            require(
                spec.get("axis") == "x" and "front" not in flush,
                "Front bay needs a transverse roof",
            )
            cells = _shed(f, tag + "/bay", box, eave, spec, cells)
        for i, rec in enumerate(spec.get("dormers", [])):
            cells = _shed(f, f"{tag}/dormer/{i}", box, eave, spec, cells, rec)
        if "cupola" in spec:
            cells = _tower(f, tag + "/cupola", eave, spec, groups, cells, ridges)
            top += spec["cupola"]["height"]
        roof = f.mat["roof"]
        paint, faces = {"iron": roof}, []
        if "plant_deck" in spec:
            cells, deck = _plant_deck(
                f, tag + "/plant", eave, cells, spec["plant_deck"]
            )
            faces.append(deck)
            paint["zinc"] = f.mat.get("deck", "membrane")
        faces.extend(
            form_parts.roof_face(
                [(*p, eave + roof_planes.value(plane, p)) for p in poly],
                roof,
            )
            for poly, plane in cells
        )
        _mesh(f, tag + "/skin", faces, paint, True)
        _metal(f, tag, eave, spec, cells, ridges, groups)
    spec.update(peak=peak, top=top)
    f.design.setdefault("roofs", []).append(spec)
