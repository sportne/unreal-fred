"""Reusable, recessed joinery. Wall faces are at y=0, indoors is +y."""

from hashlib import sha256

from storefronts.form import require
from storefronts.form_parts import box, face


def model(f, tag, faces, loc, yaw, paint):
    name = "joinery_" + sha256(repr(faces).encode()).hexdigest()[:12]
    f.parts.setdefault(name, faces)
    return f.put(tag, name, loc, yaw=yaw, paint=paint, solid=True)


def inset(width, height, *, step=False):
    """Close head and jamb returns between the real wall cut and the inset frame."""
    w, h = width / 2, height
    parts = [
        face("trim", [(-w, 0, 0), (-w, 0.196, 0), (-w, 0.196, h), (-w, 0, h)]),
        face("trim", [(w, 0.196, 0), (w, 0, 0), (w, 0, h), (w, 0.196, h)]),
        face("trim", [(-w, 0, h), (-w, 0.196, h), (w, 0.196, h), (w, 0, h)]),
    ]
    for x in (-w, w - 0.056):
        parts += box("trim", x, x + 0.056, 0.087, 0.196, 0, h)
    parts += box("trim", -w + 0.056, w - 0.056, 0.087, 0.196, h - 0.061, h)
    if step:
        parts += box("stone", -w - 0.016, w + 0.016, -0.070, 0.206, -0.034, 0.003)
    else:
        parts += box("trim", -w - 0.048, w + 0.048, -0.085, 0.205, -0.058, 0)
    return parts


def simple_leaf(j, height, rows):
    """One skin with recessed fields, omitting separate raised mouldings."""

    def quad(x0, x1, z0, z1, depth=0.132):
        return [(x0, depth, z0), (x1, depth, z0), (x1, depth, z1), (x0, depth, z1)]

    shell = box("door", -j, j, 0.132, 0.194, 0, height)
    surfaces = [part for part in shell if any(p[1] > 0.132 for p in part[1])]
    for a, b in ((-j, -j + 0.11), (-0.047, 0.047), (j - 0.11, j)):
        surfaces.append(face("door", quad(a, b, 0, height)))
    run = (height - 0.18) / rows
    for a, b in ((-j + 0.11, -0.047), (0.047, j - 0.11)):
        for i in range(rows):
            bottom, top = i * run, (i + 1) * run
            surfaces.append(face("door", quad(a, b, bottom, bottom + 0.10)))
            rim = quad(a, b, bottom + 0.10, top)
            field = quad(a + 0.019, b - 0.019, bottom + 0.119, top - 0.019, 0.156)
            for k in range(4):
                surfaces.append(
                    face("iron", [rim[k - 1], rim[k], field[k], field[k - 1]])
                )
            surfaces.append(face("door", field))
        surfaces.append(face("door", quad(a, b, height - 0.18, height)))
    return surfaces


