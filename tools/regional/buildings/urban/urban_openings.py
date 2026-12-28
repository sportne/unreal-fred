"""Cut one directed wall and fit its windows and doors, in local metres.

X is distance along a -> b, +Y points inside. Z, top and the wall limits
are elevations. Depth measures from the wall face to the fixed frame.
The optional opening id belongs to the wall and survives reordering.

Each record supplies kind, x, width, z and top. A sash uses a SASH pattern.
Glass uses panes across and rows vertically. A door takes one or two leaves
and a sidelite width on each side, including its divider. On glass and doors,
transom is the distance from the head to the bottom of the transom rail.
Zero omits it. Round windows and paneled fanlight doors include the arch in
top. Their rise defaults to half the width. Stained colors repeat around
the fan. Set hood to True for an eyebrow or "pediment" for a peaked hood.
Use paneled for a solid leaf, or lights=[columns, rows] for divided glazing
over a recessed kick panel. The sidelites share its rows and have one fewer
column. All inserts use the host finishes unless individually overridden.
"""

import math
from itertools import pairwise

from residential import joinery
from storefronts import form
from storefronts.form import require
from storefronts.form_parts import box, face, glazed_leaf, pull
from urban import arched

SASH = {
    "one_over_one": ((1, 1), (1, 1)),
    "two_over_two": ((2, 1), (2, 1)),
    "six_over_one": ((3, 2), (1, 1)),
    "six_over_six": ((3, 2), (3, 2)),
}
ARCH = ("round", "fanlight")
ENTRY = ("door", "fanlight")
FRAME = 0.063


def _bar(slot, l, r, y, back, z, top, *, vertical=False):
    """A stile or rail butted at both ends. Leave off the buried faces."""
    quad = [(l, y, z), (r, y, z), (r, y, top), (l, y, top)]
    out = [face(slot, quad)]
    for i in (1, 3) if vertical else (0, 2):
        p, q = quad[i], quad[(i + 1) % 4]
        out.append(face(slot, [q, p, (p[0], back, p[2]), (q[0], back, q[2])]))
    return out


def _lights(parts, l, r, z, t, depth, nx, nz, bar, rich):
    """One unbroken pane behind the divisions keeps the reflections aligned."""
    require(
        type(nx) is int
        and type(nz) is int
        and nx >= 1
        and nz >= 1
        and (r - l) / nx > 0.1
        and (t - z) / nz > 0.1,
        "Narrow glazing or bad count",
    )
    parts.append(
        face("glass", [(l, depth, z), (r, depth, z), (r, depth, t), (l, depth, t)])
    )
    # Larger commercial mullions have a deeper profile than sash muntins.
    y = depth - (0.069 if bar > 0.04 else 0.031)
    for i in range(1, nx):
        x = l + (r - l) * i / nx
        parts += _bar("pine", x - bar / 2, x + bar / 2, y, depth, z, t, vertical=True)
        if rich and bar > 0.04:
            parts += _bar(
                "pine", x - 0.014, x + 0.014, y - 0.01, y, z, t, vertical=True
            )
    for j in range(1, nz):
        v = z + (t - z) * j / nz
        for i in range(nx):
            a = l + (r - l) * i / nx + (bar / 2 if i else 0)
            b = l + (r - l) * (i + 1) / nx - (bar / 2 if i + 1 < nx else 0)
            parts += _bar("pine", a, b, y, depth, v - bar / 2, v + bar / 2)
    if rich:
        # A narrow glazing stop against the frame.
        for x in (l, r - 0.016):
            parts += _bar(
                "pine", x, x + 0.016, depth - 0.021, depth, z, t, vertical=True
            )
        for v in (z, t - 0.016):
            parts += _bar(
                "pine", l + 0.016, r - 0.016, depth - 0.023, depth, v, v + 0.016
            )


