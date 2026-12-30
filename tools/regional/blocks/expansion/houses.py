"""Regional facade recipes. Retain the published eave plans and open courts.

Number the plan edges CCW from the westernmost world-space vertex. Each roof
uses existing corners, including seams shared with adjacent lower wings.
Heights are NAVD88 metres, roof axes are in William Pilot street coordinates.
"""

import math
from collections import defaultdict
from dataclasses import dataclass
from functools import cache
from itertools import pairwise

from . import public, regional

# isort: split
from blocks.hanover import buildings as kit

c, sh = kit.c, public.sh


@dataclass(frozen=True)
class Roof:
    corners: tuple
    axis: int
    ridge: float
    peak: float
    slope: float
    finish: str
    floors: int = 2

    def run(self, xy):
        return c.street((*xy, 0))[self.axis] - self.ridge

    def height(self, xy):
        return self.peak - abs(self.run(xy)) * self.slope


@dataclass(frozen=True)
class House:
    walls: str
    sills: tuple
    roofs: tuple
    bays: dict
    doors: dict
    porticos: tuple
    shutters: tuple
    paint: str


HOUSES = {
    "VGIN:2317197": House(
        "Whitewash",
        (21.2, 24.31),
        (
            Roof(
                (*range(9), 11, 12, 13, *range(18, 24)), 1, 219.49, 29.72, 0.39, "steel"
            ),
            Roof((8, 9, 10, 11), 0, 165.54, 28.64, 0.48, "steel"),
            Roof((13, 14, 15, 16, 17, 18), 0, 154.02, 25.98, 0.48, "steel", 1),
        ),
        {
            1: 0,
            2: 0,
            3: 0,
            7: 2,
            8: 0,
            9: 1,
            10: 0,
            11: 2,
            12: 0,
            13: 0,
            14: 0,
            15: 3,
            19: 0,
            21: 2,
            23: 0,
        },
        {9: 0, 15: 1},
        (9,),
        (7, 11, 15, 16),
        "DeepPine",
    ),
    "VGIN:2317217": House(
        "Limewash",
        (20.63, 24.02),
        (
            Roof(
                (*range(1, 7), *range(9, 16), 19, 20, 23, 24),
                1,
                223.31,
                29.38,
                0.28,
                c.SLATE,
            ),
            Roof((6, 7, 8, 9), 0, 127.49, 28.35, 0.36, c.SLATE),
            Roof((15, 16, 17, 18, 19), 0, 114.53, 27.96, 0.39, "sage"),
            Roof((20, 21, 22, 23), 0, 124.78, 24.85, 0.37, "redroof", 1),
            Roof((24, 25, 0, 1), 0, 133.4, 27.86, 0.34, c.SLATE),
        ),
        {0: 5, 5: 2, 6: 0, 7: 3, 8: 0, 9: 2, 16: 3, 17: 0, 21: 1, 24: 0},
        {7: 1, 16: 1},
        (7,),
        (5, 9, 16),
        "navy",
    ),
}


