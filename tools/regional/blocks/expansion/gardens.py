"""Grade-following garden boundaries and two level courts south of Hanover."""

from itertools import pairwise

from . import cemetery, pool
from .public import GRAVEL, GRID, Surface, kit, np, sh

IVORY = "/Game/MarketSquare/Exteriors_3L1/MI_3L_Ivory"


def open_pad(ground, data):
    """Set a rectangular slab just above the highest grade under its footprint."""
    from .public import FORMED, _pieces

    label = next(iter(data["streets"]))
    footprint = sh.Polygon(data["pad"])
    rect = footprint.minimum_rotated_rectangle
    corners = np.asarray(rect.exterior.coords)[:4]
    ends = (corners[::2] + corners[1::2]) * 0.5
    axis = ends[1] - ends[0]
    width = np.linalg.norm(corners[1] - corners[0])
    normal = np.array([-axis[1], axis[0]]) / np.linalg.norm(axis)
    levels = np.concatenate([z.ravel() for _, _, z in _pieces(ground, rect, ["ground"])])
    mesh = Surface(
        f"YD_{label}_Pad",
        "open pad",
        data["source"] + " Rectangular extent from VGIN. Slab thickness estimated.",
        ground,
    )
    mesh.origin = np.r_[ends.mean(0) @ GRID, levels.mean()]
    cemetery.sections(mesh)(
        ends, np.zeros(2), normal, width, levels.min() - 0.09, levels.max() + 0.095, FORMED
    )
    rows, meshes = [], {}
    mesh.emit(rows, meshes)
    return rows, meshes


def parking_lights(ground, data):
    """Pale steel posts and paired lamp heads on the shopping court."""
    rows, meshes = [], {}
    label = next(iter(data["streets"]))
    mesh = Surface(
        f"YD_{label}_Lights",
        "parking lights",
        data["source"] + " Paired heads, post positions and heights inferred.",
        ground,
    )
    band = cemetery.sections(mesh)
    for i, (x, y, bearing) in enumerate(data["parking_lights"]):
        center = np.array([x, y])
        angle = np.deg2rad(bearing)
        axis = np.array([np.cos(angle), np.sin(angle)])
        normal = np.array([-axis[1], axis[0]])
        z = ground.surface(center @ GRID)[0]
        if i == 0:
            mesh.origin = np.r_[center @ GRID, z]
        for half, depth, lo, hi, material in (
            (0.21, 0.42, -0.18, 0.42, GRAVEL),
            (0.073, 0.146, 0.41, 8.23, IVORY),
            (0.81, 0.092, 8.18, 8.27, IVORY),
            (0.34, 0.26, 8.24, 8.38, GRAVEL),
        ):
            ends = center + np.outer([-half, half], axis)
            band(ends, np.full(2, z), normal, depth, lo, hi, material)
        for direction in (-1, 1):
            ends = center + np.outer([-0.24, 0.24] + direction * np.ones(2), axis)
            band(ends, np.full(2, z), normal, 0.46, 8.09, 8.31, GRAVEL)
            band(ends, np.full(2, z), normal, 0.34, 8.04, 8.1, IVORY)
    mesh.emit(rows, meshes)
    return rows, meshes