def _shop_panel(parts, l, r, y, z, t, lights, rich, *, leaf=False):
    """Carry the door rails across both fixed sidelites at the same level."""
    nx, nz = lights
    slot = "door" if leaf else "pine"
    stile = 0.111 if leaf else 0.045
    a, b = l + stile, r - stile
    require(b - a > 0.14, "Narrow divided sidelite")
    low, high = z + 0.121, z + 0.26 * (t - z)
    for x in (l, b):
        parts += box(slot, x, x + stile, y, y + 0.061, z, t)
    for start, end in ((z, low), (high - 0.102, high), (t - 0.112, t)):
        parts += box(slot, a, b, y, y + 0.061, start, end)

    # Bevel down to the field between the bottom and middle rails.
    def edge(inset, depth):
        left, right = a + inset, b - inset
        base, top = low + inset, high - 0.102 - inset
        return [
            (left, depth, base),
            (right, depth, base),
            (right, depth, top),
            (left, depth, top),
        ]

    rim, field = edge(0, y), edge(0.022, y + 0.024)
    for i in range(4):
        parts.append(face(slot, [rim[i - 1], rim[i], field[i], field[i - 1]]))
    parts.append(face(slot, field))
    if rich:
        parts += box(
            slot, a + 0.044, b - 0.044, y + 0.012, y + 0.024, low + 0.044, high - 0.146
        )
    _lights(parts, a, b, high, t - 0.112, y + 0.037, nx, nz, 0.025, rich)


def _leaf(width, h, right, paneled, rich, lights, paired):
    """The pull and all fields belong to the moving leaf. Pivot at its hinge."""
    if paneled:
        j = width / 2
        parts = []
        # Ease the meeting stile back to a narrow shaded joint. Each half
        # of the bevel stays with its own hinged leaf.
        for slot, pts, _ in joinery.simple_leaf(j, h, 3):
            front = all(y == 0.132 for _, y, _ in pts)
            end = all(z == pts[0][2] for _, _, z in pts)
            converted = []
            for x, y, z in pts:
                if paired and x == j and y == 0.132:
                    edge, joint = (width - 0.009, 0, z), (width, 0.012, z)
                    if end:
                        converted.extend((edge, joint) if z else (joint, edge))
                    else:
                        converted.append(edge if front else joint)
                else:
                    converted.append((x + j, y - 0.132, z))
            parts.append(face(slot, converted))
        if paired:
            parts.append(
                face(
                    "dark",
                    [
                        (width - 0.009, 0, 0),
                        (width, 0.012, 0),
                        (width, 0.012, h),
                        (width - 0.009, 0, h),
                    ],
                )
            )
        if rich:
            run = (h - 0.18) / 3
            for a, b in ((0.11, j - 0.047), (j + 0.047, width - 0.11)):
                for i in range(3):
                    parts += box(
                        "door",
                        a + 0.043,
                        b - 0.043,
                        0.008,
                        0.024,
                        run * i + 0.143,
                        run * (i + 1) - 0.043,
                    )
    elif lights:
        parts = []
        _shop_panel(parts, 0, width, 0, 0, h, lights, rich, leaf=True)
    else:
        parts = [
            face(slot, [(x * width, y, z * h) for x, y, z in pts])
            for slot, pts, _ in glazed_leaf()
        ]
        plate = box("brass", 0.012, width - 0.012, -0.003, 0, 0.02, 0.099)
        # Keep only the outward face of the kick plate in Light.
        parts += plate if rich else [p for p in plate if all(y < 0 for _, y, _ in p[1])]
    x = width - (0.061 if lights else 0.069 if paneled else 0.054 * width)
    if rich:
        parts.extend(
            face(slot, [(u + x, y, z + 0.911) for u, y, z in pts])
            for slot, pts, _ in pull()
        )
    else:
        parts += box("brass", x - 0.016, x + 0.016, -0.052, 0, 0.91, 1.168)
    if right:
        parts = [
            face(slot, [(-x, y, z) for x, y, z in reversed(pts)])
            for slot, pts, _ in parts
        ]
    return parts


