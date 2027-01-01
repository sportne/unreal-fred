"""VGIN 2317207 · former post office, west front at 715 Princess Anne."""

from .detail import Elevation, bevel, c, h, inscription, ionic
from .planting import foundation_beds

DECK = 1.921
TREAD = 0.327
COUNT = 7
HALF = 5.07


def datum(group, wall):
    return group.grade(wall, wall.w / 2) + 0.934


def stair(mesh, group, wall, solid):
    """Ease the crossfall in six stages between the walk and the level landing."""
    j = h.Timber(mesh, wall)
    x = wall.w / 2
    deck = datum(group, wall)
    toe = DECK + TREAD * (COUNT - 1)
    grade = [group.grade(wall, x + s * HALF, toe) for s in (-1, 1)]

    def top(u, i):
        f = (u / HALF + 1) / 2
        return deck + (grade[0] * (1 - f) + grade[1] * f - deck) * i / COUNT

    # Keep the chamfer visual only. At the downhill end the capsule caught
    # the lower lip of the 45° face before it could step onto the flat tread.
    if solid:
        j.box("Stone", 0, wall.w, deck - 1.77, deck, DECK, -0.015)
    else:
        bevel(j, "Stone", 0, wall.w, deck - 1.77, deck, DECK)
    for i in range(1, COUNT):
        d = DECK + TREAD * i
        # Keep the tread planar. The vertical faces share the same edge samples.
        for side in (-1, 1):
            u = side * HALF
            a = top(u, i)
            b = top(u, i + 1) - 0.28
            nose = [(a, d)] if solid else [(a, d - 0.017), (a - 0.017, d)]
            profile = [(a, d - TREAD - 0.018), *nose, (b, d), (b, d - TREAD - 0.018)]
            pts = [wall.pt(x + u, *p) for p in profile]
            if side < 0:
                left = pts
            else:
                for k in range(len(pts)):
                    c.add(mesh, "Stone", left[k - 1], left[k], pts[k], pts[k - 1])
            for k in range(1, len(pts) - 1):
                c.add(mesh, "Stone", *(pts[0], pts[k], pts[k + 1])[::side])
    for s in (-1, 1):
        u = x + s * (HALF + 0.424)
        j.box(
            "Stone",
            u - 0.415,
            u + 0.415,
            deck - 1.77,
            deck + 0.103,
            toe - 0.364,
            DECK - 0.065,
        )
        bevel(
            j,
            "Ivory",
            u - 0.462,
            u + 0.462,
            deck + 0.103,
            deck + 0.256,
            toe - 0.294,
            DECK - 0.123,
        )
        # Pair of globe lamps flanking the main flight.
        d = toe - 0.814
        j.box(
            "Sash", u - 0.094, u + 0.094, deck + 0.24, deck + 1.92, d + 0.094, d - 0.094
        )
        if not solid:
            for a, b, w in (
                (0.25, 0.41, 0.231),
                (0.41, 0.60, 0.158),
                (1.85, 1.99, 0.173),
            ):
                j.box("Sash", u - w, u + w, deck + a, deck + b, d + w, d - w)
            globe(j, u, d, deck + 2.193)
        u = x + s * 0.946
        rail = h.plane(wall.pt(u, 0, DECK)[:2], wall.pt(u, 0, toe)[:2])
        r = h.Timber(mesh, rail)
        for i in (0, 3, 6):
            a = top(u - x, i)
            v = TREAD * i
            r.box("Sash", v - 0.029, v + 0.029, a - 0.117, a + 0.919, 0.032, -0.032)
        a, b = deck + 0.91, top(u - x, 6) + 0.91
        r.strip(
            "Sash",
            ((0, a - 0.037), (rail.w, b - 0.037), (rail.w, b + 0.037), (0, a + 0.037)),
            0.039,
            -0.039,
        )
    for k in range(6):
        ionic(j, x + (k - 2.5) * 3.02, 1.19, deck, deck + 8.025, 0.431, solid)


