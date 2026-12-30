"""Visual terrace replacing VGIN:2317438/2317442. Keep the 2317431 shed."""

from itertools import pairwise

from .public import GRAVEL, GRID, Surface, np, sh

# isort: split
from streetscene.lowplants import PALETTE

STONE = "/Game/MarketSquare/Detail/M_MS_Stone"
DECK = 20.49
WATER = 20.39
STAIR = np.array([-153.63, 235.42])
RUN = np.array([3.56, 4.24]) / np.hypot(3.56, 4.24)
ALONG = np.array([-RUN[1], RUN[0]])


def step(lo, hi, half=1.03):
    return sh.Polygon(
        [
            STAIR + d * RUN + s * ALONG
            for d, s in ((lo, -half), (hi, -half), (hi, half), (lo, half))
        ]
    )


def outline():
    # Slightly skewed kidney, with the shallow lobe towards Lewis.
    t = np.arange(56) * np.pi / 28
    u = -158.17 + 2.94 * np.cos(t) + 1.23 * np.sin(t) - 0.75 * np.cos(2 * t)
    v = 227.44 + 4.76 * np.sin(t)
    return sh.orient_polygons(sh.Polygon(np.c_[u, v]))


def terrace():
    return sh.orient_polygons(
        sh.Polygon(
            [
                (-162.82, 222.2),
                (-161.8, 221.03),
                (-156.65, 221.03),
                (-156.65, 222.95),
                (-152.08, 222.95),
                (-151.51, 223.48),
                (-151.51, 233.64),
                (-155.75, 237.2),
                (-159.69, 237.2),
                (-162.82, 233.94),
            ]
        )
    )


def build(ground, source):
    area = terrace()
    water = outline()
    return terrace_mesh(
        ground,
        "YD_K_Pool",
        source
        + " VGIN:2317438/2317442 interpreted as a pool and paved terrace. Outline, blue finish, steps and pergola estimated.",
        area,
        water,
        [-157, 228],
        DECK,
        WATER,
        (-154.69, 223.5, 2.40, 1.48, 11),
        steps=True,
    )


def backyard_plan(spec):
    area = sh.orient_polygons(sh.Polygon(spec["terrace"]))
    if "oval" in spec:
        x, y, a, b = spec["oval"]
        angles = np.arange(48) * np.pi / 24
        return area, sh.Polygon(np.c_[x + a * np.cos(angles), y + b * np.sin(angles)])
    # Smooth the corners of the mapped basin while keeping the narrow waist.
    water = sh.Polygon(spec["basin"]).buffer(-0.76).buffer(0.44, quad_segs=5)
    return area, sh.orient_polygons(water)


def backyard(ground, source, key, spec):
    area, water = backyard_plan(spec)
    # Return the downhill wall below all terrain faces along the coping.
    from .public import _pieces

    base = min(z.min() for _, _, z in _pieces(ground, area, ["ground"])) - 0.13
    return terrace_mesh(
        ground,
        key,
        source
        + " "
        + spec["owners"]
        + " interpreted as "
        + ("a covered basin" if "cover" in spec else "a basin and terrace")
        + ". Coping, level and color estimated.",
        area,
        water,
        water.centroid.coords[0],
        spec["deck"],
        spec["level"],
        base=base,
        rails=spec.get("rails", ()),
        green=spec.get("green", False),
        cover=spec.get("cover"),
        ledges=spec.get("ledges", ()),
        lanes=spec.get("lanes", ()),
    )


