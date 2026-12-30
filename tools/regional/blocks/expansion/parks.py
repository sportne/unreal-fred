"""Park furnishings. Estimated monument profiles and court lines."""

from .cemetery import sections
from .pool import PALETTE
from .public import GRAVEL, GRID, Surface, kit, np, sh


def rotary(center):
    """A pale apron with four bowed paths to the side walks."""
    c = np.asarray(center)
    t = np.linspace(0, 1, 10)[:, None]
    routes = [sh.Point(c).buffer(6.04, quad_segs=14)]
    for u in (-1, 1):
        for v in (-1, 1):
            p, q, r = (
                c + [u * 3.11, v * 3.93],
                c + [u * 6.58, v * 10.61],
                c + [u * 11.92, v * 11.98],
            )
            arc = (1 - t) ** 2 * p + 2 * t * (1 - t) * q + t**2 * r
            routes.append(sh.LineString(arc).buffer(0.81, cap_style="flat"))
    return sh.union_all(routes)


def monument(ground, data):
    key = next(iter(data["streets"]))
    shape, x, y = data["monument"]
    mesh = Surface(
        "YD_" + key + "_Monument",
        "memorial",
        data["source"]
        + " Estimated stepped stone silhouette and finish. No inscriptions reproduced.",
        ground,
    )
    at = [x, y] @ GRID
    mesh.origin = np.r_[at, ground.surface(at)[0]]

    def profile(steps, rgb=None, count=4):
        angles = np.linspace(0, 2 * np.pi, count, endpoint=False)
        if count == 4:
            angles += np.pi / 4
        unit = np.c_[np.cos(angles), np.sin(angles)] * (np.sqrt(2) if count == 4 else 1)

        def face(a, b, c):
            uv = np.asarray([a, b, c])
            local = np.c_[uv[:, :2] @ GRID, uv[:, 2]]
            mat = PALETTE if rgb else GRAVEL
            mesh.slots.setdefault(mat, []).append(
                (
                    (local * [100, -100, 100]).tolist(),
                    np.c_[uv[:, 0] + uv[:, 1], uv[:, 2]].tolist(),
                    [rgb or (1, 1, 1)] * 3,
                )
            )

        last = None
        for z, width, depth, u, v in steps:
            ring = np.c_[unit * [width, depth] + [u, v], np.full(count, z)]
            for i in range(count):
                if last is not None:
                    face(last[i - 1], last[i], ring[i])
                    face(last[i - 1], ring[i], ring[i - 1])
                else:
                    face(ring[i], ring[i - 1], (u, v, z))
            last = ring
        for i in range(count):
            face(last[i - 1], last[i], (u, v, z))

    def stone(*levels):
        profile([(z, w, w, 0, 0) for z, w in levels])

    if shape == "tablet":
        stone((-0.6, 1.44), (0.22, 1.44), (0.22, 1.21), (0.41, 1.21))
        profile(
            [
                (0.4, 1.02, 0.72, 0, 0),
                (0.71, 1.02, 0.72, 0, 0),
                (0.79, 0.86, 0.54, 0, 0),
                (2.39, 0.86, 0.54, 0, 0),
                (2.59, 0.77, 0.44, 0, 0),
            ],
            (0.089, 0.082, 0.074),
        )
    elif shape == "obelisk":
        stone(
            (-0.66, 1.83),
            (0.21, 1.83),
            (0.21, 1.57),
            (0.48, 1.57),
            (0.48, 1.32),
            (0.70, 1.32),
            (0.70, 1.14),
            (0.85, 1.14),
            (0.98, 0.98),
            (2.17, 0.98),
            (2.17, 1.13),
            (2.36, 1.13),
            (2.52, 0.83),
            (2.52, 0.62),
            (7.45, 0.408),
            (8.31, 0.015),
        )
    else:
        stone(
            (-0.54, 1.59),
            (0.16, 1.59),
            (0.16, 1.34),
            (0.37, 1.34),
            (0.37, 1.03),
            (0.73, 1.03),
            (0.86, 0.82),
            (1.01, 0.82),
            (1.13, 0.71),
            (3.14, 0.65),
            (3.14, 0.79),
            (3.34, 0.79),
            (3.48, 0.61),
        )
        # Simple cast bronze, hem, coat, arms, neck and head. The stance
        # and viewing direction are inferred from a distant silhouette.
        tone = (0.038, 0.056, 0.049)
        profile([(3.46, 0.51, 0.44, 0, 0), (3.58, 0.51, 0.44, 0, 0)], tone, 10)
        for s in (-1, 1):
            profile(
                [
                    (3.57, 0.118, 0.195, 0.16 * s, -0.028),
                    (3.71, 0.118, 0.184, 0.16 * s, -0.025),
                    (3.79, 0.092, 0.117, 0.16 * s, 0.04),
                    (4.33, 0.145, 0.185, 0.14 * s, 0),
                ],
                tone,
                8,
            )
            profile(
                [
                    (4.47, 0.082, 0.085, 0.30 * s, -0.207),
                    (4.69, 0.097, 0.103, 0.37 * s, -0.11),
                    (4.82, 0.109, 0.131, 0.36 * s, -0.072),
                    (5.14, 0.118, 0.159, 0.292 * s, 0),
                    (5.23, 0.065, 0.068, 0.261 * s, 0),
                ],
                tone,
                8,
            )
        profile(
            [
                (3.93, 0.354, 0.26, 0, 0.059),
                (4.17, 0.381, 0.265, 0, 0.025),
                (4.79, 0.263, 0.203, 0, 0),
                (5.14, 0.339, 0.24, 0, -0.024),
                (5.25, 0.269, 0.173, 0, -0.024),
                (5.29, 0.113, 0.119, 0, -0.021),
                (5.37, 0.112, 0.122, 0, -0.042),
                (5.41, 0.15, 0.176, 0, -0.072),
                (5.57, 0.165, 0.181, 0, -0.069),
                (5.69, 0.119, 0.124, 0, -0.037),
                (5.73, 0.061, 0.079, 0, -0.038),
            ],
            tone,
            10,
        )
    return mesh


