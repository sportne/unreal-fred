"""Local elevation coordinates, measured in metres along a surveyed wall."""

import math
from itertools import pairwise

from blocks.expansion.fronts import c, h, sh


def face(mesh, wall, mat, profile, depth=0, holes=()):
    polygon = sh.Polygon(profile, holes)
    if not polygon.is_valid:
        raise ValueError(
            ("Overlapping wall openings", wall, sh.is_valid_reason(polygon))
        )
    for t in sh.get_parts(sh.constrained_delaunay_triangles(polygon)):
        pts = t.exterior.coords[:-1]
        c.add(
            mesh,
            mat,
            *(wall.pt(*p, depth) for p in pts[:: 1 if t.exterior.is_ccw else -1]),
        )


def arc(x, z, r, rise):
    """Crown right to left. Low heads are half ellipses, lancets meet at a point."""
    if not rise:
        return [(x + r, z), (x - r, z)]
    if rise < r:
        # Two circular arcs would cross their high points before the center.
        return [
            (x + r * math.cos(i * math.pi / 16), z + rise * math.sin(i * math.pi / 16))
            for i in range(17)
        ]
    offset = (rise * rise - r * r) / (2 * r)
    radius = offset + r
    t = math.atan2(rise, offset)
    right = [
        (x - offset + radius * math.cos(i * t / 8), z + radius * math.sin(i * t / 8))
        for i in range(8)
    ]
    return [*right, (x, z + rise), *((2 * x - u, v) for u, v in reversed(right))]


def circle(x, z, r, n=24):
    return [
        (x + r * math.cos(i * math.tau / n), z + r * math.sin(i * math.tau / n))
        for i in range(n)
    ]


def panel_moldings(j, mat, x, width, height):
    """Three panels per leaf. Raked molding meets the solid face at 64 mm."""
    for lo, hi in ((0.096, 0.3), (0.4, 0.71), (0.78, 0.93)):
        loops = []
        for inset, d in ((0.045, 0.064), (0.023, 0.098), (0, 0.064)):
            half = width * 0.33 - inset
            a, b = height * lo + inset, height * hi - inset
            loops.append(
                [
                    j.p.pt(x - half, a, d),
                    j.p.pt(x + half, a, d),
                    j.p.pt(x + half, b, d),
                    j.p.pt(x - half, b, d),
                ]
            )
        for inner, outer in pairwise(loops):
            for i in range(4):
                c.add(j.mesh, mat, inner[i - 1], outer[i - 1], outer[i], inner[i])


def surround(j, mat, inner, outer, front, back):
    """Faces between nested loops and a continuous return at both edges."""
    for i in range(len(inner)):
        path = inner[i - 1], outer[i - 1], outer[i], inner[i]
        c.add(j.mesh, mat, *(j.p.pt(*p, front) for p in path))
        for a, b in (path[1:3], (path[-1], path[0])):
            c.add(
                j.mesh,
                mat,
                j.p.pt(*a, back),
                j.p.pt(*b, back),
                j.p.pt(*b, front),
                j.p.pt(*a, front),
            )