def globe(j, u, d, z):
    import math

    def pt(i, k):
        a = math.pi * k / 8
        b = math.tau * i / 12
        return j.p.pt(
            u + 0.254 * math.sin(a) * math.sin(b),
            z + 0.254 * math.cos(a),
            d + 0.254 * math.sin(a) * math.cos(b),
        )

    for i in range(12):
        for k in range(8):
            path = [pt(i, k + 1), pt(i + 1, k + 1), pt(i + 1, k), pt(i, k)]
            c.add(
                j.mesh,
                "/Game/Streetscape/M_Fred_LanternOpal",
                *(path[1:] if k == 7 else path[:3] if k == 0 else path),
            )


def facade(mesh, group, wall, panels, i, base, cap):
    deck = datum(group, wall)
    x = wall.w / 2
    front = Elevation(mesh, wall, panels, i)
    j = front.j
    end = i != 4
    for k in range(1 if end else 5):
        u = x if end else x + (k - 2) * 3.02
        if not end and k == 2:
            front.opening(
                k, 0, u, 1.955, deck + 0.048, deck + 2.83, door="Sash", depth=0.394
            )
            front.opening(k, 1, u, 1.955, deck + 3.04, deck + 4.335, grid=(5, 2))
        else:
            front.opening(k, 0, u, 1.908, deck + 0.443, deck + 4.335, grid=(4, 6))
        bevel(j, "Ivory", u - 1.185, u + 1.185, deck + 4.375, deck + 4.654, 0.22)
        front.roundel(u, deck + 6.046, 0.641)
        for s in (-1, 1):
            j.box(
                "Stone",
                u + s * 0.84 - 0.133,
                u + s * 0.84 + 0.133,
                deck + 5.942,
                deck + 6.15,
                0.041,
            )
            j.box(
                "Stone",
                u - 0.108,
                u + 0.108,
                deck + 6.046 + s * 0.84 - 0.135,
                deck + 6.046 + s * 0.84 + 0.135,
                0.041,
            )
    front.close(base, cap)
    if end:
        j.box("Stone", 0, wall.w, base, deck, 0.088)
        j.box("Ivory", 0, wall.w, deck + 8.151, deck + 8.845, 0.224)
        bevel(j, "Stone", -0.051, wall.w + 0.051, deck + 8.845, deck + 9.026, 0.317)
        return
    stair(mesh, group, wall, False)
    foundation_beds(mesh, group, wall)
    for k in range(6):
        u = x + (k - 2.5) * 3.02
        j.box(c.BRICK, u - 0.263, u + 0.263, deck, deck + 8.045, 0.125)
    for a, b, d in (
        (8.025, 8.214, 1.955),
        (8.214, 8.87, 2.018),
        (8.87, 9.076, 2.114),
        (9.192, 9.37, 2.294),
    ):
        bevel(j, "Ivory", -0.162, wall.w + 0.162, deck + a, deck + b, d)
    j.box("Stone", -0.123, wall.w + 0.123, deck + 9.065, deck + 9.205, 2.056)
    for k in range(59):
        u = wall.w * k / 58
        j.box("Ivory", u - 0.069, u + 0.069, deck + 9.066, deck + 9.208, 2.192, 2.034)
    j.box("Stone", 0, wall.w, deck + 9.32, deck + 10.175, 1.929)
    bevel(j, "Ivory", -0.109, wall.w + 0.109, deck + 10.175, deck + 10.31, 2.059)
    # The lettered slab rises about 0.20 m above the hip at its rear face.
    h.Timber(mesh, wall).box(
        "Ivory", x - 4.872, x + 4.872, deck + 9.362, deck + 10.572, 2.135
    )
    bevel(j, "Stone", x - 5.01, x + 5.01, deck + 10.572, deck + 10.692, 2.195)
    inscription(j, "CITY HALL", x, deck + 9.785, 2.135, 0.395)
