"""Original shared housing parts in metres. Local -Y faces the street."""

from finishes import TILE
from layout import SIZE, transform
from mathutils import Vector


def tex(mat, pts):
    a, b, c = map(Vector, pts[:3])
    n = (b - a).cross(c - a)
    if n.length_squared < 1e-15:
        raise ValueError((mat, pts))
    u, v = TILE.get(mat, (1, 1))
    if abs(n.z) > max(abs(n.x), abs(n.y)):
        return [(x / u, y / v) for x, y, z in pts]
    if abs(n.y) > abs(n.x):
        return [(x / u, z / v) for x, y, z in pts]
    return [(y / u, z / v) for x, y, z in pts]


class Part(list):
    def face(self, m, *pts):
        self.append((m, pts, tex(m, pts)))

    def box(self, m, x1, x2, y1, y2, z1, z2):
        assert x2 > x1 and y2 > y1 and z2 > z1, (m, x1, x2, y1, y2, z1, z2)
        a, b, c, d, e, f, g, h = (
            (x1, y1, z1),
            (x2, y1, z1),
            (x2, y2, z1),
            (x1, y2, z1),
            (x1, y1, z2),
            (x2, y1, z2),
            (x2, y2, z2),
            (x1, y2, z2),
        )
        for pts in [
            (a, b, f, e),
            (b, c, g, f),
            (c, d, h, g),
            (d, a, e, h),
            (e, f, g, h),
            (a, d, c, b),
        ]:
            self.face(m, *pts)

    def beam(self, m, x1, x2, y1, y2, z1, z2, t):
        a, b, c, d, e, f, g, h = (
            (x1, y1, z1 - t),
            (x2, y1, z1 - t),
            (x2, y2, z2 - t),
            (x1, y2, z2 - t),
            (x1, y1, z1),
            (x2, y1, z1),
            (x2, y2, z2),
            (x1, y2, z2),
        )
        for pts in [
            (a, b, f, e),
            (b, c, g, f),
            (c, d, h, g),
            (d, a, e, h),
            (e, f, g, h),
            (a, d, c, b),
        ]:
            self.face(m, *pts)


def insert(kind):
    w, h = SIZE[kind]
    l, r = -w / 2, w / 2
    g = Part()
    # Keep jambs and head inside the opening. The sill supplies the bottom return.
    d = 0.16
    g.face("trim", (l, 0, 0), (l, d, 0), (l, d, h), (l, 0, h))
    g.face("trim", (r, d, 0), (r, 0, 0), (r, 0, h), (r, d, h))
    g.face("trim", (l, d, h), (r, d, h), (r, 0, h), (l, 0, h))
    b = g.box
    isdoor = kind == "door"
    trim = "trim"
    # aperture begins at Y=0, casing stands proud, inner sash starts at .115
    b(trim, l - 0.085, l, -0.044, 0.019, 0, h + 0.06)
    b(trim, r, r + 0.085, -0.044, 0.019, 0, h + 0.06)
    b(trim, l - 0.103, r + 0.103, -0.058, 0.024, h, h + 0.11)
    b(trim, l - 0.137, r + 0.137, -0.095, 0.028, h + 0.103, h + 0.14)
    b(
        "stone" if isdoor else trim,
        l - 0.12,
        r + 0.12,
        -(0.27 if isdoor else 0.115),
        0.17,
        -0.066,
        0,
    )
    for i in [l, r - 0.06]:
        b(trim, i, i + 0.06, 0.101, 0.184, 0, h)
    b(trim, l + 0.06, r - 0.06, 0.103, 0.18, h - 0.06, h)
    if kind == "window":
        b("glass", l + 0.06, r - 0.06, 0.173, 0.193, 0, h - 0.06)
        b("reflect", l + 0.066, r - 0.066, 0.168, 0.171, h * 0.5, h - 0.068)
        b(trim, l + 0.06, r - 0.06, 0.101, 0.163, 0, 0.064)
        b(trim, l + 0.06, r - 0.06, 0.074, 0.16, h / 2 - 0.033, h / 2 + 0.033)
        for i in (-0.166, 0.166):
            b(trim, i - 0.012, i + 0.012, 0.123, 0.166, 0.064, h - 0.06)
        for i in (1, 2, 4, 5):
            b(
                trim,
                l + 0.06,
                r - 0.06,
                0.128,
                0.162,
                i * h / 6 - 0.012,
                i * h / 6 + 0.012,
            )
    if kind == "door":
        b("door", l + 0.06, r - 0.06, 0.154, 0.21, 0, h - 0.06)
        b("brass", l + 0.08, r - 0.08, 0.141, 0.153, 0.035, 0.115)
        for i in (-0.192, 0.192):
            for v, t in ((0.21, 0.60), (0.73, 1.13)):
                b("terra", i - 0.151, i + 0.151, 0.129, 0.16, v, t)
                b("door", i - 0.128, i + 0.128, 0.118, 0.13, v + 0.025, t - 0.025)
        b("glass", -0.355, 0.355, 0.15, 0.151, 1.24, 2.032)
        for i in (-0.36, 0, 0.36):
            b("door", i - 0.018, i + 0.018, 0.119, 0.154, 1.22, 2.05)
        for i in (1.24, 1.64, 2.03):
            b("door", -0.36, 0.36, 0.114, 0.154, i - 0.019, i + 0.019)
        u = r - 0.14
        b("brass", u - 0.025, u + 0.025, 0.05, 0.155, 0.94, 1.084)
        b("brass", u - 0.08, u + 0.022, 0.027, 0.061, 0.973, 1.008)
    return g