def billboard(ground, data):
    """An unlettered panel. Fit each footing to the open lot."""
    rows, meshes = [], {}
    x, y, bearing = data["billboard"]
    center = np.array([x, y])
    theta = np.deg2rad(bearing)
    axis = np.array([np.cos(theta), np.sin(theta)])
    normal = np.array([-axis[1], axis[0]])
    label = next(iter(data["streets"]))
    mesh = Surface(
        f"YD_{label}_Board",
        "billboard",
        data["source"] + " Blank face. Dimensions and bracing estimated.",
        ground,
    )
    single = data.get("signpost", False)
    legs = [0.0] if single else [-3.54, -1.18, 1.18, 3.54]
    grade = [ground.surface((center + a * axis) @ GRID)[0] for a in legs]
    datum = max(grade)
    mesh.origin = np.r_[center @ GRID, datum]
    band = cemetery.sections(mesh)
    steel = (0.054, 0.058, 0.066)

    def beam(a, b, offset, low, high, depth, height, rgb=steel):
        points = center + np.outer([a, b], axis) + offset * normal
        faces = mesh.slots.setdefault(pool.PALETTE, [])
        first = len(faces)
        band(points, datum + np.array([low, high]), normal, depth, 0, height, pool.PALETTE)
        for i in range(first, len(faces)):
            xyz, tex, _ = faces[i]
            faces[i] = xyz, tex, [rgb] * 3

    if single:
        beam(-0.24, 0.24, 0, -0.28, -0.28, 0.48, 0.65, (0.33, 0.34, 0.32))
        beam(-0.117, 0.117, 0, 0.35, 0.35, 0.234, 4.94)
        beam(-1.34, 1.34, 0, 5.23, 5.23, 0.31, 1.77)
        for side in (-1, 1):
            beam(-1.26, 1.26, side * 0.162, 5.32, 5.32, 0.026, 1.59, (0.68, 0.69, 0.65))
            beam(-1.26, 1.26, side * 0.181, 5.32, 5.32, 0.018, 0.29, (0.33, 0.06, 0.04))
        mesh.emit(rows, meshes)
        return rows, meshes

    for x, z in zip(legs, grade):
        beam(x - 0.092, x + 0.092, 0, z - datum - 0.24, z - datum - 0.24,
             0.21, 7.86 + datum - z)
    for a, b in pairwise(legs):
        beam(a, b, 0.13, 0.74, 4.23, 0.063, 0.145)
        beam(a, b, -0.13, 4.23, 0.74, 0.063, 0.145)
    for z in (4.34, 6.0, 7.63):
        beam(-4.42, 4.42, 0.13, z, z, 0.11, 0.121)
    beam(-4.52, 4.52, 0.224, 4.31, 4.31, 0.098, 3.53, (0.33, 0.35, 0.36))
    beam(-4.45, 4.45, 0.286, 4.39, 4.39, 0.04, 3.37, (0.65, 0.64, 0.58))
    mesh.emit(rows, meshes)
    return rows, meshes


def edging(mesh, points, normal, width, height, material):
    band = cemetery.sections(mesh)
    grade = np.array([mesh.ground.surface(p @ GRID)[0] for p in points])
    band(points, grade, normal, width, -0.16, height, material)
    band(points, grade, normal, width + 0.065, height - 0.015, height + 0.058, GRAVEL)


def basin(ground, data):
    from .pool import PALETTE

    key = next(iter(data["streets"]))
    mesh = Surface(
        "YD_" + key + "_Basin",
        "fountain",
        data["source"]
        + " Small circular basin centered in the path crossing. Low stone hub and water finish inferred.",
        ground,
    )
    center = data["park"]["center"] @ GRID
    t = np.linspace(0, np.pi * 2, 41)
    xy = np.column_stack([np.cos(t), np.sin(t)])
    grade = np.array([ground.surface(p)[0] for p in center + xy * 1.92])
    if np.ptp(grade) > 0.15:
        raise ValueError("Basin site not level")
    mesh.origin = np.r_[center, grade.max()]

    def ring(r, z):
        return np.c_[r * xy, np.full(len(xy), z)]

    def band(inner, outer, material, rgb=(1, 1, 1)):
        for i in range(len(inner) - 1):
            for face in (
                (inner[i], inner[i + 1], outer[i + 1]),
                (inner[i], outer[i + 1], outer[i]),
            ):
                p = np.array(face)
                if np.linalg.norm(np.cross(p[1] - p[0], p[2] - p[0])) < 1e-8:
                    continue
                uv = (
                    np.c_[
                        p[:, 0] - p[:, 2] * np.sin(t[i]),
                        p[:, 1] + p[:, 2] * np.cos(t[i]),
                    ]
                    / 2.45
                )
                mesh.slots.setdefault(material, []).append(
                    ((p * [100, -100, 100]).tolist(), uv.tolist(), [rgb] * 3)
                )

    profile = [
        (1.88, -0.22),
        (1.88, 0.13),
        (1.79, 0.16),
        (1.79, 0.41),
        (1.88, 0.44),
        (1.88, 0.53),
        (1.54, 0.53),
        (1.54, 0.36),
    ]
    for i in range(1, len(profile)):
        band(ring(*profile[i - 1]), ring(*profile[i]), GRAVEL)
    band(ring(1.54, 0.36), ring(0.31, 0.36), PALETTE, (0.036, 0.29, 0.34))
    band(ring(0.31, 0.36), ring(0.24, 0.72), GRAVEL)
    band(ring(0.24, 0.72), ring(0.38, 0.81), GRAVEL)
    band(ring(0.38, 0.81), ring(0, 0.83), GRAVEL)
    rows, meshes = [], {}
    if data["park"].get("bronze"):
        mesh.slots["/Game/MarketSquare/Exteriors_3L1/MI_3L_dark"] = mesh.slots.pop(
            GRAVEL
        )
    mesh.emit(rows, meshes)
    return rows, meshes