@cache
def footprint(key):
    caps = [
        sh.Polygon([p[:2] for p in tri])
        for mat, tri, _ in regional.source(key)[1]
        if mat
        == {
            "VGIN:2309332": "Steel",
            "VGIN:2309254": "Zinc",
            "VGIN:2321736": "Steel",
            "VGIN:2320733": "Steel",
            "VGIN:2320745": "Steel",
            "VGIN:2320794": "Steel",
            "VGIN:2320941": "Zinc",
            "VGIN:2320971": "Slate",
            "VGIN:2321305": "Zinc",
            "VGIN:2310676": "Zinc",
            "VGIN:2319901": "Slate",
            "VGIN:2319912": "Slate",
            "VGIN:2311050": "Steel",
            "VGIN:2310091": "Steel",
            "VGIN:2310191": "Steel",
            "VGIN:2310204": "Steel",
            "VGIN:2310208": "Steel",
            "VGIN:2309895": "Steel",
            "VGIN:2310551": "Steel",
            "VGIN:2310583": "Steel",
            "VGIN:2310416": "Zinc",
            "VGIN:2308923": "Slate",
            "VGIN:2308956": "Slate",
            "VGIN:2308968": "Slate",
            "VGIN:2308991": "Slate",
            "VGIN:2309101": "Zinc",
            "VGIN:2309105": "Slate",
            "VGIN:2309123": "Zinc",
            "VGIN:2310512": "Slate",
            "VGIN:2310486": "Slate",
            "VGIN:2322035": "Zinc",
            "VGIN:2320255": "Zinc",
            "VGIN:2322044": "Zinc",
            "VGIN:2321827": "Zinc",
            "VGIN:2321844": "Zinc",
            "VGIN:2321345": "Steel",
            "VGIN:2320083": "Zinc",
            "VGIN:2320048": "Slate",
            "VGIN:2320842": "Slate",
            "VGIN:2320959": "Steel",
            "VGIN:2320118": "Steel",
            "VGIN:2309191": "Slate",
            "VGIN:2309050": "Slate",
            "VGIN:2309089": "Slate",
            "VGIN:2309004": "Zinc",
            "VGIN:2309019": "Zinc",
            "VGIN:2309562": "Steel",
            "VGIN:2309639": "Slate",
            "VGIN:2309689": "Zinc",
            "VGIN:2309889": "Slate",
            "VGIN:2310305": "Steel",
            "VGIN:2310321": "Slate",
            "VGIN:2310401": "Slate",
            "VGIN:2307512": "Slate",
            "VGIN:2307295": "Zinc",
            "VGIN:2307300": "Zinc",
            "VGIN:2307311": "Steel",
            "VGIN:2307318": "Slate",
            "VGIN:2309646": "Slate",
            "VGIN:2320138": "Steel",
            "VGIN:2308647": "Steel",
            "VGIN:2309222": "Zinc",
            "VGIN:2307389": "Steel",
            "VGIN:2309420": "Slate",
            "VGIN:2309450": "Slate",
            "VGIN:2315732": "Zinc",
            "VGIN:2315763": "Steel",
            "VGIN:2315993": "Zinc",
            "VGIN:2316005": "Zinc",
            "VGIN:2316031": "Steel",
            "VGIN:2316121": "Zinc",
            "VGIN:2316662": "Zinc",
            "VGIN:2322092": "Steel",
            "VGIN:2322095": "Slate",
            "VGIN:2322107": "Zinc",
            "VGIN:2311148": "Slate",
            "VGIN:2311585": "Zinc",
            "VGIN:2311669": "Steel",
            "VGIN:2311520": "Slate",
            "VGIN:2311454": "Zinc",
            "VGIN:2316329": "Slate",
            "VGIN:2320891": "Slate",
            "VGIN:2321795": "Zinc",
            "VGIN:2310531": "Slate",
            "VGIN:2316395": "Slate",
            "VGIN:2317643": "Slate",
            "VGIN:2316551": "Steel",
            "VGIN:2317652": "Steel",
            "VGIN:2321673": "Steel",
            "VGIN:2324574": "Zinc",
            "VGIN:2311754": "Steel",
            "VGIN:2316492": "Zinc",
            "VGIN:2321443": "Zinc",
            "VGIN:2324529": "Zinc",
            "VGIN:2316876": "Zinc",
            "VGIN:2317009": "Zinc",
            "VGIN:2311968": "Steel",
            "VGIN:2311973": "Steel",
            "VGIN:2317539": "Steel",
            "VGIN:2324483": "Zinc",
            "VGIN:2317148": "Steel",
            "VGIN:2312856": "Steel",
            "VGIN:2317551": "Slate",
            "VGIN:2317330": "Slate",
            "VGIN:2317243": "Zinc",
        }.get(key, "Membrane")
    ]
    shape = sh.union_all(caps)
    if shape.geom_type != "Polygon" or not shape.is_valid:
        raise ValueError(("Check roof boundary", key))
    return sh.orient_polygons(shape)


