"""Visual estimates. Keep all bank contacts on the revised physical surface."""

from collections import defaultdict
import numpy as np
import shapely as sh

BRIDGE = "/Game/World/Regional/Bridges/MI_Bridge_"
CONCRETE = "/Game/MarketSquare/Streets/3M4/MI_3M_Concrete"
STONE = BRIDGE + "Aged"
BUFF = BRIDGE + "Buff"
WET = BRIDGE + "Waterline"
SLATE = BRIDGE + "Ballast"
DARK = "/Game/MarketSquare/Streets/MI_3M_Asphalt"


def drape(faces, mesh, poly, material, height=0.018):
    """Clip a finish to each ground triangle. Carry its plane over the cut."""
    x0, y0, x1, y1 = poly.bounds
    xy = mesh[:, :, :2]
    sel = (
        (xy[:, :, 0].min(1) < x1)
        & (xy[:, :, 0].max(1) > x0)
        & (xy[:, :, 1].min(1) < y1)
        & (xy[:, :, 1].max(1) > y0)
    )
    for tri in mesh[sel]:
        a, b, c = tri
        normal = np.cross(b - a, c - a)
        if normal[2] < 1e-6:
            continue
        cut = poly.intersection(sh.Polygon(tri[:, :2]))
        if cut.area < 0.00005:
            continue
        for piece in sh.get_parts(sh.constrained_delaunay_triangles(cut)):
            uv = sh.get_coordinates(piece)[:3]
            if piece.area < 0.00002:
                continue
            z = a[2] - (uv - a[:2]) @ normal[:2] / normal[2]
            t = np.column_stack((uv, z + height))
            if not piece.exterior.is_ccw:
                t = t[::-1]
            faces[material].append(t)


def dock(faces, mesh):
    # Parallel pale concrete runners interrupted by the darker launch beds.
    def apron(s0, s1, t0, t1):
        st = np.array([(s0, t0), (s1, t0), (s1, t1), (s0, t1)])
        return sh.Polygon(st @ np.array([[0.925, 0.38], [-0.38, 0.925]]) + [553, -804])

    for a, b, mat in [
        (-5.85, -4.15, CONCRETE),
        (-4.15, -0.85, STONE),
        (-0.85, 0.85, CONCRETE),
        (0.85, 4.15, STONE),
        (4.15, 5.85, CONCRETE),
    ]:
        drape(faces, mesh, apron(-11, 21, a, b), mat)
    drape(faces, mesh, apron(-11, 21, -7.35, -5.85), BUFF)
    # Facing to the quay. Follow its two straight reaches and side path.
    path = sh.LineString([(524, -723), (546.9, -738.2), (564.1, -783.5)])
    walk = path.buffer(1.94, cap_style="flat", join_style="mitre")
    cross = sh.LineString([(537, -762.8), (553.2, -756.2)]).buffer(1.2, cap_style="flat")
    drape(faces, mesh, walk.union(cross), CONCRETE)
    drape(faces, mesh, path.offset_curve(2.4).buffer(0.43, cap_style="flat"), STONE)


def put_in(faces, mesh):
    # One continuous earth opening upstream of the island. Ease the grass
    # edge around the retained tree and broaden gently towards the water.
    origin = np.array([-598.5, 1580.0])
    along = np.array([17.0, 27.0]) / np.hypot(17, 27)
    right = along[::-1] * [1, -1]
    s = np.linspace(-2.6, 26.0, 117)
    axis = 0.22 * np.sin(s * 0.61) - 0.48 * np.exp(-(((s - 18.1) / 2.7) ** 2))
    width = np.interp(s, [-2.6, 0.4, 4, 9, 14, 18, 21, 26], [0.04, 0.81, 1.19, 0.88, 1.3, 1.02, 1.8, 2.36])
    rim = []
    for side in (-1, 1):
        variation = 0.085 * np.sin(1.76 * s + side) + 0.046 * np.sin(3.1 * s - side)
        t = axis + side * np.maximum(0.05, width + variation)
        t[2:-2] = np.convolve(t, [0.08, 0.22, 0.40, 0.22, 0.08], mode="valid")
        rim.append(origin + s[:, None] * along + t[:, None] * right)
    patch = sh.Polygon(np.vstack((rim[0], rim[1][::-1])))
    assert patch.is_valid and patch.distance(sh.Point(-587.5, 1594.5)) > 0.82

    # Split at every mirrored soil UV fold in build.py. Otherwise a single
    # triangle can stretch a tiny region of the tree-well soil across metres.
    low = np.floor(np.array(patch.bounds[:2]) * 0.84).astype(int)
    high = np.ceil(np.array(patch.bounds[2:]) * 0.84).astype(int)
    x, y = np.mgrid[low[0] : high[0], low[1] : high[1]]
    grid = sh.box(x / 0.84, y / 0.84, (x + 1) / 0.84, (y + 1) / 0.84)
    local = mesh[sh.intersects_xy(patch.buffer(16), *mesh[:, :, :2].mean(1).T)]
    for cell in grid[sh.intersects(grid, patch)]:
        drape(faces, local, cell.intersection(patch), "/Game/MarketSquare/StreetLife/M_MS_Soil", 0.012)


