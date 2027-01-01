"""VGIN 2317139 · sanctuary and unequal towers on Hanover."""

from itertools import pairwise

from blocks.expansion.westfronts import walls

from .detail import Elevation, arc, bevel, c, circle, face, h, sh


def sanctuary_glass(mesh, pane, rise):
    """Three uninterrupted lights. Keep the lead and tints behind the mullions."""
    j = c.Joinery(mesh, pane)
    r = pane.w / 2
    crown = arc(0, pane.h - rise, r, rise)
    for (x, a), (y, b) in pairwise(crown):
        if y <= r / 3 < x:
            head = a + (b - a) * (x - r / 3) / (x - y)
            break
    for u in (-r / 3, r / 3):
        j.box("Ivory", u - 0.031, u + 0.031, 0, head, 0.096)
    j.box("Ivory", -r, r, 0, 0.047, 0.069)

    # A few lead courses and small panes below the two side medallions.
    for z in (0.142, 0.282):
        j.box("Zinc", -1.765, 1.765, z, z + 0.021, 0.028)
    for i in range(-7, 8):
        u = 0.231 * i
        j.box("Zinc", u - 0.009, u + 0.009, 0.041, 0.301, 0.021)

    def tint(mat, path, depth):
        face(mesh, pane, mat, path, depth)

    for u in (-1.168, 1.168):
        # The side lights have pointed borders and a four-lobed center.
        for d, w, z, mat in (
            (0.006, 0.493, 1.549, "Sash"),
            (0.012, 0.446, 1.446, "Aquamarine"),
        ):
            tint(mat, [(u - w, 0.311), (u + w, 0.311), (u, z)], d)
        for d, radius, mat in (
            (0.018, 0.354, "Sash"),
            (0.023, 0.327, "Zinc"),
            (0.028, 0.296, "Violet"),
        ):
            tint(mat, circle(u, 0.698, radius), d)
        lobes = circle(u, 0.698, 0.143, 4)
        for mat, radius, d in (("Sash", 0.138, 0.034), ("Aquamarine", 0.114, 0.040)):
            foil = sh.union_all(
                [sh.Polygon(circle(x, z, radius, 12)) for x, z in lobes]
            )
            tint(mat, foil.exterior.coords, d)
        tint("Gold", circle(u, 0.698, 0.046, 8), 0.046)
        tint("Zinc", circle(u * 0.73, 1.663, 0.164, 16), 0.007)
        tint("Violet", circle(u * 0.73, 1.663, 0.138, 16), 0.013)

    # Suggest the tall central design without reproducing its pictorial scene.
    for d, width, height, mat in (
        (0.006, 0.509, 1.073, "Zinc"),
        (0.012, 0.481, 1.023, "Aquamarine"),
        (0.018, 0.389, 0.885, "Sash"),
        (0.024, 0.363, 0.837, "Violet"),
    ):
        tint(mat, [(u * width, 1.506 + z * height) for u, z in circle(0, 0, 1, 32)], d)
    for z in (0.584, 0.911, 1.238, 1.565, 1.892, 2.219):
        j.box("Zinc", -0.582, 0.582, z, z + 0.019, 0.033)
    tint("Zinc", circle(0, 1.952, 0.187), 0.039)
    tint("RetailDark", circle(0, 1.952, 0.156), 0.045)


