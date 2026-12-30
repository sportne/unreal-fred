"""Fixed yard displays. Dimensions and finishes are inferred from the obliques."""

import numpy as np

from .pool import PALETTE
from .public import GRID, Surface, kit


def build(ground, data):
    label = next(iter(data["streets"]))
    mesh = Surface(
        f"YD_{label}_Stock",
        "yard stock",
        data["source"] + " Stationary display rows. Dimensions and finishes estimated.",
        ground,
    )
    faces = mesh.slots.setdefault(PALETTE, [])
    steel, tire = (0.091, 0.106, 0.118), (0.027, 0.026, 0.024)
    zinc = (0.46, 0.46, 0.42)

    for kind, x, y, bearing, count, spacing in data["stock"]:
        theta = np.deg2rad(bearing)
        basis = np.array(
            [[np.cos(theta), np.sin(theta)], [-np.sin(theta), np.cos(theta)]]
        )
        for index in range(count):
            center = [x, y] + index * spacing * basis[1]

            def height(u, v):
                return ground.surface((center + [u, v] @ basis) @ GRID)[0] + kit.LIFT

            if mesh.origin is None:
                mesh.origin = np.r_[center @ GRID, height(0, 0)]

            def prism(base, delta, color):
                # Base winding points toward the opposite cap.
                p = np.vstack((base, np.asarray(base) + delta))
                world = np.c_[(center + p[:, :2] @ basis) @ GRID, p[:, 2]]
                xyz = (world - mesh.origin) * [100, -100, 100]

                def triangle(a, b, c):
                    faces.append(
                        (xyz[[a, b, c]].tolist(), [[0, 0], [1, 0], [0, 1]], [color] * 3)
                    )

                n = len(base)
                for i in range(1, n - 1):
                    triangle(0, i + 1, i)
                    triangle(n, n + i, n + i + 1)
                for i in range(n):
                    j = (i + 1) % n
                    triangle(i, j, n + j)
                    triangle(i, n + j, n + i)

            if kind == "trailer":
                # Rest the chassis on the axle and drop leg at measured grades.
                points = [(-0.38, -0.93), (-0.38, 0.93), (2.29, 0)]
                samples = [height(*p) for p in points]
                rx, ry, base = np.linalg.solve(np.c_[points, np.ones(3)], samples)

                def box(a, b, c, d, z, depth, color=steel):
                    corners = [(a, c), (b, c), (b, d), (a, d)]
                    prism(
                        [(i, j, base + z + rx * i + ry * j) for i, j in corners],
                        [0, 0, depth],
                        color,
                    )

                frame = zinc if index % 4 == 1 else steel
                box(-1.68, 1.68, -0.82, 0.82, 0.365, 0.11, frame)
                box(-1.58, 1.58, -0.75, 0.75, 0.471, 0.014, (0.34, 0.245, 0.149))
                box(-0.435, -0.325, -0.94, 0.94, 0.271, 0.11)
                box(1.56, 2.6, -0.064, 0.064, 0.326, 0.104)
                box(2.24, 2.34, -0.054, 0.054, -0.046, 0.4)
                box(-1.68, -1.614, -0.81, 0.81, 0.468, 0.436, frame)
                box(1.61, 1.68, -0.81, 0.81, 0.468, 0.317, frame)
                a = np.arange(12) * np.pi / 6
                for side, grade in zip((-1, 1), samples[:2]):
                    b = side * 0.797
                    box(-1.68, 1.68, b - 0.024, b + 0.024, 0.456, 0.324, frame)
                    for r, w, color in [(0.32, 0.19, tire), (0.155, 0.211, zinc)]:
                        rim = np.c_[
                            -0.38 + r * np.cos(a),
                            np.full_like(a, 0.93 * side - w / 2),
                            grade + 0.312 - r * np.sin(a),
                        ]
                        prism(rim, [0, w, 0], color)
            elif kind in ("goal", "net"):
                half, tall = (3.66, 2.44) if kind == "goal" else (6.39, 1.07)
                low, high = height(0, -half), height(0, half)
                white = (0.86, 0.85, 0.79)

                def rail(lo, hi, width, color):
                    points = []
                    for side, grade in ((-half, low), (half, high)):
                        z = grade + lo
                        points.append([width, side, z])
                        points.insert(0, [-width, side, z])
                    prism(points, [0, 0, hi - lo], color)

                for v, z in ((-half, low), (half, high)):
                    foot = [(i, v + j, z - 0.13) for i, j in (
                        (-0.055, -0.055), (0.055, -0.055),
                        (0.055, 0.055), (-0.055, 0.055),
                    )]
                    prism(foot, [0, 0, tall + 0.14], white if kind == "goal" else steel)
                rail(tall - 0.06, tall + 0.048, 0.056, white)
                if kind == "net":
                    rail(0.053, tall - 0.055, 0.018, steel)
            elif kind == "tank":
                # Horizontal storage cylinders, two straps and concrete saddles.
                grade = [height(i, j) for i in (-9, 0, 9) for j in (-1, 1)]
                z = max(grade) + 1.63
                angles = np.arange(16) * np.pi / 8
                for u, length, radius, color in [
                    (-9.2, 18.4, 1.095, zinc),
                    (-9.53, 0.35, 0.939, zinc),
                    (9.18, 0.35, 0.939, zinc),
                    (-6.15, 0.26, 1.125, steel),
                    (5.89, 0.26, 1.125, steel),
                ]:
                    rim = np.c_[
                        np.full_like(angles, u),
                        radius * np.cos(angles),
                        z + radius * np.sin(angles),
                    ]
                    prism(rim, [length, 0, 0], color)
                for u in (-6.02, 6.02):
                    low = min(grade) - 0.16
                    prism(
                        [
                            (u + i, j, low)
                            for i, j in ((-0.54, -1), (0.54, -1), (0.54, 1), (-0.54, 1))
                        ],
                        [0, 0, z - 0.71 - low],
                        (0.32, 0.31, 0.29),
                    )
            else:
                raise ValueError(f"Unexpected yard stock {kind}")

    actors, shapes = [], {}
    mesh.emit(actors, shapes)
    return actors, shapes