def shutter():
    p = Part()
    b = p.box
    b("pine", 0, 0.42, -0.055, -0.004, 0, 1.65)
    for z in (0.072, 0.88):
        b("dark", 0.047, 0.373, -0.06, -0.054, z, z + 0.697)
        for i in range(12):
            v = z + 0.012 + 0.056 * i
            b("pine", 0.052, 0.368, -0.077, -0.058, v, v + 0.042)
    return p


def canopy():
    p = Part()
    b = p.box
    p.beam("iron", -1.06, 1.06, -1.01, 0.074, 0.17, 0.54, 0.075)
    for i in range(7):
        x = -1.025 + 0.34 * i
        p.beam("dark", x - 0.012, x + 0.012, -1.00, 0.064, 0.191, 0.561, 0.022)
    b("trim", -1.035, 1.035, -0.986, -0.888, -0.036, 0.112)
    for x in (-0.89, 0.89):
        b("trim", x - 0.086, x + 0.086, -0.953, 0.004, -0.029, 0.105)
        b("trim", x - 0.061, x + 0.061, -0.166, 0.012, -0.67, 0.20)
        p.beam("trim", x - 0.054, x + 0.054, -0.798, -0.134, 0.013, -0.55, 0.093)
    return p


def chimney():
    p = Part()
    b = p.box
    b("brick", -0.38, 0.38, -0.265, 0.265, 0, 1.97)
    b("brick", -0.422, 0.422, -0.304, 0.304, 1.78, 1.90)
    b("stone", -0.452, 0.452, -0.33, 0.33, 1.958, 2.042)
    for x in (-0.185, 0.185):
        b("terra", x - 0.125, x + 0.125, -0.127, 0.127, 2.04, 2.28)
        b("dark", x - 0.09, x + 0.09, -0.09, 0.09, 2.28, 2.282)
    return p


def library():
    parts = {"fitted_" + k: insert(k) for k in SIZE}
    parts.update(shutter=shutter(), hood=canopy(), chimney=chimney())
    p = parts["molding"] = Part()
    p.box("trim", 0, 1, 0, 1, 0, 1)
    for name, points in [
        ("wall_unit", [(0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)]),
        ("gable", [(0, 0, 0), (1, 0, 0), (0.5, 0, 1)]),
    ]:
        parts[name] = Part([("cream", points, [(x, z) for x, y, z in points])])
    p = parts["porch_roof"] = Part()
    p.beam("dark", 0, 1, 0, 1, 0, 0.30, 0.10)
    p.box("iron", 0, 1, -0.005, 0.035, -0.135, 0.005)
    p.box("trim", 0.01, 0.99, 0.045, 0.105, -0.21, -0.085)
    p = parts["roof_slate"] = Part()
    p.beam("slate", 0, 10, 0, 5, 0.12, 2.62, 0.12)
    p.box("trim", 0.008, 9.992, 0.01, 0.11, -0.12, 0.05)
    p = parts["barge"] = Part()
    p.beam("trim", 0, 0.1, 0, 5, 0.098, 2.598, 0.20)
    p = parts["vent"] = Part()
    p.box("trim", -0.347, 0.347, -0.06, 0.01, 0, 0.55)
    p.box("dark", -0.29, 0.29, -0.064, -0.059, 0.06, 0.49)
    for i in range(7):
        p.box(
            "trim", -0.289, 0.289, -0.082, -0.062, 0.083 + i * 0.058, 0.113 + i * 0.058
        )
    return parts


def join_shell(parts, placements):
    # Bake current finish overrides and wall UVs only on the bespoke seed.
    shell = Part()
    for p in placements:
        for key, vertices, uv in parts[p["mesh"]]:
            points = [transform(v, p["loc"], p["yaw"], p["scale"]) for v in vertices]
            mat = p["overrides"].get(key, key)
            if "wall_uv" in p:
                a, b, c, d = p["wall_uv"]
                uv = [(a * u + c, b * v + d) for u, v in uv]
                mat = mat.removeprefix("d_")
            shell.append((mat, points, uv))
    return shell