def entry_lantern(mesh, pane, spring):
    """Dark tapered wall lantern on the center door's white tympanum."""
    j = h.Timber(mesh, pane)
    j.box("Sash", -0.046, 0.046, spring + 0.334, spring + 0.657, 0.068)
    j.box("Sash", -0.031, 0.031, spring + 0.357, spring + 0.434, 0.227, 0.043)

    def ring(z, radius, x=0, d=0):
        return [
            pane.pt(x + u, spring + z, 0.229 + d + v)
            for u, v in (
                (-radius, radius),
                (radius, radius),
                (radius, -radius),
                (-radius, -radius),
            )
        ]

    def sides(mat, bottom, top):
        for i in range(4):
            c.add(mesh, mat, bottom[i - 1], bottom[i], top[i], top[i - 1])

    for a, b, r, s, mat in (
        (0.351, 0.452, 0.064, 0.082, "Sash"),
        (0.452, 0.752, 0.072, 0.126, "pale"),
        (0.752, 0.799, 0.149, 0.149, "Sash"),
        (0.799, 0.903, 0.149, 0.036, "Sash"),
    ):
        bottom, top = ring(a, r), ring(b, s)
        sides(mat, bottom, top)
        if mat == "Sash":
            if a != 0.799:
                c.add(mesh, mat, *reversed(bottom))
            if b != 0.799:
                c.add(mesh, mat, *top)
    for x in (-1, 1):
        for d in (-1, 1):
            sides(
                "Sash",
                ring(0.449, 0.011, x * 0.069, d * 0.069),
                ring(0.757, 0.011, x * 0.126, d * 0.126),
            )
    j.box("Sash", -0.017, 0.017, spring + 0.899, spring + 1.016, 0.246, 0.212)


def buttresses(mesh, wall, z):
    j = h.Timber(mesh, wall)
    for u in (0.197, 3.346, wall.w - 3.346, wall.w - 0.197):
        j.box(c.BRICK, u - 0.195, u + 0.195, z - 0.84, z + 1.515, 0.634)
        bevel(j, "Ivory", u - 0.218, u + 0.218, z + 1.515, z + 1.835, 0.682, cut=0.192)
        j.box(c.BRICK, u - 0.176, u + 0.176, z + 1.835, z + 3.058, 0.449)
        bevel(j, "Ivory", u - 0.206, u + 0.206, z + 3.058, z + 3.585, 0.532, cut=0.377)


def spire(mesh, wall, u, z, seat):
    j = h.Timber(mesh, wall)

    def ring(a, r):
        return [
            wall.pt(u + x * r, z + a, -1.765 + d * r)
            for x, d in ((-1, 1), (1, 1), (1, -1), (-1, -1))
        ]

    # Return the flared slate eave to the zinc cap below. The cap and
    # the spire have slightly different centers on the depth axis.
    half, front, back = seat
    inner = [
        wall.pt(u + x, z, d)
        for x, d in ((-half, front), (half, front), (half, back), (-half, back))
    ]
    edge = ring(0, 1.945)
    for k in range(4):
        c.add(mesh, "Zinc", edge[k], edge[k - 1], inner[k - 1], inner[k])
    for lo, hi, r, s in ((0, 0.502, 1.945, 1.621), (0.502, 4.996, 1.621, 0.091)):
        bottom, top = ring(lo, r), ring(hi, s)
        for k in range(4):
            c.add(mesh, c.SLATE, bottom[k - 1], bottom[k], top[k], top[k - 1])
    j.box("Sash", u - 0.104, u + 0.104, z + 4.96, z + 5.151, -1.656, -1.874)
    j.box("Sash", u - 0.036, u + 0.036, z + 5.132, z + 5.844, -1.729, -1.801)
    j.box("Sash", u - 0.218, u + 0.218, z + 5.478, z + 5.532, -1.728, -1.802)