class Elevation:
    def __init__(self, mesh, wall, panels, edge, finish=c.BRICK):
        self.mesh, self.wall, self.panels, self.edge = mesh, wall, panels, edge
        self.finish, self.holes = finish, []
        self.j = c.Joinery(mesh, wall)

    def close(self, base, top, ridge=None):
        path = [(0, base), (self.wall.w, base), (self.wall.w, top)]
        if ridge:
            path.append((self.wall.w / 2, ridge))
        face(self.mesh, self.wall, self.finish, [*path, (0, top)], holes=self.holes)

    def cut(self, path, depth, material):
        self.holes.append(path)
        for i, b in enumerate(path):
            a = path[i - 1]
            c.add(
                self.mesh,
                self.finish,
                self.wall.pt(*a, 0),
                self.wall.pt(*b, 0),
                self.wall.pt(*b, -depth),
                self.wall.pt(*a, -depth),
            )
        if material:
            face(self.mesh, self.wall, material, path, -depth)

    def roundel(self, x, z, r, spokes=8):
        hole = circle(x, z, r)
        # The casing lines the entire opening. A second masonry return on
        # the same radius would fight the liner when seen from below.
        self.holes.append(hole)
        face(self.mesh, self.wall, "RetailDark", hole, -0.23)
        surround(self.j, "Ivory", hole, circle(x, z, r + 0.096), 0.083, -0.23)
        inner = h.Timber(
            self.mesh,
            h.plane(self.wall.pt(0, 0, -0.23)[:2], self.wall.pt(1, 0, -0.23)[:2]),
        )
        if spokes:
            surround(
                inner,
                "Ivory",
                circle(x, z, r * 0.4),
                circle(x, z, r * 0.47),
                0.076,
                0.002,
            )
            for u, v in circle(0, 0, r, spokes):
                inner.bar(
                    "Ivory", x + 0.44 * u, z + 0.44 * v, x + u, z + v, 0.042, 0.052
                )
        else:
            for i in range(-3, 4):
                dz = r * i * 0.25
                a = math.sqrt(r * r - dz * dz)
                inner.box("Sash", x - a, x + a, z + dz - 0.022, z + dz + 0.022, 0.095)

    def opening(
        self,
        bay,
        floor,
        x,
        w,
        sill,
        spring,
        rise=0,
        *,
        door=None,
        trim="Ivory",
        grid=(3, 5),
        glass="RetailDark",
        depth=0.235,
        paneled=False,
    ):
        r = w / 2
        crown = arc(x, spring, r, rise)
        self.cut([(x - r, sill), (x + r, sill), *crown], depth, glass)
        p = c.Panel(
            "HouseDoor" if door else "HousePane",
            (self.edge, bay, floor),
            self.wall.pt(x, sill, -depth),
            self.wall.n,
            w,
            spring + rise - sill,
            (),
            depth,
        )
        if self.panels is not None:
            self.panels.append(p)
        j = c.Joinery(self.mesh, p)
        height = spring - sill
        # Recessed inner frame. Only the separate outer molding projects.
        frame = "Ivory" if not door else door
        for u in (-r, r - 0.072):
            j.box(frame, u, u + 0.072, 0, height, 0.087)
        # A bespoke window insert may span the spring line continuously.
        if grid is not None:
            j.box(frame, -r, r, height - 0.075, height, 0.093)
        if rise:
            for a, b in pairwise(arc(0, height, r, rise)):
                j.bar("Ivory", *a, *b, 0.087, 0.072)
        if trim:
            for u in (x - r, x + r):
                self.j.box(
                    trim,
                    u - 0.071,
                    u + 0.071,
                    sill - 0.025,
                    spring + 0.035,
                    0.086,
                    -0.08,
                )
            for a, b in pairwise(crown):
                self.j.bar(trim, *a, *b, 0.15, 0.105)
            self.j.box(
                "Stone" if door else "Ivory",
                x - r - 0.126,
                x + r + 0.126,
                sill - (0.31 if door else 0.127),
                sill + 0.009,
                0.139,
                -depth,
            )
        if door:
            for side in (-1, 1):
                u = side * r / 2
                j.box(door, u - r * 0.495, u + r * 0.495, 0.01, height - 0.038, 0.064)
                if paneled:
                    panel_moldings(j, door, u, r, height)
                else:
                    for low, high in ((0.13, 0.61), (0.735, height - 0.165)):
                        j.box(
                            "RetailDark"
                            if glass == "Ivory" or low < 0.5
                            else "RetailGlass",
                            u - r * 0.37,
                            u + r * 0.37,
                            low,
                            high,
                            0.082,
                            0.057,
                        )
                j.box(
                    "Bronze",
                    side * 0.127 - 0.023,
                    side * 0.127 + 0.023,
                    0.814,
                    1.152,
                    0.161,
                    0.061,
                )
        elif grid is not None:
            cols, rows = grid
            for i in range(1, cols):
                u = -r + i * w / cols
                j.box("Ivory", u - 0.023, u + 0.023, 0, height, 0.064)
            for i in range(rows):
                v = i * height / rows
                j.box("Ivory", -r, r, v - 0.023, v + 0.023, 0.049)
        if grid is not None and rise and glass != "Ivory" and w > 0.9:
            for i in (4, 8, 12):
                j.bar(
                    "Ivory",
                    0,
                    height,
                    crown[i][0] - x,
                    crown[i][1] - sill,
                    0.044,
                    0.058,
                )
        return p