def island_tip(faces, bed, stage, shoals):
    # Old flecks of the dry riverbed reach onto the vegetated upper island.
    # Continue the adjacent world-projected finish across just these faces.
    x, y, z = bed.transpose(2, 0, 1)
    east, north = x.mean(1), y.mean(1)
    tip = (east > -395) & (east < -374) & (north > 1347) & (north < 1377)
    exposed = (z - stage(x, y)).max(1) > -0.025
    cover = tip & exposed & (shoals(east, north) >= -0.08)
    faces["/Game/RegionalGround/MI_Ground_C320"].extend(bed[cover] + [0, 0, 0.012])


def stone(faces, rng, center, radii, height, tone):
    """One water-worn ledge. The submerged skirt ends inside the rock shelf."""
    # Sample more closely toward the water, where the shoulder turns steeply.
    # Use the same angular samples throughout to keep the outline star-shaped.
    extent = max(radii)
    sides, rows = (34, 7) if extent > 2 else (20, 5) if extent > 0.8 else (12, 3)
    phase, edge, grain = rng.uniform(0, 2 * np.pi, 3)
    angle = np.arange(sides) * 2 * np.pi / sides + phase
    radial = np.sin(np.linspace(0, np.pi / 2, rows + 1)[1:])
    r = np.repeat(radial, sides)
    a = np.tile(angle, rows)
    u, v = r * np.cos(a), r * np.sin(a)
    along = u * np.cos(grain) - v * np.sin(grain)
    across = u * np.sin(grain) + v * np.cos(grain)

    # Broad asymmetric lobes with smaller bites out of the rim. Keep the
    # crowned centre unwarped so the surface has no angular seam at its pole.
    outline = 1 + r * (
        0.13 * np.sin(3 * a + phase)
        + 0.075 * np.sin(4 * a + edge)
        + 0.046 * np.sin(7 * a - grain)
    )
    xy = np.column_stack((u - 0.16 * v, v + 0.09 * u)) * outline[:, None] * radii

    # An inclined, partly planed-off slab with one winding joint and a
    # shallower parallel incision. Vary the amount of surviving high ground.
    along, across, r = (np.r_[0.0, q] for q in (along, across, r))
    rise = np.sqrt(np.maximum(0, 1 - r ** rng.uniform(2.0, 3.6)))
    ridge = rise * (1 + 0.39 * along - 0.18 * across)
    plane = rng.uniform(0.66, 0.96) - 0.27 * along + 0.13 * across
    crown = (ridge + plane - np.hypot(ridge - plane, 0.085)) / 2
    joint = across + 0.09 * np.sin(4 * along + edge) - rng.uniform(-0.4, 0.4)
    # Scale cuts by the shorter axis to avoid knife edges on thin fragments.
    relief = min(1.0, min(radii) / (2 * height))
    fissure = 0.24 * np.exp(-((joint + 0.42) / 0.11) ** 2)
    crown -= relief * rise * (fissure + 0.09 * np.exp(-(joint / 0.12) ** 2))
    crown += relief * 0.057 * np.sin(10 * along + edge) * np.cos(8 * across + phase)
    crown += relief * 0.027 * np.sin(19 * across + 5 * along + phase) * np.cos(14 * along + grain)

    x, y, z = center
    top = np.column_stack((np.vstack(([0, 0], xy)) + [x, y], z + height * crown))
    # Keep one mineral tone across each crown. Per-triangle material changes
    # would reveal the tessellation even with continuous lighting normals.
    ring = np.arange(1, sides + 1)
    nxt = np.roll(ring, -1)
    strips = [np.column_stack((np.zeros_like(ring), ring, nxt))]
    for _ in range(rows - 1):
        strips.append(np.column_stack((ring, ring + sides, nxt + sides)))
        strips.append(np.column_stack((ring, nxt + sides, nxt)))
        ring += sides
        nxt += sides
    shell = top[np.concatenate(strips)]
    a, b, c = shell.transpose(1, 0, 2)
    assert (np.cross(b - a, c - a)[:, 2] > 0).all()
    faces[tone].extend(shell)

    foot = np.column_stack((xy[-sides:] * 1.06 + [x, y], np.full(sides, z - 0.92)))
    for k in range(sides):
        m = (k + 1) % sides
        faces[WET].extend(((foot[k], foot[m], top[ring[m]]), (foot[k], top[ring[m]], top[ring[k]])))