def outline(key):
    xy = list(footprint(key).exterior.coords)[:-1]
    start = xy.index(min(xy))
    return xy[start:] + xy[:start]


def plane(a, b):
    w = math.dist(a, b)
    n = ((b[1] - a[1]) / w, (a[0] - b[0]) / w)
    return c.Panel("", (), (*a, 0), n, w, 1, (), 0)


def ground(p, x, d):
    return public.surface(p.pt(x, 0, d)[:2])[0]


def cut(
    mesh,
    wall,
    paint,
    left,
    right,
    sill,
    head,
    idx,
    door,
    service=False,
    arched=False,
    service_finish="Whitewash",
    workshop=False,
):
    """Back, two jambs, head and sill share exact vertices at either depth."""
    depth = 0.206 if door else 0.17
    p = c.Panel(
        "HouseDoor" if door else "HousePane",
        idx,
        wall.pt((left + right) / 2, sill, -depth),
        wall.n,
        right - left,
        head - sill,
        (),
        depth,
    )
    ring = [(left, sill), (right, sill), (right, head), (left, head)]
    if arched:
        mid = (left + right) * 0.5
        r = (right - left) * 0.5
        crown = [
            (
                mid + r * math.cos(math.pi * k / 16),
                head - r + r * math.sin(math.pi * k / 16),
            )
            for k in range(17)
        ]
        # At the apex, (head-r)+r can differ from head by one float64
        # increment. Use a shared vertex so neither infill triangle collapses
        # when the importer stores centimeter coordinates in float32.
        crown[8] = (mid, head)
        ring = [(left, sill), (right, sill), *crown]
        for a, b in pairwise(crown):
            edge = [a, (a[0], head), (b[0], head), b]
            edge = list(dict.fromkeys(edge))
            c.add(mesh, paint, *(wall.pt(*pt, 0) for pt in edge))
    for a, b in pairwise(ring + [ring[0]]):
        c.add(
            mesh,
            paint,
            wall.pt(*a, 0),
            wall.pt(*b, 0),
            wall.pt(*b, -depth),
            wall.pt(*a, -depth),
        )
    if arched:
        for a, b in pairwise(ring[1:]):
            c.add(mesh, "RetailDark", *(wall.pt(*v, -depth) for v in (ring[0], a, b)))
        j = c.Joinery(mesh, p)
        r = p.w * 0.5
        for x in (-r, r):
            j.box("Ivory", x - 0.073, x + 0.073, -0.043, p.h - r + 0.008, depth + 0.109)
        for a, b in pairwise(crown):
            j.bar(
                "Ivory",
                a[0] - mid,
                a[1] - sill,
                b[0] - mid,
                b[1] - sill,
                0.143,
                depth + 0.109,
            )
        j.box("Ivory", -r - 0.142, r + 0.142, -0.122, 0.022, depth + 0.152)
        h = p.h - r
        if door:
            j.box(door, -r + 0.068, r - 0.068, 0.018, h - 0.028, 0.073)
            for x in (-0.5, 0.5):
                u = x * r
                j.box(
                    "RetailGlass",
                    u - r * 0.375,
                    u + r * 0.375,
                    0.714,
                    h - 0.145,
                    0.111,
                    0.059,
                )
                j.box(
                    "Mahogany", u - r * 0.335, u + r * 0.335, 0.175, 0.553, 0.101, 0.07
                )
                j.box(
                    "Flashing",
                    x * 0.173 - 0.025,
                    x * 0.173 + 0.025,
                    0.805,
                    1.269,
                    0.142,
                    0.095,
                )
            j.box("Stone", -r - 0.112, r + 0.112, -0.272, -0.01, depth + 0.18)
        for x in () if door else (-r / 3, r / 3):
            j.box("Ivory", x - 0.022, x + 0.022, 0, h, 0.06)
        for i in (6,) if door else range(1, 7):
            z = h * i / 6
            j.box("Ivory", -r, r, z - 0.026, z + 0.026, 0.065)
        for i in (3, 5, 8, 11, 13):
            j.bar("Ivory", 0, h, crown[i][0] - mid, crown[i][1] - sill, 0.036, 0.054)
        return p
    c.add(
        mesh,
        service_finish if service else door or "RetailDark",
        *(wall.pt(*v, -depth) for v in ring),
    )
    if workshop:
        industrial_sash(mesh, p, door)
        return p
    j = kit.Sash(mesh, p, door or "Ivory")
    if door:
        j.door("VGIN:2317352")
        j.box("Stone", -0.65, 0.65, -0.29, -0.004, depth + 0.19)
        j.box("Ivory", -0.7, 0.7, p.h + 0.02, p.h + 0.16, depth + 0.11)
        j.box("Ivory", -0.77, 0.77, p.h + 0.16, p.h + 0.227, depth + 0.16)
    elif service:
        for i in range(1, 7):
            z = i * p.h / 7
            j.box("Zinc", -p.w / 2, p.w / 2, z - 0.011, z + 0.011, 0.03)
        for k in (-1, 0, 1):
            x = k * p.w * 0.312
            j.box("RetailDark", x - p.w * 0.131, x + p.w * 0.131, 1.59, 1.784, 0.046)
    else:
        j.window("")
    return p