def belfry(mesh, wall, u, z, width):
    r = width / 2
    j = h.Timber(mesh, wall)
    j.box(c.BRICK, u - r, u + r, z - 0.108, z + 0.088, 0.063, -width)
    j.box(
        "Ivory",
        u - r - 0.053,
        u + r + 0.053,
        z + 0.088,
        z + 0.216,
        0.11,
        -width - 0.062,
    )
    # Four open sides, paired pointed arches above a pierced rail.
    loop = [
        wall.pt(a, 0, d)[:2]
        for a, d in ((u - r, 0), (u + r, 0), (u + r, -width), (u - r, -width))
    ]
    for k in range(4):
        p = h.plane(loop[k - 1], loop[k])
        e = Elevation(mesh, p, None, 0, "Whitewash")
        j = h.Timber(mesh, p)
        for n in range(2):
            x = width * (n + 0.5) / 2
            a = 0.694
            path = [
                (x - a, z + 0.876),
                (x + a, z + 0.876),
                *arc(x, z + 2.139, a, 0.812),
            ]
            e.cut(path, 0.255, None)
            # Facing both the street and the open chamber.
            for sign in (-1, 1):
                j.bar(
                    "Ivory",
                    x - sign * 0.66,
                    z + 0.314,
                    x + sign * 0.66,
                    z + 0.844,
                    0.099,
                    0.062,
                )
        for a, b in ((0, 0.301), (r - 0.151, r + 0.151), (width - 0.301, width)):
            j.box("Ivory", a, b, z + 0.151, z + 0.902, 0.038, -0.261)
        for a, b in ((0.204, 0.315), (0.807, 0.877)):
            j.box("Whitewash", 0, width, z + a, z + b, 0.062, -0.26)
        # This entire spandrel is freestanding. Keep the inside face.

        path = [(0, z + 0.817), (width, z + 0.817), (width, z + 3.115), (0, z + 3.115)]
        face(mesh, p, "Whitewash", path, holes=e.holes)
        back = h.plane(p.pt(width, 0, -0.255)[:2], p.pt(0, 0, -0.255)[:2])
        face(mesh, back, "Ivory", path, holes=e.holes)
    j = h.Timber(mesh, wall)
    seat = (r + 0.148, 0.143, -width - 0.133)
    j.box("Zinc", u - seat[0], u + seat[0], z + 3.089, z + 3.235, *seat[1:])
    spire(mesh, wall, u, z + 3.235, seat)


