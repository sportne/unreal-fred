"""Chatham. Fitted walks and walled garden in the manor's local frame."""

import random
from collections import defaultdict
from functools import cache
from itertools import pairwise
from math import cos, hypot, pi, sin

from expansion import hvpublic
from expansion.public import np, sh

from .manor import ORIGIN, A, B, c, en

PAVER = "/Game/MarketSquare/Detail/M_MS_Brick"
HEDGE = "/Game/MarketSquare/Square/MI_Market_hedge"
LEAF = "/Game/MarketSquare/Square/MI_Market_leaf"
SOIL = "/Game/MarketSquare/StreetLife/M_MS_Soil"
WALL = "Whitewash"
IRON = "Sash"
GATE = 66.4
CROSS = 11.3
RIVER = -4.2
PARKING = [(30, CROSS), (35.7, 17.3), (45, 21)]


@cache
def terrain():
    ground = dict(hvpublic.patch(ORIGIN, 120))["ground"].copy()
    points = ground[:, :, :2]
    points[:] = (points - ORIGIN) @ np.array([[A, B], [-B, A]])
    shapes = sh.polygons(points)
    keep = sh.intersects(shapes, sh.box(-44, -34, 50, 85))
    ground, shapes = ground[keep], shapes[keep]
    normals = np.cross(ground[:, 1] - ground[:, 0], ground[:, 2] - ground[:, 0])
    return shapes, sh.STRtree(shapes), ground[:, 0], normals[:, :2] / normals[:, 2:]


def grade(x, y):
    _, index, start, slope = terrain()
    i = index.query(sh.Point(x, y), predicate="intersects")[0]
    return start[i, 2] - ([x, y] - start[i, :2]) @ slope[i]


def layout():
    """Paths and approximate terrace. Keep the river lawn open off axis."""
    b = sh.box
    slate = sh.union_all(
        [
            b(-0.62, -31, 0.62, -2.97),
            b(-30.62, RIVER - 0.62, 30.62, RIVER + 0.62),
            b(-30.62, CROSS - 0.62, 30.62, CROSS + 0.62),
            b(-0.62, 9, 0.62, GATE),
            b(-16, 8.52, 16, 13.64),
            *(b(x - 0.62, RIVER - 0.62, x + 0.62, 35) for x in (-30, 30)),
            *(b(x - 0.75, RIVER, x + 0.75, -1.68) for x in (-13.525, 13.525)),
        ]
    )
    brick = (
        sh.union_all(
            [
                b(-0.915, GATE, 0.915, 82),
                b(-30.92, 81.085, 30.92, 82.915),
                b(-30.62, 35, -29.38, 82),
                b(29.38, 35, 30.62, 82),
                sh.LineString(PARKING).buffer(
                    0.915, cap_style="flat", join_style="round"
                ),
                sh.Point(*PARKING[-1]).buffer(1.95, quad_segs=8),
            ]
        )
        - slate
    )
    return slate, brick


def stones(region):
    """Course changes across the terrace. Narrow dark joints over a continuous bed."""
    rng = random.Random(106)
    # The long axial strips take two unequal stones across. Cut the remainder
    # against a staggered field so the courses run along the house.
    for strip, start, end in [
        (sh.box(-0.62, -31, 0.62, RIVER - 0.62), -31, RIVER - 0.62),
        (sh.box(-0.62, 13.64, 0.62, GATE), 13.64, GATE),
    ]:
        region -= strip
        for l, r in pairwise(np.linspace(start, end, round((end - start) / 0.53) + 1)):
            split = rng.choice([-0.174, 0, 0.174])
            cuts = [-0.62, 0.62] if rng.random() < 0.19 else [-0.62, split, 0.62]
            for a, b in pairwise(cuts):
                yield sh.box(a + 0.008, l + 0.008, b - 0.008, r - 0.008)
    rows = [
        RIVER - 0.62,
        RIVER,
        RIVER + 0.62,
        -1.66,
        8.52,
        10.68,
        11.3,
        11.92,
        13.64,
        35,
    ]
    for bottom, top in pairwise(rows):
        for y, Y in pairwise(
            np.linspace(bottom, top, round((top - bottom) / 0.61) + 1)
        ):
            row = region & sh.box(-31, y, 31, Y)
            for part in sh.get_parts(row):
                if part.area < 0.01:
                    continue
                x, _, X, _ = part.bounds
                if X - x < 1.6:
                    cuts = [x, (x + X) / 2 + rng.uniform(-0.12, 0.12), X]
                else:
                    cuts = list(np.linspace(x, X, round((X - x) / 0.94) + 1))
                    for i in range(1, len(cuts) - 1):
                        cuts[i] += rng.uniform(-0.28, 0.28)
                for a, b in pairwise(cuts):
                    tile = (part & sh.box(a, y, b, Y)).buffer(
                        -0.008, join_style="mitre"
                    )
                    if tile.area > 0.01:
                        yield tile


