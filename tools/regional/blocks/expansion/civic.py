"""Architectural estimates for the O public hall, courthouse and Q church."""

import math

from . import opublic
from .fronts import c, h
from .westfronts import walls


def arch(mesh, p):
    j = c.Joinery(mesh, p)
    radius = p.w * 0.5 + 0.082
    for i in range(14):
        a, b = (math.pi * k / 14 for k in (i, i + 1))
        j.bar(
            "Ivory",
            radius * math.cos(a),
            p.h + 0.025 + radius * 0.61 * math.sin(a),
            radius * math.cos(b),
            p.h + 0.025 + radius * 0.61 * math.sin(b),
            0.126,
            p.depth + 0.087,
        )


def lantern(mesh, u, v, z, r, hgt, cap, body="Ivory", roof=c.SLATE, n=8, vents=True):
    def ring(elev, scale):
        return [
            c.xyz(
                u + scale * r * math.cos((k + 0.5) * math.tau / n),
                v + scale * r * math.sin((k + 0.5) * math.tau / n),
                z + elev,
            )
            for k in range(n)
        ]

    for mat, a, b, width in (
        (body, -0.53, 0, 1.14),
        (body, 0, hgt, 1),
        ("Whitewash", hgt, hgt + 0.29, 1.115),
    ):
        low, high = ring(a, width), ring(b, width)
        for k in range(n):
            c.add(mesh, mat, low[k - 1], low[k], high[k], high[k - 1])
            if a == 0 and vents:
                p = h.plane(low[k - 1][:2], low[k][:2])
                j = c.Joinery(mesh, p)
                j.box("Sash", p.w * 0.205, p.w * 0.795, z + 0.26, z + hgt - 0.25, 0.057)
                for i in range(8):
                    level = z + 0.29 + (hgt - 0.57) * i / 8
                    j.box(
                        "Ivory",
                        p.w * 0.21,
                        p.w * 0.79,
                        level,
                        level + 0.065,
                        0.114,
                        0.045,
                    )
            inner = ring(b, 0.95)
            c.add(mesh, mat, high[k - 1], high[k], inner[k], inner[k - 1])
    eave = ring(hgt + 0.29, 1.17)
    for k in range(n):
        c.add(mesh, roof, eave[k - 1], eave[k], c.xyz(u, v, z + hgt + 0.29 + cap))


def high_hall(mesh, wall, door):
    x = wall.w / 2
    base = door.origin[2] - 0.102
    j = c.Joinery(mesh, wall)
    j.box("Stone", 0.08, wall.w - 0.08, base - 1.36, base, 1.805)
    for k in range(6):
        h.column(j, 0.74 + (wall.w - 1.48) * k / 5, 1.149, base, base + 9.89, 0.366)
    j.box("Ivory", -0.13, wall.w + 0.13, base + 9.89, base + 10.47, 2.035)
    j.box("Whitewash", -0.22, wall.w + 0.22, base + 10.47, base + 10.698, 2.12)
    j.box("pale", -0.28, wall.w + 0.28, base + 10.698, base + 10.865, 2.189)
    toe = 1.805 + 4 * 0.342
    grade = min(
        opublic.surface(wall.pt(x + t, 0, toe)[:2])[0] for t in (-1.56, 0, 1.56)
    )
    rise = (base - grade) / 5
    if not 0.087 < rise < 0.192:
        raise ValueError(("Check hall stair", rise))
    for i in range(1, 5):
        d = 1.805 + i * 0.342
        j.box("Stone", x - 3.6, x + 3.6, base - 1.283, base - i * rise, d, d - 0.37)


def court(mesh, shape, panels, level):
    top = level + 14.34
    for edge in walls(shape):
        j = c.Joinery(mesh, edge)
        for offset in (3.197, 9.924, 13.647):
            j.box("Ivory", 0, edge.w, level + offset, level + offset + 0.173, 0.105)
        j.box("Ivory", -0.08, edge.w + 0.08, top - 0.42, top - 0.14, 0.24)
        j.box("Zinc", 0, edge.w, top - 0.12, top + 0.062, 0.26)
        # A narrow blue-grey slope outside the white membrane.
        trim = h.Timber(mesh, edge)
        trim.box(c.SLATE, 0, edge.w, top - 0.126, top + 1.489, 0.098, -1.56)
        trim.box("Ivory", -0.019, edge.w + 0.019, top + 1.489, top + 1.63, 0.166, -1.58)
    for p in panels:
        if p.indices[2] == 0 and p.mat != "HouseDoor":
            arch(mesh, p)
    lantern(mesh, 83.2, 345.6, top + 0.27, 3.042, 3.453, 3.417)


def steps(
    mesh, p, landing, width, n, finish="Stone", *, tread=0.347, rise=0.14, platform=None
):
    """Single continuous landing, anchored to the door jamb datum."""
    j = c.Joinery(mesh, p)
    z = -0.102
    d = p.depth + landing
    r = width / 2
    deck = (platform or width) * 0.5
    j.box(
        c.BRICK, -deck, deck, z - rise * n - 0.57, z - 0.139, d - 0.035, p.depth - 0.018
    )
    j.box(finish, -deck - 0.028, deck + 0.028, z - 0.139, z, d, p.depth - 0.025)
    for i in range(1, n):
        t = d + i * tread
        j.box(finish, -r, r, z - n * rise - 0.529, z - i * rise, t, t - tread - 0.012)
    for x in (-r + 0.078, r - 0.078):
        for offset in (0, n - 1):
            t = d + offset * tread
            j.box(
                "Ivory",
                x - 0.062,
                x + 0.062,
                z - offset * rise - 0.074,
                z + 0.933 - offset * rise,
                t + 0.06,
                t - 0.06,
            )
        edge = h.plane(p.pt(x, 0, d)[:2], p.pt(x, 0, d + (n - 1) * tread)[:2])
        hand = h.Timber(mesh, edge)
        a = p.origin[2] + z + 0.925
        b = a - (n - 1) * rise
        hand.strip(
            "Ivory",
            ((0, a - 0.039), (edge.w, b - 0.039), (edge.w, b + 0.05), (0, a + 0.05)),
            0.067,
            -0.067,
        )


def pediment(mesh, p, z, width, rise, depth, finish=c.SLATE, face="Ivory"):
    """A front triangle and two roof slopes that terminate inside the main hip."""
    x = p.w / 2
    a, b = x - width / 2, x + width / 2
    j = h.Timber(mesh, p)
    j.strip(face, ((a, z), (b, z), (x, z + rise)), 0.195, -0.109)
    j.box("Ivory", a - 0.09, b + 0.09, z - 0.115, z + 0.056, 0.292, -0.143)
    for end in (a, b):
        j.bar("Ivory", end, z, x, z + rise, 0.194, 0.266)
        j.bar(finish, end, z + 0.122, x, z + rise + 0.122, 0.109, 0.348)
        # Slope runs back to the ridge in the middle. Long masonry extrusions
        # show through the main roof in aerial views.
        pts = [
            p.pt(end, z + 0.113, 0.225),
            p.pt(x, z + rise + 0.113, 0.225),
            p.pt(x, z + rise + 0.113, -depth),
            p.pt(end, z + 0.113, -depth),
        ]
        c.add(mesh, finish, *pts[:: 1 if end == a else -1])