def run(mesh, a, b, width, height, material):
    axis = np.array(b) - a
    length = np.linalg.norm(axis)
    n = np.array([-axis[1], axis[0]]) / length
    points = np.linspace(a, b, int(np.ceil(length / 1.6)) + 1)
    edging(mesh, points, n, width, height, material)


def patio_shade(mesh, bounds, *, pergola=False):
    """Light four-post shelter over a surveyed pad. Height and profile inferred."""
    x, y, u, v = bounds
    corners = np.array([[x, y], [u, y], [u, v], [x, v]])
    center = corners.mean(axis=0)
    posts = corners + 0.41 * np.sign(center - corners)
    levels = [mesh.ground.surface(p @ GRID)[0] for p in posts]
    eave = max(levels) + 2.22
    band = cemetery.sections(mesh)
    for p, z in zip(posts, levels, strict=True):
        ends = p + [[-0.054, 0], [0.054, 0]]
        band(ends, np.full(2, z), np.array([0, 1]), 0.108, -0.12, eave - z, IVORY)
    if pergola:
        for b in (y + 0.41, v - 0.41):
            band(np.array([[x + 0.11, b], [u - 0.11, b]]), np.full(2, eave),
                 np.array([0, 1]), 0.14, -0.02, 0.18, IVORY)
        for a in np.linspace(x + 0.41, u - 0.41, 10):
            band(np.array([[a, y + 0.11], [a, v - 0.11]]), np.full(2, eave),
                 np.array([-1, 0]), 0.086, 0.16, 0.31, IVORY)
        return
    xy = corners + 0.17 * np.sign(center - corners)
    top = np.c_[xy, np.full(4, eave + 0.14)]
    bottom = np.c_[xy, np.full(4, eave - 0.03)]

    def panel(a, b, c, color):
        p = np.array([a, b, c])
        world = np.c_[p[:, :2] @ GRID, p[:, 2]]
        xyz = (world - mesh.origin) * [100, -100, 100]
        uv = (p[:, :2] - center) + (p[:, 2:] - eave)
        mesh.slots.setdefault(pool.PALETTE, []).append(
            (xyz.tolist(), uv.tolist(), [color] * 3)
        )

    hem = (0.031, 0.066, 0.138)
    for i in range(4):
        panel(top[i - 1], top[i], np.r_[center, eave + 0.78], (0.054, 0.15, 0.31))
        panel(bottom[i], bottom[i - 1], np.r_[center, eave - 0.03], hem)
        panel(bottom[i - 1], bottom[i], top[i], hem)
        panel(bottom[i - 1], top[i], top[i - 1], hem)