def sanctuary(mesh, panels, group, shape, recipe):
    edges = walls(shape)
    p = edges[27]
    x = p.w / 2
    z = group.grade(p, x)
    base = min(group.grade(w, w.w / 2) for w in edges) - 1
    roof = h.Roof((), 0, 0, z + 8.46, 0, "Tar")
    # Keep the covered portion of the flat roof out of the gable window.
    attic = sh.Polygon(
        [
            p.pt(x + a, 0, d)[:2]
            for a, d in ((-3.61, 0.125), (3.61, 0.125), (3.61, -20.88), (-3.61, -20.88))
        ]
    )
    h.roof_mesh(mesh, roof, shape.difference(attic))
    top = z + 8.46
    for i, w in enumerate(edges):
        if i == 27:
            continue
        if i == 26:
            e = Elevation(mesh, w, panels, i)
            for k in range(5):
                u = 2.137 + k * 3.489
                e.opening(k, 0, u, 1.725, z + 1.375, z + 5.298, 1.325, grid=(3, 6))
            e.close(base, top - 0.245)
        else:
            group.facade(mesh, panels, w, i, recipe, base, z, top - 0.245)
        h.verge(mesh, w, roof, c.BRICK, top - 0.245)
    e = Elevation(mesh, p, panels, 27)
    j = e.j
    width = 3.543
    for k, u in enumerate((width / 2, x)):
        sill = max(group.grade(p, u + a) for a in (-0.9, 0, 0.9)) + 0.073
        w = 1.521 if not k else 1.897
        doorway = e.opening(
            k * 2,
            0,
            u,
            w,
            sill,
            z + 2.673,
            1.268 if not k else 1.602,
            door="Sash",
            trim="InfillBrick",
            glass="Ivory",
            depth=0.381,
            paneled=True,
        )
        if k:
            entry_lantern(mesh, doorway, 2.673 + z - sill)
        a = w / 2 + 0.248
        for low, high in zip((0.0, 0.151), (0.151, 0.271)):
            if low and not k:
                continue
            for t in (-1, 1):
                j.box(
                    c.BRICK,
                    u + t * (a + low) - 0.099,
                    u + t * (a + low) + 0.099,
                    z - 0.297,
                    z + 2.675,
                    high,
                )
            for m, n in pairwise(arc(u, z + 2.673, a + low, a * 1.311 + low)):
                j.bar(c.BRICK, *m, *n, 0.212, high)
    for i, u in enumerate((x - 2.622, x + 2.622)):
        for k in (-1, 1):
            e.opening(
                10 + 3 * i + k,
                0,
                u + 0.362 * k,
                0.371,
                z + 1.019,
                z + 2.731,
                grid=(1, 2),
            )
        path = arc(u, z + 2.828, 0.808, 1.072)
        for a, b in pairwise(path):
            j.bar("InfillBrick", *a, *b, 0.145, 0.13)
    for i in range(3):
        u = p.w - width / 2 + (i - 1) * 0.633
        e.opening(
            21 + i,
            0,
            u,
            0.327,
            z + 1.447 + 0.574 * i,
            z + 2.93 + 0.574 * i,
            grid=(1, 2),
        )
    for i, u in enumerate((width / 2, p.w - width / 2)):
        for k in (0, 1):
            e.opening(
                2 * i + k,
                1,
                u + (k - 0.5) * 0.862,
                0.401,
                z + 5.293,
                z + 7.126,
                0.371,
                grid=(1, 2),
            )
    pane = e.opening(
        4,
        1,
        x,
        3.665,
        z + 6.041,
        z + 6.373,
        2.508,
        grid=None,
        glass="RetailGlass",
        depth=0.342,
    )
    sanctuary_glass(mesh, pane, 2.508)
    for a, b in pairwise(arc(x, z + 6.373, 2.166, 2.903)):
        j.bar("InfillBrick", *a, *b, 0.254, 0.128)
    for i in range(3):
        for k in range(12):
            u = x + 0.274 * (k - 5.5)
            j.box(
                c.BRICK,
                u - 0.109,
                u + 0.109,
                z + 4.948 + i * 0.272,
                z + 5.166 + i * 0.272,
                0.126,
            )
    e.opening(5, 2, x, 0.421, z + 11.682, z + 12.319, 0.306, grid=(1, 4))
    peak = z + 13.657
    # Follow the sides of the gable, with full-height tower shoulders.

    outline = [
        (0, base),
        (p.w, base),
        (p.w, top),
        (p.w - width, top),
        (x, peak),
        (width, top),
        (0, top),
    ]
    face(mesh, p, c.BRICK, outline, holes=e.holes)
    j.box("Ivory", width, p.w - width, z + 5.85, z + 6.028, 0.104)
    j.box("Ivory", x - 1.499, x + 1.499, z + 11.481, z + 11.615, 0.076)
    for u in (width, p.w - width):
        j.bar("Zinc", u, top, x, peak, 0.172, 0.14)
    # Rear gable, two slate planes and side returns above the flat hall.
    run = 20.98
    j = h.Timber(mesh, p)
    j.strip(
        c.BRICK,
        ((width, top - 0.043), (p.w - width, top - 0.043), (x, peak)),
        -run + 0.207,
        -run,
    )
    for u in (width, p.w - width):
        path = [
            p.pt(a, b, d)
            for a, b, d in (
                (u, top + 0.062, 0.113),
                (x, peak + 0.062, 0.113),
                (x, peak + 0.062, -run),
                (u, top + 0.062, -run),
            )
        ]
        c.add(mesh, c.SLATE, *path[:: 1 if u < x else -1])
        # Solid gable beyond the two short tower roofs.
        c.add(
            mesh,
            c.BRICK,
            *(
                p.pt(u, b, d)
                for b, d in (
                    (top - 0.017, -run),
                    (top - 0.017, 0),
                    (top + 0.062, 0),
                    (top + 0.062, -run),
                )[:: 1 if u < x else -1]
            ),
        )
    for u in (width / 2, p.w - width / 2):
        a, b = u - width / 2, u + width / 2
        if u < x:
            belfry(mesh, p, u, top, width)
        else:
            j.box(c.BRICK, a, b, top - 0.024, top + 0.445, 0.042, -width)
            for k in range(12):
                v = a + (k + 0.5) * width / 12
                j.box(
                    "InfillBrick", v - 0.09, v + 0.09, top + 0.083, top + 0.336, 0.148
                )
            seat = (width / 2 + 0.164, 0.16, -width - 0.148)
            j.box("Zinc", u - seat[0], u + seat[0], top + 0.413, top + 0.556, *seat[1:])
            spire(mesh, p, u, top + 0.556, seat)
    buttresses(mesh, p, z)