def industrial_sash(mesh, p, door):
    """Steel lights and a glazed shop entry on the Jackson workshop row."""
    j = c.Joinery(mesh, p)
    r = p.w * 0.5
    if door:
        # Keep all door glazing within the jamb, leaving the lower rail solid.
        j.box("RetailGlass", -r + 0.105, r - 0.105, 0.738, p.h - 0.204, 0.035)
        for x in (-r * 0.296, r * 0.296):
            j.box(door, x - 0.022, x + 0.022, 0.714, p.h - 0.182, 0.055)
        for z in (1.197, 1.671):
            j.box(door, -r + 0.097, r - 0.097, z - 0.021, z + 0.021, 0.058)
        j.box("Flashing", r - 0.134, r - 0.081, 0.839, 1.074, 0.108)
        j.box("Stone", -r - 0.092, r + 0.092, -0.283, -0.002, p.depth + 0.173)
        j.box("Sash", -r - 0.174, r + 0.174, p.h, p.h + 0.118, p.depth + 0.159)
    else:
        count = max(3, round(p.w / 0.488))
        for i in range(1, count):
            x = -r + p.w * i / count
            j.box("Sash", x - 0.022, x + 0.022, 0.022, p.h - 0.022, 0.055)
        for i in (1, 2, 3):
            z = p.h * i / 4
            j.box("Sash", -r + 0.022, r - 0.022, z - 0.022, z + 0.022, 0.061)
        j.box("Stone", -r - 0.131, r + 0.131, -0.098, 0.009, p.depth + 0.137)
    for x in (-r + 0.027, r - 0.027):
        j.box("Sash", x - 0.036, x + 0.036, 0, p.h, 0.121)
    for z in (0.031, p.h - 0.031):
        j.box("Sash", -r, r, z - 0.031, z + 0.031, 0.094)


def shutters(mesh, p, paint="Sash"):
    j = c.Joinery(mesh, p)
    for side in (-1, 1):
        x = side * (p.w / 2 + 0.26)
        j.box(paint, x - 0.192, x + 0.192, -0.018, p.h + 0.018, 0.219, 0.158)
        for z in (0.04, p.h * 0.5, p.h - 0.04):
            j.box("DeepPine", x - 0.18, x + 0.18, z - 0.031, z + 0.031, 0.24, 0.21)