def schoolyard(mesh, canopy=None, climber=None, tower=None):
    """Interpret the long striped shelter and a low climbing frame on the pad."""
    band = cemetery.sections(mesh)
    dark = "/Game/MarketSquare/Exteriors_3L1/MI_3L_dark"
    timber = "/Game/MarketSquare/Square/MI_Market_timber"

    def bar(a, b, width, lower, upper, material):
        ends = np.array([a, b])
        delta = ends[1] - ends[0]
        normal = np.array([-delta[1], delta[0]]) / np.linalg.norm(delta)
        band(ends, np.zeros(2), normal, width, lower, upper, material)

    def grade(x, y):
        return mesh.ground.surface([x, y] @ GRID)[0]

    if tower:
        a, b = tower
        level = grade(a, b) + 1.22
        for i in (a - 0.72, a + 0.72):
            for j in (b - 0.72, b + 0.72):
                bar((i - 0.065, j), (i + 0.065, j), 0.13, grade(i, j) - 0.14, level + 1.59, timber)
        for j in (b - 0.72, b + 0.72):
            bar((a - 0.74, j), (a + 0.74, j), 0.08, level + 0.55, level + 0.64, timber)
        bar((a - 0.85, b), (a + 0.85, b), 1.67, level - 0.15, level, timber)
        bar((a - 1, b), (a + 1, b), 1.94, level + 1.59, level + 1.76, dark)
        # A short chute rises to the timber platform. Seat the toe locally.
        end = a + 3.55
        band(np.array([[a + 0.85, b], [end, b]]),
             np.array([level, grade(end, b) + 0.18]), np.array([0, 1]),
             0.72, -0.07, 0, IVORY)
        for step in range(4):
            x = a - 1.02 - step * 0.32
            bar((x - 0.16, b), (x + 0.16, b), 0.79, -0.21 + grade(x, b),
                level - 0.24 * (step + 1), timber)
    if canopy:
        x, y, u, v = canopy
        feet = [(i, j) for i in np.linspace(x + 0.36, u - 0.36, 4) for j in (y + 0.3, v - 0.3)]
        eave = max(grade(*p) for p in feet) + 2.54
        for a, b in feet:
            bar((a - 0.07, b), (a + 0.07, b), 0.14, grade(a, b) - 0.09, eave, dark)
        for i, (a, b) in enumerate(pairwise(np.linspace(x, u, 22))):
            bar(((a + b) / 2, y), ((a + b) / 2, v), b - a, eave, eave + 0.14,
                IVORY if i % 3 == 1 else dark)
    if not climber:
        return
    a, b = climber
    level = grade(a, b) + 1.48
    for j in (b - 0.47, b + 0.47):
        for i in (a - 1.5, a + 1.5):
            bar((i - 0.06, j), (i + 0.06, j), 0.12, grade(i, j) - 0.08, level, timber)
        bar((a - 1.58, j), (a + 1.58, j), 0.1, level, level + 0.12, timber)
    for i in np.linspace(a - 1.36, a + 1.36, 9):
        bar((i, b - 0.42), (i, b + 0.42), 0.063, level + 0.04, level + 0.1, IVORY)


def fences(ground, data):
    """Local rails and posts, split at gates. Follow each surveyed grade."""
    key = next(iter(data["streets"]))
    mesh = Surface(
        "YD_" + key + "_Fences",
        "garden wall",
        data["source"] + " Garden gates and fence sections inferred.",
        ground,
    )
    plan = data["fences"]
    center = np.mean([np.r_[a, b].reshape(2, 2) for _, a, b in plan], axis=(0, 1))
    mesh.origin = np.r_[center @ GRID, ground.surface(center @ GRID)[0]]
    band = cemetery.sections(mesh)
    if "schoolyard" in data:
        schoolyard(mesh, **data["schoolyard"])
    for name in data.get("shaded_pads", ()):
        for bounds in data["yards"][name]["boxes"]:
            patio_shade(mesh, bounds)
    for name in data.get("pergolas", ()):
        for bounds in data["yards"][name]["boxes"]:
            patio_shade(mesh, bounds, pergola=True)
    for point in data.get("gate_piers", ()):
        # The wall end sits inside the brick pier. Keep the stone cap level.
        datum = np.full(2, ground.surface(point @ GRID)[0])
        for width, low, high, finish in (
            (0.57, -0.21, 1.47, kit.BRICK),
            (0.66, 1.46, 1.56, GRAVEL),
            (0.49, 1.55, 1.62, GRAVEL),
        ):
            ends = np.array(point) + [[-width / 2, 0], [width / 2, 0]]
            band(ends, datum, np.array([0, 1]), width, low, high, finish)
    court_posts = set()
    for kind, start, end in plan:
        a, b = map(np.asarray, (start, end))
        if kind == "border":
            run(mesh, a, b, 0.185, 0.37, kit.BRICK)
            continue
        if kind == "stone":
            run(mesh, a, b, 0.48, 0.92, GRAVEL)
            continue
        if kind == "brick":
            run(mesh, a, b, 0.23, 1.14, kit.BRICK)
            continue
        axis = b - a
        span = np.linalg.norm(axis)
        axis = axis / span
        normal = np.array([-axis[1], axis[0]])
        if kind == "court":
            # Follow both sloping runs between the gates. The dark steel
            # frame leaves the blue courts and the net tape visible.
            frame = "/Game/MarketSquare/Exteriors_3L1/MI_3L_dark"
            posts = np.linspace(a, b, int(np.ceil(span / 3.4)) + 1)
            grade = np.array([ground.surface(p @ GRID)[0] for p in posts])
            for p, datum in zip(posts, grade, strict=True):
                if tuple(p) in court_posts:
                    continue
                court_posts.add(tuple(p))
                ends = p + np.outer([-0.043, 0.043], axis)
                band(ends, np.full(2, datum), normal, 0.086, -0.14, 2.86, frame)
            for h in (0.14, 1.31, 2.76):
                band(posts, grade, normal, 0.045, h, h + 0.049, frame)
            continue
        centers = np.linspace(a, b, int(np.ceil(span / 1.85)) + 1)
        z = np.array([ground.surface(p @ GRID)[0] for p in centers])
        tall = kind in ("screen", "board")
        h = 1.63 if tall else 0.86
        stock = "/Game/MarketSquare/Exteriors_3L1/MI_3L_pale" if tall else IVORY
        if kind in ("board", "split rail"):
            stock = "/Game/MarketSquare/Square/MI_Market_timber"
        if kind == "board":
            # Broad vertical planks with narrow daylight gaps. Interpolate
            # the grade between posts so every plank meets both rails.
            for i in range(len(centers) - 1):
                run_len = np.linalg.norm(centers[i + 1] - centers[i])
                ticks = np.linspace(0.08, run_len - 0.08, round(run_len / 0.18) + 1)
                for left, right in pairwise(ticks):
                    d = np.array([left + 0.014, right - 0.014])
                    points = centers[i] + d[:, None] * axis
                    grade = z[i] + d / run_len * (z[i + 1] - z[i])
                    band(
                        points,
                        grade,
                        normal,
                        0.066,
                        0.055,
                        h - 0.065,
                        "/Game/MarketSquare/Block/MI_Block_fence",
                    )
        elif tall:
            band(centers, z, normal, 0.079, 0.055, h - 0.12, stock)
        for r in (0.24, h - 0.11):
            band(centers, z, normal, 0.115, r, r + 0.069, stock)
        for p, datum in zip(centers, z, strict=True):
            pair = np.stack([p - 0.081 * axis, p + 0.081 * axis])
            band(pair, np.full(2, datum), normal, 0.162, -0.14, h + 0.04, stock)
            if kind == "split rail":
                continue
            ends = np.stack([p - 0.095 * axis, p + 0.095 * axis])
            band(ends, np.full(2, datum), normal, 0.19, h + 0.021, h + 0.082, IVORY)
    rows, meshes = [], {}
    mesh.emit(rows, meshes)
    return rows, meshes