def courts(spec):
    x, y = spec
    yield x, y, True
    for i in range(4):
        for side in (-1, 1):
            yield x + 5.06 * side, y + 24.38 + 16.78 * i, False


def lines(spec):
    return court_lines(courts(spec))


def court_lines(layout):
    marks = []
    for x, y, tennis in layout:
        w, h, inner = (5.485, 11.885, 6.4) if tennis else (3.05, 6.705, 2.13)
        marks.append(
            sh.box(x - w, y - h, x + w, y + h).boundary.buffer(0.04, join_style="mitre")
        )
        if tennis:
            marks.append(
                sh.box(x - 4.115, y - inner, x + 4.115, y + inner).boundary.buffer(
                    0.04, join_style="mitre"
                )
            )
            for dx in (-4.115, 4.115):
                marks.append(sh.box(x + dx - 0.04, y - h, x + dx + 0.04, y + h))
            marks.append(sh.box(x - 0.04, y - inner, x + 0.04, y + inner))
        else:
            for side in (-1, 1):
                marks.append(
                    sh.box(
                        x - w, y + side * inner - 0.04, x + w, y + side * inner + 0.04
                    )
                )
                marks.append(sh.box(x - 0.04, y + side * inner, x + 0.04, y + side * h))
    return sh.union_all(marks)


def build(ground, data):
    rows, meshes = [], {}
    if "monument" in data:
        monument(ground, data).emit(rows, meshes)
    if "rackets" not in data:
        return rows, meshes
    spec = data["rackets"]
    note = data["source"] + " Playing court layouts, boundaries and nets estimated."
    paint = Surface("YD_BT_Lines", "field paint", note, ground)
    paint.lay(lines(spec), ["ground"], kit.STRIPE, lift=0.014)
    paint.emit(rows, meshes)
    mesh = Surface("YD_BT_Rails", "garden wall", note, ground)
    center = spec @ GRID
    mesh.origin = np.r_[center, ground.surface(center)[0]]
    band = sections(mesh)
    frame = "/Game/MarketSquare/Exteriors_3L1/MI_3L_dark"
    tape = "/Game/MarketSquare/Exteriors_3L1/MI_3L_Ivory"

    def span(a, b, net=False):
        axis = np.subtract(b, a)
        length = np.linalg.norm(axis)
        axis = axis / length
        n = np.array([-axis[1], axis[0]])
        posts = np.linspace(a, b, 2 if net else int(np.ceil(length / 3.45)) + 1)
        grade = np.array([ground.surface(p @ GRID)[0] for p in posts])
        for p, z in zip(posts, grade, strict=True):
            band(
                p + np.array([-0.042, 0.042])[:, None] * axis,
                np.full(2, z),
                n,
                0.084,
                -0.1,
                1.07 if net else 2.84,
                frame,
            )
        if net:
            for h in (0.13, 0.315, 0.50, 0.685, 0.87):
                band(posts, grade, n, 0.021, h, h + 0.031, frame)
            band(posts, grade, n, 0.038, 0.90, 0.952, tape)
        else:
            for h in (0.18, 1.35, 2.72):
                band(posts, grade, n, 0.048, h, h + 0.055, frame)

    for x, y, tennis in courts(spec):
        w = 5.94 if tennis else 3.36
        span((x - w, y), (x + w, y), True)
    x, y = spec
    for a, b in [(-15.34, 15.58), (16.68, 83.15)]:
        for dx in (-10.17, 10.17):
            span((x + dx, y + a), (x + dx, y + b))
        for dy in (a, b):
            span((x - 10.12, y + dy), (x - 0.96, y + dy))
            span((x + 0.96, y + dy), (x + 10.12, y + dy))
    mesh.emit(rows, meshes)
    return rows, meshes