def ledges(faces, stage):
    # Preserve the existing C320 material slot order.
    for material in (SLATE, DARK, WET, BRIDGE + "Joint"):
        faces.setdefault(material, [])
    # Retain the original eight Falmouth groups. Freeze the two fragment
    # offsets (fractions of rx and ry) independently of surface sampling.
    sites = [
        (-867, 1759, 2.15, 3.1, -0.29, -0.36),
        (-850.5, 1758.5, 0.87, 1.08, -0.20, -0.56),
        (-877.5, 1824, 0.70, 0.90, 0.10, -0.04),
        (-904, 1850, 0.84, 1.08, 0.05, -0.80),
        (-906, 1845, 0.58, 1.14, 0.30, 0.19),
        (-908, 1840, 0.94, 1.25, 0.62, 0.17),
        (-910, 1839, 0.63, 0.87, 0.34, -0.72),
        (-989, 1776, 2.9, 1.15, 0.00, 0.12),
    ]
    rng = np.random.default_rng(1804)
    for i, (x, y, rx, ry, dx, dy) in enumerate(sites):
        base = stage(x, y)
        h = min(0.87, 0.36 * max(rx, ry))
        stone(faces, rng, [x, y, base], [rx, ry], h, SLATE)
        # The first shoulder faces the RockRise camera from the west.
        parts = (
            [(dx, 1.36, 0.38), (-0.83, dy, 0.53)]
            if i == 0
            else [(dx, 1.12, 0.36), (-0.89, dy, 0.48)]
        )
        for j, (ox, oy, size) in enumerate(parts):
            stone(
                faces,
                rng,
                [x + ox * rx, y + oy * ry, base],
                [rx * size, ry * size * 0.74],
                h * size * 1.22,
                DARK if j else BRIDGE + "Joint",
            )


def pack(meshes, stage, shoals, out, write, index, tiles=(1, 2, 315, 320, 321)):
    extra = {}
    for tile in tiles:
        stem = f"SM_WP_C{tile}_"
        faces = defaultdict(list)
        bed = meshes[stem + "riverbed_block"]
        if tile in (315, 320):
            mesh = np.concatenate((bed, meshes[stem + "terrain_block"]))
            if tile == 315:
                dock(faces, mesh)
            else:
                put_in(faces, mesh)
                ledges(faces, stage)
                island_tip(faces, bed, stage, shoals)
        # A warmer dry crown on each bar, clipped along an irregular contour.
        x, y, z = bed.transpose(2, 0, 1)
        h = z - stage(x, y)
        cut = h - 0.105 - 0.03 * np.cos(0.24 * x + 0.095 * y)
        sel = (shoals(x.mean(1), y.mean(1)) > 0.02) & (cut.max(1) > 0)
        if tile == 320:
            # Omit the disconnected 8 m² bright cap above the sports-field bar.
            sel &= ~((y.mean(1) > 1050) & (y.mean(1) < 1085))
        for tri, d in zip(bed[sel], cut[sel]):
            loop = []
            for a, b, m, n in zip(tri, tri[[1, 2, 0]], d, d[[1, 2, 0]]):
                if m > 0:
                    loop.append(a)
                if (m > 0) != (n > 0):
                    loop.append(a + (b - a) * (m / (m - n)))
            for i in range(1, len(loop) - 1):
                t = np.array([loop[0], loop[i], loop[i + 1]])
                if np.cross(t[1] - t[0], t[2] - t[0])[2] > 0.0001:
                    faces[BUFF].append(t + [0, 0, 0.018])
        if faces:
            label = stem + "water_pass"
            slots = [[k, len(v)] for k, v in faces.items()]
            extra[label] = write(out, label, np.concatenate(list(faces.values())), slots=slots)
    index(out, extra)