def memorial(ground, data):
    """Low dark bronze silhouette on pale dressed stone east of the flag."""
    from .pool import PALETTE

    rows, meshes = [], {}
    mesh = Surface(
        "YD_AH_Bronze",
        "memorial",
        data["source"]
        + " Small display on a low plinth. Dark metal profile and stone trim inferred.",
        ground,
    )
    center = np.array([-454.98, -133.39])
    grade = ground.surface(center @ GRID)[0]
    mesh.origin = np.r_[center @ GRID, grade]
    band = cemetery.sections(mesh)

    def block(x, width, depth, lo, hi):
        band(
            center + [[x - width / 2, 0], [x + width / 2, 0]],
            np.full(2, grade),
            np.array([0, 1]),
            depth,
            lo,
            hi,
            GRAVEL,
        )

    block(0, 2.54, 1.26, -0.25, 0.17)
    block(0, 2.35, 1.09, 0.166, 0.58)
    block(0, 2.48, 1.17, 0.56, 0.67)
    for x in (-0.68, 0.51):
        block(x, 0.32, 0.72, 0.65, 0.88)
    angles = np.linspace(0, np.pi * 2, 17)

    def ring(x, r):
        uv = np.c_[np.full_like(angles, x), r * np.cos(angles)]
        return np.c_[uv @ GRID, 1.027 + r * np.sin(angles)]

    prev = ring(-1.12, 0)
    for x, r in [
        (-1.12, 0.182),
        (-0.99, 0.211),
        (-0.94, 0.186),
        (-0.74, 0.19),
        (-0.72, 0.205),
        (-0.64, 0.205),
        (-0.61, 0.183),
        (0.46, 0.158),
        (0.48, 0.182),
        (0.55, 0.182),
        (0.58, 0.152),
        (1.12, 0.14),
        (1.17, 0.176),
        (1.26, 0.176),
        (1.26, 0),
    ]:
        cur = ring(x, r)
        for i in range(16):
            for tri in (
                (prev[i], prev[i + 1], cur[i + 1]),
                (prev[i], cur[i + 1], cur[i]),
            ):
                a, b, c = tri
                if np.linalg.norm(np.cross(b - a, c - a)) < 1e-9:
                    continue
                slot = mesh.slots.setdefault(PALETTE, [])
                slot.append(
                    (
                        (np.asarray(tri) * [100, -100, 100]).tolist(),
                        [(0, 0), (1, 0), (1, 1)],
                        [(0.035, 0.054, 0.048)] * 3,
                    )
                )
        prev = cur
    mesh.emit(rows, meshes)
    return rows, meshes