def column(j, x, d, foot, head, radius):
    """Round tapered shaft between square plinth and capital."""
    r = radius
    for width, a, b in (
        (1.32 * r, foot, foot + 0.16),
        (1.14 * r, foot + 0.16, foot + 0.24),
        (1.1 * r, head - 0.22, head - 0.11),
        (1.36 * r, head - 0.11, head),
    ):
        j.box("Ivory", x - width, x + width, a, b, d + width, d - width)

    def point(i, z, size):
        angle = math.tau * (i % 12) / 12
        return j.p.pt(x + size * math.sin(angle), z, d + size * math.cos(angle))

    for i in range(12):
        c.add(
            j.mesh,
            "Ivory",
            point(i, foot + 0.24, r),
            point(i + 1, foot + 0.24, r),
            point(i + 1, head - 0.22, 0.82 * r),
            point(i, head - 0.22, 0.82 * r),
        )


def porch(mesh, p, x, foot, w):
    j = c.Joinery(mesh, p)
    half = min(w * 0.46, 2.3)
    head = foot + 2.93
    for s in (-1, 1):
        u = x + s * (half - 0.27)
        column(j, u, 0.53, ground(p, u, 0.53) - 0.05, head, 0.156)
    for r, lo, hi, d, mat in (
        (half, 0, 0.19, 0.79, "Ivory"),
        (half + 0.06, 0.19, 0.27, 0.85, "cream"),
        (half + 0.12, 0.27, 0.34, 0.9, "Zinc"),
    ):
        j.box(mat, x - r, x + r, head + lo, head + hi, d)


def facade(mesh, panels, wall, i, h, roof, base, cap):
    paint = h.walls
    count = h.bays.get(i, round(wall.w / 3.3) if wall.w > 2.6 else 0)

    def fill(a, b, z, t):
        if a < b and z < t:
            c.add(
                mesh,
                paint,
                wall.pt(a, z, 0),
                wall.pt(b, z, 0),
                wall.pt(b, t, 0),
                wall.pt(a, t, 0),
            )

    edge = 0
    for bay in range(count):
        x = (bay + 0.5) * wall.w / count
        width = min(1.08, wall.w / count * 0.56)
        a, b = x - width / 2, x + width / 2
        fill(edge, a, base, cap)
        bottom = base
        for floor, sill in enumerate(h.sills[: roof.floors]):
            door = floor == 0 and h.doors.get(i) == bay
            if door:
                sill = max(ground(wall, s, 0.08) for s in (a, x, b)) + 0.079
            head = sill + (2.34 if door else 1.67)
            if head + 0.17 >= cap or sill < bottom:
                raise ValueError(("Insufficient clearance", i, bay, sill, head, cap))
            fill(a, b, bottom, sill)
            p = cut(
                mesh,
                wall,
                paint,
                a,
                b,
                sill,
                head,
                (i, bay, floor),
                h.paint if door else "",
            )
            panels.append(p)
            if door and i in h.porticos:
                porch(mesh, wall, x, sill, wall.w if count == 1 else 2.74)
            elif not door and i in h.shutters:
                shutters(mesh, p)
            bottom = head
        fill(a, b, bottom, cap)
        edge = b
    fill(edge, wall.w, base, cap)