def entry(f, tag, pos, yaw, spec):
    w, h = spec["width"], spec["top"]
    width, height = w - 0.112, h - 0.061
    door = spec.get("color", f.mat["leaf"])
    j = width / 2
    parts = inset(w, h, step=True)
    if spec.get("transom"):
        y = height - spec["transom"]
        parts += box("trim", -j, j, 0.078, 0.196, y, y + 0.064)
        parts += box("glass", -j, j, 0.17, 0.192, y + 0.064, height)
        for x in (-j / 3, j / 3):
            parts += box("trim", x - 0.013, x + 0.013, 0.127, 0.171, y + 0.064, height)
        height = y
    require(width >= 0.70 and 1.90 <= height <= 2.65, "Door leaf dimensions")
    # The cutout, glazing, rails and panels belong to the moving leaf.
    # The casing and transom stay outside its sweep.
    lite = spec.get("panes", 0)
    panel_top = 0.96 if lite else height
    if lite:
        m = j - 0.119
        parts += box("glass", -m, m, 0.165, 0.19, panel_top, height - 0.123)
        for x in (-j, m):
            parts += box("door", x, x + 0.119, 0.132, 0.194, panel_top, height)
        parts += box("door", -m, m, 0.132, 0.194, height - 0.123, height)
        for n in range(1, lite):
            x = -m + 2 * m * n / lite
            parts += box(
                "door", x - 0.014, x + 0.014, 0.141, 0.166, panel_top, height - 0.123
            )
        if lite == 2:
            for n in (1, 2):
                z = panel_top + (height - 0.123 - panel_top) * n / 3
                parts += box("door", -m, m, 0.142, 0.166, z - 0.014, z + 0.014)
    count = spec.get("panels", 2 if lite else 6)
    require(count in (2, 4, 6), "Use two columns of one, two or three panels")
    rows = count // 2
    if f.rich:
        stiles = [(-j, -j + 0.11), (-0.047, 0.047), (j - 0.11, j)]
        for a, b in stiles:
            parts += box("door", a, b, 0.132, 0.194, 0, panel_top)
        for a, b in [(-j + 0.11, -0.047), (0.047, j - 0.11)]:
            run = (panel_top - 0.18) / rows
            for i in range(rows):
                base = 0.10 + i * run
                parts += box("door", a, b, 0.132, 0.194, base - 0.10, base)
                parts += box("door", a, b, 0.16, 0.194, base, base + run - 0.10)
                parts += box(
                    "door",
                    a + 0.026,
                    b - 0.026,
                    0.146,
                    0.161,
                    base + 0.026,
                    base + run - 0.126,
                )
            parts += box("door", a, b, 0.132, 0.194, panel_top - 0.18, panel_top)
    else:
        parts += simple_leaf(j, panel_top, rows)
    x = j - 0.068
    parts += box("brass", x - 0.023, x + 0.023, 0.085, 0.135, 0.932, 1.057)
    if f.rich:
        parts += box("brass", x - 0.113, x + 0.023, 0.064, 0.092, 0.98, 1.012)
        parts += box("brass", x - 0.03, x + 0.03, 0.105, 0.135, 1.121, 1.184)
    return model(
        f,
        tag,
        parts,
        pos,
        yaw,
        {"door": door, "glass": "street_glass", "iron": door + "_shade"},
    )


def sash(f, tag, pos, yaw, w, h, pattern, paired=False):
    """A thin frame and a real return remain even on the light model."""
    panels = {"two_over_two": (2, 2), "six_over_one": (3, 1), "one_over_one": (1, 1)}
    require(
        pattern in panels and w > 0.46 and h > 0.62, "Unsupported residential window"
    )
    upper, lower = panels[pattern]
    trim = f.mat["sash"]
    if f.rich and not paired:
        part = {
            "two_over_two": "r9_sash",
            "six_over_one": "sf_six_over_one",
            "one_over_one": "sf_one_over_one",
        }[pattern]
        return f.put(
            tag,
            part,
            pos,
            (w / 1.12, 1, h / 1.65),
            yaw,
            {"trim": trim, "glass": "street_glass", "reflect": "street_glass"},
            True,
        )
    parts = inset(w, h)
    j, mid = w / 2 - 0.056, h / 2
    parts += box("trim", -j, j, 0.088, 0.19, mid - 0.029, mid + 0.029)
    parts += box("trim", -j, j, 0.093, 0.19, 0, 0.051)
    # A painted meeting rail, an inset upper and lower light and narrow glazing bars.
    for z, t, count, depth in [
        (0.051, mid - 0.029, lower, 0.187),
        (mid + 0.029, h - 0.061, upper, 0.16),
    ]:
        parts.append(
            face(
                "glass", [(-j, depth, z), (j, depth, z), (j, depth, t), (-j, depth, t)]
            )
        )

        def line(a, b, v, u, depth=depth):
            if f.rich:
                return box("trim", a, b, depth - 0.033, depth, v, u)
            y = depth - 0.018
            return [face("trim", [(a, y, v), (b, y, v), (b, y, u), (a, y, u)])]

        for k in range(1, count):
            x = -j + 2 * j * k / count
            parts += line(x - 0.013, x + 0.013, z, t)
        if count == 3:
            parts += line(-j, j, (z + t) / 2 - 0.013, (z + t) / 2 + 0.013)
    return model(f, tag, parts, pos, yaw, {"trim": trim, "glass": "street_glass"})