def terrace_mesh(
    ground,
    key,
    source,
    area,
    water,
    center_xy,
    deck,
    level,
    arbor=None,
    *,
    steps=False,
    base=None,
    rails=(),
    green=False,
    cover=None,
    ledges=(),
    lanes=(),
):
    area, water = map(sh.orient_polygons, (area, water))
    rim = sh.orient_polygons(water.buffer(0.32, join_style="mitre"))
    if not area.contains(rim):
        raise ValueError("Coping beyond pool terrace")
    mesh = Surface(key, "pool terrace", source, ground)
    mesh.origin = np.r_[center_xy @ GRID, deck]

    def face(points, uv, slot, colors):
        p = np.asarray(points)
        world = np.c_[p[:, :2] @ GRID, p[:, 2]]
        xyz = (world - mesh.origin) * [100, -100, 100]
        tex = np.asarray(uv) / 2.4
        tex -= np.rint(tex.mean(axis=0))
        mesh.slots.setdefault(slot, []).append((xyz.tolist(), tex.tolist(), colors))

    def quad(a, b, c, d, slot, rgb):
        w, h = np.linalg.norm(b - a), np.linalg.norm(c - b)
        face((a, b, c), [(0, 0), (w, 0), (w, h)], slot, [rgb] * 3)
        face((a, c, d), [(0, 0), (w, h), (0, h)], slot, [rgb] * 3)

    def plane(plan, z, slot, color=(1, 1, 1)):
        for tri in sh.get_parts(sh.constrained_delaunay_triangles(plan)):
            uv = sh.get_coordinates(sh.orient_polygons(tri))[:3]
            face(np.c_[uv, [z] * 3], uv, slot, [color] * 3)

    def wall(plan, bottom, top, slot, inward=False):
        ring = np.array(plan.exterior.coords)[:: -1 if inward else 1]
        for a, b in pairwise(ring):
            quad(
                np.r_[a, bottom],
                np.r_[b, bottom],
                np.r_[b, top],
                np.r_[a, top],
                slot,
                (1, 1, 1),
            )

    # Full-depth returns run into the sloping terrain. The coping stands
    # proud of both the light aggregate terrace and the level water plane.
    wall(area, deck - 1.01 if base is None else base, deck - 0.055, STONE)
    # Retaining courses below a sloping garden. Each terrace has a
    # projecting cap around a recessed planted strip.
    for x0, y0, x1, y1, top in ledges:
        p = sh.box(x0, y0, x1, y1)
        bed = sh.orient_polygons(p.buffer(-0.124, join_style="mitre"))
        ledge = sh.orient_polygons(p.buffer(0.034, join_style="mitre"))
        wall(
            sh.orient_polygons(p.buffer(-0.028, join_style="mitre")),
            base - 0.65,
            top - 0.035,
            STONE,
        )
        wall(ledge, top - 0.075, top, GRAVEL)
        plane(ledge - bed, top, GRAVEL)
        wall(bed, top - 0.041, top, STONE, True)
        plane(bed, top - 0.04, PALETTE, (0.15, 0.20, 0.083))
    cap = sh.orient_polygons(area.buffer(0.075, join_style="mitre"))
    wall(cap, deck - 0.08, deck, GRAVEL)
    # Return the underside of the projecting coping into the wall.
    for tri in sh.get_parts(sh.constrained_delaunay_triangles(cap - area)):
        uv = sh.get_coordinates(sh.orient_polygons(tri, exterior_cw=True))[:3]
        face(np.c_[uv, [deck - 0.08] * 3], uv, GRAVEL, [(1, 1, 1)] * 3)
    plane(cap - area, deck, GRAVEL)
    # The NE diagonal has a 690 mm fall, well clear of the Lewis hedge.
    # Four equal rises from grade, with projecting stone tread nosings.
    for i in range(3 if steps else 0):
        top = deck - (i + 1) * 0.1725
        base = step(0.02 + i * 0.36, 0.38 + i * 0.36)
        tread = step(0.02 + i * 0.36, 0.42 + i * 0.36, 1.06)
        wall(base, 19.61, top - 0.03, STONE)
        wall(tread, top - 0.055, top, GRAVEL)
        plane(tread, top, GRAVEL)
    plane(area - rim, deck, GRAVEL)
    plane(rim - water, deck + 0.045, STONE)
    wall(rim, deck, deck + 0.045, STONE)
    wall(water, level, deck + 0.045, STONE, True)
    # Keep the near edge lighter than the deep center. A mesh of flat
    # shaded triangles interpolates the water tint without a new shader.
    edge = np.array(water.exterior.coords[:-1])
    center = np.array(water.centroid.coords[0])

    def blue(uv):
        if cover is not None:
            return tuple(cover)
        wave = 0.017 * np.sin(uv[0] * 6.87 + uv[1] * 2.58)
        d = np.clip(sh.Point(uv).distance(water.boundary) / 1.65, 0, 1)
        if green:
            return (
                0.095 - 0.053 * d + wave,
                0.393 - 0.224 * d + wave,
                0.309 - 0.154 * d + wave,
            )
        return (
            0.078 - 0.052 * d + wave,
            0.477 - 0.227 * d + wave,
            0.58 - 0.204 * d + wave,
        )

    def patch(points):
        face(np.c_[points, [level] * 3], points, PALETTE, [blue(p) for p in points])

    rays = edge - center
    if lanes or (np.linalg.det(np.stack([rays, np.roll(rays, -1, axis=0)], 1)) <= 0).any():
        # A deep kidney indentation can hide part of the shoreline from
        # the centroid. Triangulate the actual inset bands in that case.
        region = water
        if lanes:
            # Keep the lane guides in the water mesh so they remain legible
            # at grazing angles and never overlap a second coplanar surface.
            tracks = sh.union_all(
                [sh.LineString(line).buffer(0.106, cap_style="flat") for line in lanes]
            ) & water.buffer(-0.42)
            plane(tracks, level, PALETTE, (0.025, 0.097, 0.119))
        for distance in (0.48, 1.04, 1.46, None):
            inset = water.buffer(-distance, quad_segs=4) if distance else sh.Polygon()
            band = region - inset
            if lanes:
                band -= tracks
            for tri in sh.get_parts(sh.constrained_delaunay_triangles(band)):
                patch(sh.get_coordinates(sh.orient_polygons(tri))[:3])
            region = inset
    else:
        inner = center + rays * 0.32
        for i in range(len(edge)):
            patch([center, inner[i - 1], inner[i]])
        for r in (0.64, 0.83, 1.0):
            outer = center + rays * r
            for i in range(len(edge)):
                patch([inner[i - 1], outer[i - 1], outer[i]])
                patch([inner[i - 1], outer[i], inner[i]])
            inner = outer

    def timber(x, y, z, w, d, h):
        rgb = (0.72, 0.67, 0.56)
        corners = np.array([[x, y, z], [x + w, y, z], [x + w, y + d, z], [x, y + d, z]])
        top = corners + [0, 0, h]
        quad(*top, PALETTE, rgb)
        quad(*corners[::-1], PALETTE, rgb)
        for i in range(4):
            quad(corners[i - 1], corners[i], top[i], top[i - 1], PALETTE, rgb)

    for x, y, u, v in rails:
        if x > u or y > v or (x != u and y != v):
            raise ValueError("Expected a positive orthogonal rail run")
        for px, py in np.linspace(
            [x, y], [u, v], int(np.ceil((u - x + v - y) / 1.72)) + 1
        ):
            timber(px - 0.055, py - 0.055, deck - 0.02, 0.11, 0.11, 0.97)
        for h in (0.29, 0.63, 0.901):
            timber(x - 0.048, y - 0.048, deck + h, u - x + 0.096, v - y + 0.096, 0.058)
    if arbor is not None:
        x0, y0, width, depth, bays = arbor
        for y in (y0, y0 + depth):
            for x in (x0, x0 + width):
                timber(x, y, deck - 0.03, 0.135, 0.135, 2.39)
            timber(x0 - 0.2, y, deck + 2.34, width + 0.53, 0.135, 0.18)
        for x in np.linspace(x0 - 0.09, x0 + width + 0.15, bays):
            timber(x, y0 - 0.2, deck + 2.51, 0.094, depth + 0.54, 0.134)
    rows, meshes = [], {}
    mesh.emit(rows, meshes)
    return rows, meshes