def bevel(j, mat, a, b, z, t, d, back=-0.015, cut=0.029):
    """Chamfer the top front arris of a stone step or a coping."""
    p = j.p
    path = [(z, back), (z, d), (t - cut, d), (t, d - cut), (t, back)]
    for k, pt in enumerate(path):
        prev = path[k - 1]
        c.add(j.mesh, mat, p.pt(a, *prev), p.pt(b, *prev), p.pt(b, *pt), p.pt(a, *pt))
    for i in range(1, 4):
        tri = (path[0], path[i], path[i + 1])
        for u, side in ((a, 1), (b, -1)):
            c.add(j.mesh, mat, *(p.pt(u, *pt) for pt in tri[::side]))


def ionic(j, x, d, foot, head, r, solid):
    if solid:
        h.column(j, x, d, foot, head, r)
        return
    # Entasis and ring moldings supported on square plinths.
    j.box(
        "Stone",
        x - 1.35 * r,
        x + 1.35 * r,
        foot,
        foot + 0.156,
        d + 1.35 * r,
        d - 1.35 * r,
    )
    shaft = [
        (foot + 0.156, 1.23),
        (foot + 0.244, 1.26),
        (foot + 0.318, 1.12),
        (foot + 0.395, 1.11),
        (foot + 0.46, 1),
        (foot + (head - foot) * 0.27, 0.99),
        (head - 0.49, 0.81),
        (head - 0.455, 0.94),
        (head - 0.386, 0.94),
        (head - 0.362, 0.84),
        (head - 0.159, 1.14),
        (head - 0.11, 1.14),
    ]

    def pt(i, z, m):
        a = i * math.tau / 20
        return j.p.pt(x + r * m * math.sin(a), z, d + r * m * math.cos(a))

    for a, b in pairwise(shaft):
        for i in range(20):
            c.add(j.mesh, "Ivory", pt(i, *a), pt(i + 1, *a), pt(i + 1, *b), pt(i, *b))
    j.box(
        "Ivory",
        x - 1.31 * r,
        x + 1.31 * r,
        head - 0.124,
        head,
        d + 1.21 * r,
        d - 1.21 * r,
    )
    for u in (x - r, x + r):
        for k, (diameter, extension) in enumerate(
            ((0.49, 1.16), (0.34, 1.22), (0.165, 1.28))
        ):
            ring = circle(u, head - 0.232, r * diameter, 12)
            front = d + r * extension
            face(j.mesh, j.p, "Ivory", ring, front)
            for i, b in enumerate(ring):
                a = ring[i - 1]
                back = d + r * 1.14 if k else d - r * 1.09
                c.add(
                    j.mesh,
                    "Ivory",
                    j.p.pt(*a, back),
                    j.p.pt(*b, back),
                    j.p.pt(*b, front),
                    j.p.pt(*a, front),
                )
            if not k:
                for i in range(1, len(ring) - 1):
                    c.add(
                        j.mesh,
                        "Ivory",
                        *(j.p.pt(*q, back) for q in (ring[0], ring[i + 1], ring[i])),
                    )


def inscription(j, text, center, z, d, height):
    glyphs = c.STROKES | {
        "H": "00 08/04 64/60 68",
        "F": "00 08 68/04 54",
        "D": "00 08 48 67 61 40 00",
        "K": "00 08/68 03/24 60",
        "U": "08 01 10 50 61 68",
        "G": "67 58 18 07 01 10 50 61 64 34",
    }
    s = height / 8
    p = h.plane(j.p.pt(center, 0, d)[:2], j.p.pt(center + 1, 0, d)[:2])
    letters = c.Joinery(j.mesh, p)
    for i, char in enumerate(text):
        if char == " ":
            continue
        x = (i - (len(text) - 1) / 2) * 11
        for stroke in glyphs[char].split("/"):
            pts = [((x + int(u) - 3) * s, z + int(y) * s) for u, y in stroke.split()]
            for a, b in pairwise(pts):
                letters.bar("Bronze", *a, *b, 0.86 * s, 0.035)