def bed(ground, data):
    code = next(iter(data["streets"]))
    mesh = Surface(
        "YD_" + code + "_Bed",
        "garden wall",
        data["source"] + " Low planting border, estimated dimensions.",
        ground,
    )
    x, y, a, b = data["edging"]
    center = np.array([(x + a) / 2, (y + b) / 2]) @ GRID
    mesh.origin = np.r_[center, ground.surface(center)[0]]
    for i in (x, a):
        run(mesh, (i, y), (i, b), 0.18, 0.21, kit.BRICK)
    for j in (y, b):
        run(mesh, (x + 0.095, j), (a - 0.095, j), 0.18, 0.21, kit.BRICK)
    rows, meshes = [], {}
    mesh.emit(rows, meshes)
    return rows, meshes


def planter(ground, source):
    mesh = Surface(
        "YD_P_Planter",
        "garden wall",
        source
        + " Pale planter edge along the rear of Sophia hotel court. Profile estimated.",
        ground,
    )
    mesh.origin = np.r_[[67, -277] @ GRID, 10.0]
    run(mesh, (67.35, -298), (67.35, -255), 0.19, 0.245, IVORY)
    for y in [-298, -255]:
        run(mesh, (67.46, y), (71.56, y), 0.19, 0.245, IVORY)
    rows, meshes = [], {}
    mesh.emit(rows, meshes)
    return rows, meshes


def walls(ground, source):
    mesh = Surface(
        "YD_Q_Wall",
        "garden wall",
        source
        + " Ivory garden wall at the church, brick returns around rear pools. Positions and heights inferred.",
        ground,
    )
    mesh.origin = np.r_[[-188, -278] @ GRID, 19.0]
    # Let the curved wall run into the east tower and the flat rear wing.
    angle = np.linspace(-np.pi / 2, np.pi / 2, 25)
    normal = np.c_[-np.cos(angle), -np.sin(angle)]
    arc = [-144.8, -265.75] - 9.1 * normal
    edging(mesh, arc, normal, 0.31, 0.83, IVORY)
    run(mesh, (-153.06, -256.65), (-144.8, -256.65), 0.31, 0.83, IVORY)
    run(mesh, (-145.42, -274.85), (-144.8, -274.85), 0.31, 0.83, IVORY)
    for a, b in [
        ((-232.44, -297.8), (-232.44, -273.24)),
        ((-243.2, -297.8), (-232.61, -297.8)),
        ((-204.74, -286.54), (-193.67, -286.54)),
        ((-193.53, -286.54), (-193.53, -273.12)),
    ]:
        run(mesh, a, b, 0.28, 1.2, kit.BRICK)
    rows, meshes = [], {}
    mesh.emit(rows, meshes)
    return rows, meshes


def pools():
    body = sh.box(-240.36, -293.04, -235.34, -282.96)
    steps = sh.box(-239.04, -282.98, -236.64, -281.87)
    large = sh.orient_polygons(body | steps)
    # The concave re-entrant corners of a stepped outline cannot be
    # triangulated by a radial fan. Use faceted corners at the head.
    large = large.convex_hull
    yield (
        "YD_Q_Hanover",
        sh.box(-243.2, -297.24, -232.98, -280.25),
        large,
        20.77,
        20.67,
        (-241.3, -296.94, 6.5, 1.96, 22),
    )
    t = np.arange(40) * np.pi / 20
    oval = sh.Polygon(np.c_[-199 + 2.7 * np.cos(t), -280 + 4.07 * np.sin(t)])
    yield (
        "YD_Q_Garden",
        sh.box(-203.68, -285.39, -194.32, -274.61),
        oval,
        20.49,
        20.39,
        None,
    )


def courts(ground, source):
    rows, meshes = walls(ground, source)
    for key, area, water, deck, level, arbor in pools():
        note = (
            source
            + " Rear pool and pale surround. VGIN:2317100 interpreted as water. Deck and white pergola estimated."
        )
        origin = np.asarray(area.centroid.coords[0])
        more, shapes = pool.terrace_mesh(
            ground, key, note, area, water, origin, deck, level, arbor
        )
        rows.extend(more)
        meshes.update(shapes)
    return rows, meshes