def _doors(f, tag, spec, loc, yaw, parts, jamb, head, depth):
    count = spec.setdefault("leaves", 2 if spec["kind"] == "fanlight" else 1)
    sl = spec.setdefault("sidelites", 0)
    require(
        type(count) == int and count in (1, 2) and (not sl or sl > 0.17),
        "Door divisions",
    )
    fanlight = spec["kind"] == "fanlight"
    paneled = fanlight or spec.get("paneled", False)
    require(not fanlight or count == 2, "Use a pair of paneled leaves below a fanlight")
    lights = spec.get("lights")
    if lights is not None:
        require(
            not paneled
            and isinstance(lights, (list, tuple))
            and len(lights) == 2
            and all(type(q) is int and q >= 1 for q in lights),
            "Divided door lights require [columns, rows] on a glazed leaf",
        )
    width = 2 * (jamb - sl) / count
    require(width >= 0.62 and head >= 1.85, f"Door clearance at {tag}")
    if sl:
        for l, r in ((-jamb, -jamb + sl - FRAME), (jamb - sl + FRAME, jamb)):
            x = r if l < 0 else l - FRAME
            parts.extend(
                _bar(
                    "pine", x, x + FRAME, depth, depth + 0.1, 0.003, head, vertical=True
                )
            )
            if lights:
                divisions = (max(1, lights[0] - 1), lights[1])
                _shop_panel(parts, l, r, depth + 0.021, 0.003, head, divisions, f.rich)
            else:
                parts.extend(_bar("pine", l, r, depth, depth + 0.1, 0.003, 0.155))
                _lights(parts, l, r, 0.155, head, depth + 0.092, 1, 1, 0.052, f.rich)
    color = spec.get("leaf", f.mat["leaf"])
    paint = {
        "door": color,
        "iron": color,
        "glass": spec.get("glazing", f.mat["glazing"]),
    }
    if lights:
        paint["pine"] = color
    spec.update(leaf_width=width, leaf_height=head - 0.003, leaf_ids=[])
    for k in range(count):
        pivot = (jamb - sl) * (1 if k else -1)
        point = form.transform((pivot, depth + 0.035, 0.003), loc, yaw)
        model = _leaf(width, head - 0.003, k == 1, paneled, f.rich, lights, count == 2)
        row = joinery.model(f, f"{tag}/leaf/{k}", model, point, yaw, paint)
        spec["leaf_ids"].append(row["id"])


def _casing(parts, r, casing, spring, arch, lintel, rich):
    """Extend the casing down both jambs and close its free ends."""
    for x in (-r - casing, r):
        parts += _bar("trim", x, x + casing, -0.045, 0, 0, spring, vertical=True)
        if rich:
            a = x if x < 0 else x + casing - 0.022
            parts += _bar(
                "trim", a, a + 0.022, -0.068, -0.045, 0, spring, vertical=True
            )
            parts.append(
                face(
                    "trim",
                    [
                        (a, -0.068, 0),
                        (a, -0.045, 0),
                        (a + 0.022, -0.045, 0),
                        (a + 0.022, -0.068, 0),
                    ],
                )
            )
    if not arch:
        projection = -0.068 if rich else -0.049
        parts += box(
            "trim", -r - casing, r + casing, projection, 0.004, spring, spring + casing
        )
        if rich and not lintel:
            parts += box(
                "trim",
                -r - 0.082,
                r + 0.082,
                -0.081,
                0.004,
                spring + casing,
                spring + casing + 0.025,
            )