class Garden:
    def __init__(self):
        self.mesh = defaultdict(list)
        self.solid = defaultdict(list)
        self.rng = random.Random(181367)

    def face(self, mat, *points, block=False):
        pts = [en(*p) for p in points]
        c.add(self.mesh, mat, *pts)
        if block:
            c.add(self.solid, mat, *pts)

    def pave(self, region, mat, height, bottom=None, collision=False):
        # Split at every terrain edge. Independently sampling the corners of a
        # slab can bury its middle at a change of grade.
        shapes, index, start, slope = terrain()
        area = 0
        left, low, right, high = region.bounds

        def coat(*pts):
            if mat != SOIL:
                self.face(mat, *pts)
                return
            # The soil tile has a brick border. Use the loam in its middle
            # for both the bed and its narrow return down to the lawn.
            xy = [c.ue(en(*p)) for p in pts]
            if len(pts) == 4:
                # Vertical return, ordered top A, bottom A, bottom B, top B.
                # Map distance along the rim and down the face. Keep even
                # short terrain cuts distinct at half-precision UV storage.
                a, b = pts[0], pts[3]
                du = min(0.315, max(0.002, hypot(b[0] - a[0], b[1] - a[1]) / 6))
                dv = (height - bottom) / 6
                uv = [
                    (0.5 + u, 0.5 + v)
                    for u, v in ((-du, -dv), (-du, dv), (du, dv), (du, -dv))
                ]
            else:
                uv = [
                    (
                        0.185 + 0.63 * (x - left) / (right - left),
                        0.815 - 0.63 * (y - low) / (high - low),
                    )
                    for x, y, _ in pts
                ]
            for i in range(1, len(pts) - 1):
                ids = (0, i, i + 1)
                self.mesh[SOIL].append(
                    ([xy[k] for k in ids], [uv[k] for k in ids], [(1.0, 1.0, 1.0)] * 3)
                )

        for i in sorted(index.query(region)):
            portion = sh.remove_repeated_points(region & shapes[i], 0.0001)
            if not portion.area:
                continue

            def vertex(q, h, i=i):
                return *q, start[i, 2] - (q - start[i, :2]) @ slope[i] + h

            tris = sh.get_parts(sh.constrained_delaunay_triangles(portion))
            area += sum(sh.area(tris))
            for tri in sh.orient_polygons(tris):
                pts = [vertex(q, height) for q in sh.get_coordinates(tri)[:3]]
                if collision:
                    c.add(self.solid, mat, *(en(*p) for p in pts))
                else:
                    coat(*pts)
            if bottom is not None:
                for line in sh.get_parts(
                    sh.orient_polygons(region).boundary & shapes[i]
                ):
                    for a, b in pairwise(sh.get_coordinates(line)):
                        if np.linalg.norm(a - b) > 0.0001:
                            coat(
                                vertex(a, height),
                                vertex(a, bottom),
                                vertex(b, bottom),
                                vertex(b, height),
                            )
        assert abs(area - region.area) < 1e-5, (mat, area, region.area)

    def walks(self):
        slate, brick = layout()
        self.pave(slate | brick, "Stone", 0.022, collision=True)
        self.pave(slate, IRON, 0.014, -0.018)
        for slab in stones(slate):
            self.pave(slab, "Ash", 0.022, 0.013)
        self.pave(brick, PAVER, 0.022, -0.018)

    def box(self, mat, x, y, w, d, lo, hi, block=False):
        base = [
            (x + a * w / 2, y + b * d / 2, lo)
            for a, b in [(-1, -1), (1, -1), (1, 1), (-1, 1)]
        ]
        top = [(u, v, hi) for u, v, z in base]
        self.face(mat, *top, block=block)
        self.face(mat, *base[::-1], block=block)
        for i in range(4):
            self.face(mat, base[i - 1], base[i], top[i], top[i - 1], block=block)

    def wall(self, a, b):
        # 18-inch piers at about 11 feet. Step short bays on the slope.
        x, y = a
        dx, dy = b[0] - x, b[1] - y
        n = round(hypot(dx, dy) / 3.35)
        for i in range(n + 1):
            u, v = x + i * dx / n, y + i * dy / n
            z = grade(u, v)
            self.box(WALL, u, v, 0.46, 0.46, z - 0.17, z + 2.18, True)
            self.box("Stone", u, v, 0.51, 0.51, z + 2.175, z + 2.24)
            if i < n:
                m, k = u + dx / n / 2, v + dy / n / 2
                h = grade(m, k)
                w, d = (abs(dx) / n - 0.41, 0.21) if dx else (0.21, abs(dy) / n - 0.41)
                self.box(WALL, m, k, w, d, h - 0.18, h + 2.06, True)
                self.box(
                    "Stone",
                    m,
                    k,
                    w + (0.02 if dx else 0.055),
                    d + (0.055 if dx else 0.02),
                    h + 2.06,
                    h + 2.131,
                )

    def urn(self, x, y, z):
        def point(r, h, k):
            t = 2 * pi * k / 12
            return x + r * cos(t), y + r * sin(t), z + h

        profile = [
            (0.15, 0),
            (0.15, 0.048),
            (0.074, 0.093),
            (0.133, 0.124),
            (0.193, 0.26),
            (0.177, 0.296),
            (0.205, 0.314),
            (0.205, 0.345),
            (0.15, 0.345),
            (0.116, 0.242),
        ]
        for k in range(12):
            for a, b in pairwise(profile):
                self.face(
                    "Zinc",
                    point(*a, k),
                    point(*a, k + 1),
                    point(*b, k + 1),
                    point(*b, k),
                )
            self.face(
                IRON,
                (x, y, z + 0.242),
                point(*profile[-1], k),
                point(*profile[-1], k + 1),
            )

    def gates(self):
        # The nearest occupied tree to the NW pier is at (-2.89, 67.58).
        for sign, end in [(-1, -39), (1, 35.7)]:
            self.wall((sign * 3.42, GATE), (sign * 28.33, GATE))
            self.wall((sign * 31.67, GATE), (end, GATE))
            self.wall((end, GATE - 0.43), (end, 19 if sign > 0 else 14))
            self.wall((end, 7), (end, 15.55 if sign > 0 else 8.7))
            x = 1.36 * sign
            z = grade(x, GATE)
            self.box(WALL, x, GATE, 0.46, 0.46, z - 0.1, z + 2.2, True)
            self.box("Stone", x, GATE, 0.504, 0.504, z + 2.195, z + 2.267)
            self.urn(x, GATE, z + 2.267)
            self.box(WALL, 2.39 * sign, GATE, 1.63, 0.23, z - 0.1, z + 0.68, True)
            self.box("Stone", 2.39 * sign, GATE, 1.64, 0.275, z + 0.68, z + 0.756, True)
            # Fixed iron lights on the masonry and both gate leaves held open.
            for fixed in [True, False]:

                def bar(u, w, d, l, h, fixed=fixed, sign=sign, z=z):
                    if fixed:
                        self.box(IRON, sign * (2.39 + u), GATE, w, d, z + l, z + h)
                    else:
                        self.box(
                            IRON,
                            sign * 1.128,
                            GATE - 0.69 + u,
                            d,
                            w,
                            z + l,
                            z + h,
                        )

                length = 1.649 if fixed else 1.13
                low = 0.785 if fixed else 0.154
                for h in (low, 1.86):
                    bar(0, length, 0.045, h, h + 0.047)
                for u in np.linspace(
                    -length / 2 + 0.064, length / 2 - 0.064, 11 if fixed else 8
                ):
                    bar(u, 0.026, 0.031, low - 0.042, 2.016)
                    bar(u, 0.04, 0.04, 1.978, 2.035)
                # Full panel in collision so the capsule cannot squeeze
                # between the rods even when approaching obliquely.
                cx, cy, w, d = (
                    (2.39 * sign, GATE, length, 0.03)
                    if fixed
                    else (1.128 * sign, GATE - 0.69, 0.03, length)
                )
                for k in [-1, 1]:
                    p = [
                        (cx - w / 2, cy - d / 2, z + low),
                        (cx + w / 2, cy + d / 2, z + low),
                        (cx + w / 2, cy + d / 2, z + 2),
                        (cx - w / 2, cy - d / 2, z + 2),
                    ]
                    c.add(self.solid, IRON, *(en(*q) for q in p[::k]))

    def pergola(self):
        # Open U along the SE garden. Wall-side beams return toward the walk.
        for a, b, n in [
            ((9, 36), (27, 36), 5),
            ((27, 36), (27, 65.9), 8),
            ((27, 65.9), (9, 65.9), 5),
        ]:
            x, y = a
            X, Y = b
            for i in range(n):
                u, v = x + (X - x) * i / n, y + (Y - y) * i / n
                z = grade(u, v)
                self.box(WALL, u, v, 0.445, 0.445, z - 0.085, 31.10, True)
                self.box("Stone", u, v, 0.53, 0.53, 31.095, 31.20)
            self.box(
                "DeepPine",
                (x + X) / 2,
                (y + Y) / 2,
                abs(X - x) + 0.19,
                abs(Y - y) + 0.19,
                31.2,
                31.425,
                True,
            )
        self.box(WALL, 9, 65.9, 0.445, 0.445, 28.2, 31.2, True)

    def spray(self, a, b, d, scale=1):
        """Root a short folded spray inside the actual face, in its outward frame."""
        rng = self.rng
        a, b, d = np.array([a, b, d])
        normal = np.cross(b - a, d - a)
        normal /= np.linalg.norm(normal)
        u = b - a
        u /= np.linalg.norm(u)
        angle = rng.uniform(-pi, pi)
        u = cos(angle) * u + sin(angle) * np.cross(normal, u)
        v = np.cross(normal, u)
        root = (a + b + d) / 3
        tip = u * rng.uniform(0.065, 0.113) * scale
        wing = v * rng.uniform(0.045, 0.074) * scale
        lift = normal * scale
        self.face(
            LEAF if rng.random() < 0.35 else HEDGE,
            root - lift * 0.021,
            root + tip * 0.32 - wing + lift * 0.011,
            root + tip + lift * rng.uniform(0.036, 0.068),
            root + tip * 0.32 + wing + lift * 0.023,
        )

    def shrub(self, x, y, w, d, h, mat, flower=None, *, clipped=False):
        z = grade(x, y)
        rng = self.rng
        n = 11 if clipped else 7 if h > 0.56 else 6
        angle = rng.random() * 2 * pi
        profile = (
            ((-0.16, 0.57), (0.2, 0.951), (0.51, 1), (0.763, 0.875), (0.923, 0.54))
            if clipped
            else ((-0.16, 0.68), (0.39, 1), (0.81, 0.76))
        )
        rings = []
        for rise, r in profile:
            ring = []
            for i in range(n):
                t = angle + (i + rng.uniform(-0.13, 0.13)) * 2 * pi / n
                radius = r * rng.uniform(0.93, 1.07)
                ring.append(
                    (
                        x + w * cos(t) * radius,
                        y + d * sin(t) * radius,
                        z + h * (rise + rng.uniform(-0.066, 0.066)),
                    )
                )
            if rings:
                prev = rings[-1]
                for i, point in enumerate(ring):
                    self.face(mat, prev[i - 1], prev[i], point, ring[i - 1])
                    if (clipped and rise > 0.38) or (rise > 0.67 and i % 2 == 0):
                        self.spray(prev[i - 1], point, ring[i - 1], min(1.32, h * 2.5))
            rings.append(ring)
        crown = rings[-1]
        for i, (a, b, top) in enumerate(crown):
            self.face(mat, crown[i - 1], crown[i], (x, y, z + h))
            if clipped:
                self.spray(crown[i - 1], crown[i], (x, y, z + h))
            if flower and i % 2 == 0:
                # Irregular, shallow clusters nestled into the upper leaves.
                r = min(0.103, h * 0.27) * rng.uniform(0.65, 1.12)
                t = angle + i * 2 * pi / n
                center = (a, b, top - 0.003)
                points = [
                    (
                        a + r * cos(t + 2 * pi * k / 5),
                        b + r * sin(t + 2 * pi * k / 5),
                        top + r * rng.uniform(0.31, 0.955),
                    )
                    for k in range(5)
                ]
                for j, point in enumerate(points):
                    self.face(flower, center, points[j - 1], point)

    def hedge(self, x, y, X, Y, r, h):
        rng = self.rng
        length = hypot(X - x, Y - y)
        tx, ty = (X - x) / length, (Y - y) / length
        # Vary width and height gradually at the rounded ends. Keep the bottom
        # ring buried even across the change in grade at the terrace lip.
        profile = [
            (-0.79, -0.17),
            (0.79, -0.17),
            (0.974, 0.16),
            (1, 0.483),
            (0.942, 0.71),
            (0.786, 0.871),
            (0.532, 0.966),
            (0.23, 1),
            (-0.23, 1),
            (-0.532, 0.966),
            (-0.786, 0.871),
            (-0.942, 0.71),
            (-1, 0.483),
            (-0.974, 0.16),
        ]
        if h < 1:
            profile = [profile[i] for i in (0, 1, 2, 4, 6, 8, 10, 12, 13)]
        n = round(length / (0.272 if h > 1 else 0.397))
        stations = np.linspace(0.54 * r, length - 0.54 * r, n + 1)
        ends = [-0.22 * r, -0.175 * r, -0.04 * r, 0.19 * r]
        stations = [*ends, *stations, *(length - v for v in reversed(ends))]
        prev = None
        for j, dist in enumerate(stations):
            u, v = x + tx * dist, y + ty * dist
            z = grade(u, v)
            taper = min(1, max(0, (0.54 * r - min(dist, length - dist)) / (0.774 * r)))
            size = (1 - taper**2) ** 0.5
            growth = 1 + 0.018 * sin(dist * 3.56) + 0.015 * sin(dist * 1.431)
            ring = []
            for w, k in profile:
                width = r * size * (growth * w + rng.uniform(-0.033, 0.033))
                rise = 0.39 + (k - 0.39) * size if k > 0 else k
                ring.append(
                    (
                        u + ty * width,
                        v - tx * width,
                        z + h * (growth * rise + rng.uniform(-0.018, 0.018)),
                    )
                )
            if j in (0, len(stations) - 1):
                edge = ring[::-1] if j else ring
                for i, pt in enumerate(edge):
                    self.face("Privet", (u, v, z + 0.28 * h), edge[i - 1], pt)
            if prev:
                for i, point in enumerate(ring):
                    self.face("Privet", prev[i - 1], ring[i - 1], point, prev[i])
                    if i >= 3 and rng.random() < (0.78 if h > 1 else 0.47):
                        self.spray(prev[i - 1], ring[i - 1], point, min(1.14, h * 2.45))
            prev = ring
        # A simple, slightly inset collision hull in short runs on the grade.
        for a, b in pairwise(np.linspace(0, length, round(length / 1.65) + 1)):
            u, v = x + tx * (a + b) / 2, y + ty * (a + b) / 2
            z = grade(u, v)
            w, d = (b - a, 1.66 * r) if tx else (1.66 * r, b - a)
            lo = [
                (u + sx * w / 2, v + sy * d / 2, z - 0.26)
                for sx, sy in [(-1, -1), (1, -1), (1, 1), (-1, 1)]
            ]
            hi = [(p, q, z + h * 0.94) for p, q, _ in lo]
            c.add(self.solid, HEDGE, *(en(*p) for p in hi))
            for i in range(4):
                c.add(
                    self.solid,
                    HEDGE,
                    *(en(*p) for p in [lo[i - 1], lo[i], hi[i], hi[i - 1]]),
                )

    def plants(self):
        rng = self.rng
        for s in (-1, 1):
            # Paired boxwoods along the upper terrace. Leave the walk and
            # the views down to the river clear between them.
            self.hedge(s * 1.75, -28, s * (33 if s < 0 else 21.35), -28, 0.956, 1.24)
            for j in range(4):
                self.shrub(
                    s * (3.62 + 0.66 * j),
                    14.37,
                    0.61,
                    0.515,
                    0.84 + j * 0.11,
                    "Privet",
                    clipped=True,
                )
            # Grass paths divide clipped borders and a stylised parterre.
            for yy in (18.85, 25.6):
                for xx in (6.65, 13.4):
                    x = s * xx
                    for dx, dy in [(-1, -1), (-1, 1), (1, -1), (1, 1)]:
                        u, v = x + dx * 2.75, yy + dy * 2.75
                        bed = sh.Polygon(
                            [
                                (u, v),
                                (x + 0.49 * dx, v),
                                (x + 0.49 * dx, yy + dy * 2),
                                (x + dx * 2, yy + dy * 0.49),
                                (u, yy + dy * 0.49),
                            ]
                        )
                        self.pave(
                            bed.buffer(-0.215).buffer(0.215, quad_segs=3),
                            SOIL,
                            0.01,
                            -0.016,
                        )
                        for j, (a, b) in enumerate(
                            [
                                (1.74, 1.78),
                                (2.32, 1.08),
                                (1.09, 2.29),
                                (2.34, 2.27),
                                (2.31, 1.72),
                                (1.71, 2.34),
                            ]
                        ):
                            self.shrub(
                                x + dx * (a + rng.uniform(-0.112, 0.112)),
                                yy + dy * (b + rng.uniform(-0.112, 0.112)),
                                rng.uniform(0.307, 0.486),
                                rng.uniform(0.312, 0.47),
                                rng.uniform(0.24, 0.44),
                                rng.choice(["Privet", HEDGE, LEAF]),
                                "Ivory" if j < 3 else "mauve" if j == 4 else None,
                            )
                    self.pave(
                        sh.Point(x, yy).buffer(1.27, quad_segs=6), SOIL, 0.01, -0.016
                    )
                    self.shrub(x, yy, 0.898, 0.91, 0.96, "Privet", clipped=True)
                    for k in range(7):
                        t = k * 2 * pi / 7 + xx
                        self.shrub(
                            x + 0.981 * cos(t),
                            yy + 0.981 * sin(t),
                            0.308,
                            0.315,
                            rng.uniform(0.231, 0.355),
                            HEDGE,
                            "Ivory" if k % 2 else None,
                        )
            # Narrow clipped edging and loose planting behind. The opening
            # midway along the gardens lets the eye travel to the pergola.
            for a, b in [(30, 45.8), (48, 63.1)]:
                self.hedge(s * 3.35, a, s * 3.35, b, 0.218, 0.286)
                self.pave(
                    sh.box(min(s * 3.4, s * 7.36), a, max(s * 3.4, s * 7.36), b),
                    SOIL,
                    0.014,
                    -0.016,
                )
                for j, y in enumerate(np.linspace(a + 0.65, b - 0.65, 19)):
                    hue = ("Ivory", "mauve", "Cardinal", "Gold")[
                        (j // 3 + int(a) + s) % 4
                    ]
                    for x, width in [(4.23, 0.575), (5.435, 0.82), (6.64, 0.694)]:
                        self.shrub(
                            s * (x + rng.uniform(-0.19, 0.19)),
                            y + rng.uniform(-0.31, 0.31),
                            width,
                            rng.uniform(0.524, 0.808),
                            width * rng.uniform(0.77, 1.42),
                            rng.choice([HEDGE, LEAF, "Privet"]),
                            hue if x < 6 else None,
                        )
            self.hedge(s * 2.36, 78.3, s * 17.12, 78.3, 0.48, 0.92)


def build():
    garden = Garden()
    garden.walks()
    garden.gates()
    garden.pergola()
    garden.plants()
    return garden.mesh, garden.solid
