"""Architectural estimates for the O public hall, courthouse and Q church."""

import math

from .fronts import c, h
from .westfronts import walls


def lantern(
    mesh,
    u,
    v,
    z,
    r,
    hgt,
    cap,
    body="Ivory",
    roof=c.SLATE,
    n=8,
    vents=True,
    *,
    soffits=False,
):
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
    if soffits:
        # Downward-facing strips under the projecting cornice and roof.
        for inner, outer in ((ring(hgt, 1), ring(hgt, 1.115)), (high, eave)):
            for k in range(n):
                c.add(mesh, "Whitewash", outer[k], outer[k - 1], inner[k - 1], inner[k])
    for k in range(n):
        c.add(mesh, roof, eave[k - 1], eave[k], c.xyz(u, v, z + hgt + 0.29 + cap))


def collision(key):
    """Additional street-level solids outside the existing survey collision."""
    from collections import defaultdict

    from r17.civic import church, court, hall

    from . import ofronts, qfronts
    from .southfronts import parts

    mesh = defaultdict(list)
    if key == "VGIN:2317207":
        hall.stair(mesh, ofronts.group, walls(h.footprint(key))[4], True)
    elif key == "VGIN:2317173":
        edges = walls(h.footprint(key))
        level = ofronts.group.grade(edges[4], edges[4].w / 2)
        court.portico(mesh, ofronts.group, edges[10], level, True)
    elif key == "VGIN:2317139":
        wall = walls(parts(2317139)[0])[27]
        church.buttresses(mesh, wall, qfronts.group.grade(wall, wall.w / 2))
    return mesh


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