def _frame(f, tag, spec, finish, loc, yaw):
    kind = spec["kind"]
    r, h, d = spec["width"] / 2, spec["height"], spec["depth"]
    door, arch = kind in ENTRY, kind in ARCH
    j = r - FRAME
    rise = spec.get("rise", 0)
    spring = h - rise
    hood = spec.get("hood", False)
    require(
        hood is False or (arch and (hood is True or hood == "pediment")),
        "An arched head accepts a curved hood or pediment",
    )
    casing = 0.072 if spec["casing"] else 0
    finish = finish.removeprefix("d_")
    trim = spec.get("trim", f.mat["trim"])
    paint = {
        "trim": trim,
        "pine": spec.get("sash", f.mat["sash"]),
        "stone": spec.get("sill", f.mat["sill"]),
        "dark": spec.get("reveal", trim if casing else "d_" + finish),
        "glass": spec.get("glazing", f.mat["glazing"]),
    }
    parts = [
        face("dark", [(-r, 0, 0), (-r, d, 0), (-r, d, spring), (-r, 0, spring)]),
        face("dark", [(r, d, 0), (r, 0, 0), (r, 0, spring), (r, d, spring)]),
    ]
    for x in (-r, j):
        parts += _bar("pine", x, x + FRAME, d, d + 0.10, 0, spring, vertical=True)
    if arch:
        stained = spec.get("stained", [])
        require(
            isinstance(stained, (tuple, list)) and len(stained) <= len(arched.TINTS),
            "Use up to eight stained glass colors",
        )
        paint.update(zip(arched.TINTS, stained))
        parts += arched.head(
            r,
            rise,
            spring,
            d,
            0 if hood is True else casing,
            FRAME,
            len(stained),
            f.rich,
        )
        if hood:
            paint["slate"] = spec.get("lintel_finish", f.mat["lintel"])
            if hood == "pediment":
                parts += arched.pediment(r, rise, spring, casing, f.rich)
            else:
                parts += arched.hood(r, rise, spring, door, f.rich)
    else:
        parts.append(face("dark", [(-r, 0, h), (-r, d, h), (r, d, h), (r, 0, h)]))
    head = spring - (0.091 if arch else FRAME)
    parts += _bar("pine", -j, j, d, d + 0.1, head, spring)
    if casing:
        end = spring - arched.IMPOST if hood is True else spring
        _casing(parts, r, casing, end, arch, spec.get("lintel"), f.rich)
    if spec.get("lintel"):
        base = h + casing
        paint["slate"] = spec.get("lintel_finish", f.mat["lintel"])
        parts += box("slate", -r - 0.106, r + 0.106, -0.087, 0.01, base, base + 0.137)
        if f.rich:
            parts += box(
                "slate", -r - 0.12, r + 0.12, -0.109, 0.01, base + 0.137, base + 0.164
            )

    transom = spec.get("transom", 0)
    if transom:
        low = h - transom
        require(kind in ("glass", "door") and low + FRAME < head, "Transom misfit")
        parts += _bar("pine", -j, j, d, d + 0.1, low, low + FRAME)
        _lights(
            parts,
            -j,
            j,
            low + FRAME,
            head,
            d + 0.092,
            spec.get("panes", 1),
            1,
            0.054,
            f.rich,
        )
        head = low
    if door:
        ext = max(casing, 0.014)
        parts += box("stone", -r - ext, r + ext, -0.055, d + 0.1, -0.036, 0.003)
        _doors(f, tag, spec, loc, yaw, parts, j, head, d)
    else:
        ext = max(casing, 0.045)
        parts += box("stone", -r - ext, r + ext, -0.087, d + 0.1, -0.067, 0)
        if f.rich:
            parts += box("stone", -r - ext, r + ext, -0.106, -0.087, -0.031, -0.004)
        parts += _bar("pine", -j, j, d, d + 0.1, 0, FRAME)
        if kind == "sash":
            pattern = spec.setdefault("pattern", "two_over_two")
            require(pattern in SASH, f"Unknown sash {pattern}")
            upper, lower = SASH[pattern]
            mid = h / 2
            parts += _bar("pine", -j, j, d - 0.009, d + 0.1, mid - 0.03, mid + 0.03)
            _lights(parts, -j, j, FRAME, mid - 0.03, d + 0.092, *lower, 0.024, f.rich)
            _lights(parts, -j, j, mid + 0.03, head, d + 0.067, *upper, 0.024, f.rich)
        else:
            nx = spec.setdefault("panes", 2 if arch else 1)
            nz = spec.setdefault("rows", 3 if arch else 1)
            _lights(
                parts,
                -j,
                j,
                FRAME,
                head,
                d + 0.092,
                nx,
                nz,
                0.032 if arch else 0.054,
                f.rich,
            )
    # The same reveal mesh can occur at many stations. Unfold a wall finish
    # around the corner, then let the instance supply the course offset.
    tiled = paint["dark"].startswith("d_")
    if tiled:
        for slot, pts, uv in parts:
            if slot != "dark":
                continue
            for i, (x, y, z) in enumerate(pts):
                if not arch and all(p[2] == h for p in pts):
                    uv[i] = [x, z - y]
                else:
                    above = max(0, z - spring) / rise if arch else 0
                    uv[i] = [x - y * x / r, z - y * above]
    row = joinery.model(f, tag, parts, loc, yaw, paint)
    if tiled:
        mat = paint["dark"].removeprefix("d_")
        tile = (2.16 if mat in ("brick", "limewash") else 2.4, 1.92)
        row["wall_uv"] = form.wall_uv(loc, yaw, (1, 1, 1), tile)
    return row