def roof_mesh(mesh, roof, shape):
    # Split once on the ridge before triangulating either pitched plane.
    def pt(x, y):
        u, v = (x + roof.ridge, y) if roof.axis == 0 else (y, x + roof.ridge)
        return c.xyz(u, v, 0)[:2]

    if roof.slope == 0:
        # Splitting a flat cap through a nearly collinear vertex can create
        # triangles that collapse after conversion to float32 centimetres.
        for tri in sh.get_parts(sh.constrained_delaunay_triangles(shape)):
            coords = list(tri.exterior.coords)[:-1]
            c.add(
                mesh,
                roof.finish,
                *((*p, roof.peak) for p in coords[:: 1 if tri.exterior.is_ccw else -1]),
            )
        return
    # Stations are measured from Market Square, not from the house. Include
    # both eaves even when the whole site lies beyond the earlier 500 m clip.
    stations = [c.street((*p, 0))[1 - roof.axis] for p in shape.exterior.coords]
    extent = max(500, 1 + math.ceil(max(map(abs, stations))))
    run = max(500, 1 + math.ceil(max(abs(roof.run(p)) for p in shape.exterior.coords)))
    covered = 0.0
    for s in (-run, run):
        half = sh.Polygon(
            [pt(0, -extent), pt(s, -extent), pt(s, extent), pt(0, extent)]
        )
        for tri in sh.get_parts(
            sh.constrained_delaunay_triangles(half.intersection(shape))
        ):
            covered += tri.area
            pts = [(*xy, roof.height(xy)) for xy in tri.exterior.coords[:-1]]
            c.add(mesh, roof.finish, *pts[:: 1 if tri.exterior.is_ccw else -1])
        if roof.finish == "steel":
            # Each folded strip stops independently at the notched edge or ridge.
            for k in range(
                math.ceil(min(stations) / 0.58), math.ceil(max(stations) / 0.58)
            ):
                line = sh.LineString((pt(0, k * 0.58), pt(s, k * 0.58)))
                for piece in sh.get_parts(shape.intersection(line)):
                    if piece.length < 0.12:
                        continue
                    a, b = piece.coords[0], piece.coords[-1]
                    p = plane(a, b)
                    l, r = roof.height(a), roof.height(b)
                    ring = (
                        (0, l - 0.01),
                        (p.w, r - 0.01),
                        (p.w, r + 0.026),
                        (0, l + 0.026),
                    )
                    Timber(mesh, p).strip("Zinc", ring, 0.012, -0.012)

    if not math.isclose(covered, shape.area, abs_tol=1.0e-6):
        raise ValueError(("Incomplete pitched roof", shape.bounds, covered, shape.area))


class Timber(c.Joinery):
    """Close the back of a freestanding beam, unlike attached joinery."""

    def strip(self, mat, path, d, back=-0.005):
        super().strip(mat, path, d, back)
        if back <= 0:
            c.add(self.mesh, mat, *(self.p.pt(x, z, back) for x, z in reversed(path)))


def stacks(mesh):
    # Two paired stacks straddle the main ridge. Embed all four in the slope.
    p = c.Panel("", (), c.xyz(0, 220, 0), c.xyz(0, -1, 0)[:2], 1, 1, (), 0)
    j = Timber(mesh, p)
    for x in (159.42, 171.54):
        for v in (217.33, 222.16):
            y = 220 - v
            for w, z, t, mat in (
                (0.375, 28.04, 30.40, "Whitewash"),
                (0.427, 30.4, 30.54, "Ivory"),
                (0.45, 30.54, 30.61, "Zinc"),
            ):
                j.box(mat, x - w, x + w, z, t, y + w, y - w)


def verge(mesh, wall, roof, paint, cap, other=None):
    # Divide at both roof ridges. Only the higher wing owns a visible return.
    xy = lambda s: wall.pt(s, 0, 0)[:2]
    cuts = {0, wall.w}
    for r in (roof, other):
        if not r or not r.slope:
            continue
        a, b = r.run(xy(0)), r.run(xy(wall.w))
        if a * b < 0:
            cuts.add(wall.w * a / (a - b))
    for a, b in pairwise(sorted(cuts)):
        z, t = roof.height(xy(a)), roof.height(xy(b))
        l, r = (other.height(xy(a)), other.height(xy(b))) if other else (cap, cap)
        if other:
            if z <= l and t <= r:
                continue
            if (z - l) * (t - r) < 0:
                ratio = (z - l) / (z - l - t + r)
                x, q = a + ratio * (b - a), z + ratio * (t - z)
                if z < l:
                    a, l, z = x, q, q
                else:
                    b, r, t = x, q, q
        points = [(a, l), (b, r)]
        if t > r + 0.00001:
            points.append((b, t))
        if z > l + 0.00001:
            points.append((a, z))
        if len(points) > 2:
            c.add(mesh, paint, *(wall.pt(s, h, 0) for s, h in points))
        if not other:
            j = c.Joinery(mesh, wall)
            for bottom, top, d, mat in (
                (0.229, 0.071, 0.16, "Ivory"),
                (0.071, -0.017, 0.22, "Zinc"),
            ):
                j.strip(
                    mat,
                    ((a, z - bottom), (b, t - bottom), (b, t - top), (a, z - top)),
                    d,
                )