def place(f, key, spec, finish, point, yaw, side):
    """Fit an aperture in an already cut wall, including a gable or dormer.

    The caller owns the surrounding surfaces, including any spandrels.
    Point is the center of the cut at its base, on the exterior plane.
    """
    kind, w = spec["kind"], spec["width"]
    require(kind in ("glass", "sash", "door", *ARCH), f"Unknown opening at {key}")
    spec = dict(spec, height=round(spec["top"] - spec["z"], 6))
    d = spec.setdefault("depth", 0.095)
    spec.setdefault("casing", kind in ("sash", *ARCH))
    require(w > 0.23 and d > 0.025 and math.isfinite(d), f"Invalid frame at {key}")
    if kind in ARCH:
        rise = spec.setdefault("rise", w / 2)
        require(
            0.1 < rise < spec["height"] - 0.2 and not spec.get("lintel"),
            f"Arch misfit at {key}",
        )
        if kind == "fanlight":
            spec.setdefault(
                "stained", ["harbor_blue", "cherry", "porcelain_blue", "limestone"]
            )
    else:
        require(not spec.get("rise"), f"Rise on rectangular opening at {key}")
    row = _frame(f, key, spec, finish, point, yaw)
    spec.update(id=row["id"], loc=row["loc"], yaw=row["yaw"], side=side)
    f.design.setdefault("doors" if kind in ENTRY else "windows", []).append(spec)
    return spec


def remaining(a, b, low, high, blocked):
    """Subtract non-overlapping rectangles already clipped to this wall.

    Both a neighboring volume and a door can divide a wall into piers and
    bands. Merge equal spans vertically, preserving each surface just once.
    """
    levels = sorted({low, high, *(v for rect in blocked for v in rect[2:])})
    panels = []
    previous = {}
    for z, t in pairwise(levels):
        spans = sorted((l, r) for l, r, lo, hi in blocked if lo <= z and t <= hi)
        cursor, active = a, {}
        for l, r in [*spans, (b, b)]:
            require(l >= cursor - 1e-6, f"Overlapping wall cuts near {(l, z)}")
            if l > cursor + 1e-6:
                panel = previous.get((cursor, l))
                if panel is None:
                    panel = [cursor, l, z, t]
                    panels.append(panel)
                panel[3] = t
                active[cursor, l] = panel
            cursor = max(cursor, r)
        previous = active
    return panels


def add(f, tag, a, b, bottom, top, finish, openings, *, neighbors=()):
    """Cut the whole band at once, including stacked and staggered openings."""
    width, yaw = math.dist(a, b), form.direction(a, b)
    require(width > 0 and bottom < top, f"Empty wall at {tag}")
    cuts = []
    for i, item in enumerate(openings):
        key = f"{tag}/opening/{item.get('id', i)}"
        x, w, z, t = (item[k] for k in ("x", "width", "z", "top"))
        l, r = x - w / 2, x + w / 2
        require(
            0 <= l < r <= width and bottom <= z < t <= top,
            f"Opening outside wall at {key}",
        )
        cuts.append((l, r, z, t, key, item))
    # Subtract the adjacent rooms together with the actual openings. A tall
    # window can straddle the roofline of a lower wing beside it. It cannot
    # run through the wing itself. remaining checks both kinds of overlap.
    panels = remaining(0, width, bottom, top, [*neighbors, *(cut[:4] for cut in cuts)])
    for i, (l, r, z, t) in enumerate(panels):
        f.panel(f"{tag}/panel/{i}", a, yaw, l, r, z, t, finish)
    f.design.setdefault("doors", [])
    for l, r, z, t, key, item in cuts:
        point = form.transform((item["x"], 0, z), (*a, 0), yaw)
        spec = place(f, key, item, finish, point, yaw, form.side(a, b))
        if spec["kind"] in ARCH:
            if "urban_spandrels" not in f.parts:
                f.parts["urban_spandrels"] = arched.corners()
            f.panel(
                key + "/spandrels",
                a,
                yaw,
                l,
                r,
                t - spec["rise"],
                t,
                finish,
                "urban_spandrels",
            )