def trellis(mesh, shape):
    for ring in (shape.exterior, *shape.interiors):
        for a, b in pairwise(ring.coords):
            p = plane(a, b)
            j = Timber(mesh, p)
            count = math.ceil(p.w / 3.45)
            for n in range(count):
                x = n * p.w / count
                foot = ground(p, x, 0) - 0.09
                j.box("Ivory", x - 0.085, x + 0.085, foot, 22.72, 0.085, -0.085)
                j.box("Stone", x - 0.128, x + 0.128, foot, foot + 0.28, 0.128, -0.128)
                j.box("Ivory", x - 0.137, x + 0.137, 22.51, 22.67, 0.137, -0.137)
            j.box("Ivory", 0, p.w, 22.66, 22.84, 0.079, -0.079)
    lo, bot, hi, top = shape.bounds
    for k in range(math.ceil((hi - lo) / 0.55)):
        x = lo + 0.28 + 0.55 * k
        line = sh.LineString(((x, bot - 1), (x, top + 1)))
        for piece in sh.get_parts(shape.intersection(line)):
            if piece.length < 0.08:
                continue
            p = plane(*piece.coords)
            Timber(mesh, p).box("Ivory", -0.18, p.w + 0.18, 22.83, 22.96, 0.036, -0.036)


@cache
def build(key):
    mesh, panels = defaultdict(list), []
    if key == "VGIN:2317210":
        # The two original holes are occupied, not open lawn. Keep two
        # substantial freestanding runs behind the house, with daylight
        # around the sheds and a clear path through the garden.
        structures = sh.union_all(
            [footprint(f"VGIN:{i}") for i in (2317205, 2317209, 2317197)]
        )
        clear = footprint(key) - structures.buffer(1.65, join_style="mitre")
        runs = [p.simplify(0.31) for p in sh.get_parts(clear) if p.area > 20]
        if len(runs) != 2:
            raise ValueError("Check both garden runs")
        for run in runs:
            trellis(mesh, run)
        return mesh, panels
    h = HOUSES[key]
    if key == "VGIN:2317197":
        stacks(mesh)
    pts = outline(key)
    base = min(p[2] for _, t, _ in regional.source(key)[1] for p in t)
    edges = {}
    shapes = []
    for roof in h.roofs:
        shape = sh.Polygon([pts[i] for i in roof.corners])
        if not shape.is_valid or not shape.exterior.is_ccw:
            raise ValueError((key, roof))
        shapes.append(shape)
        roof_mesh(mesh, roof, shape)
        for i, j in pairwise(roof.corners + roof.corners[:1]):
            edges[i, j] = roof
    if abs(
        sum(s.area for s in shapes) - footprint(key).area
    ) > 1e-5 or not sh.union_all(shapes).equals(footprint(key)):
        raise ValueError(("Roof area differs from source", key))
    for (i, j), roof in edges.items():
        wall = plane(pts[i], pts[j])
        other = edges.get((j, i))
        cap = min(roof.height(pts[k]) for k in (i, j)) - 0.27
        if not other:
            facade(mesh, panels, wall, i, h, roof, base, cap)
        verge(mesh, wall, roof, h.walls, cap, other)
    return mesh, panels
