"""Chatham Manor. Local +X toward the kitchen, +Y into the walled garden.

A dedicated site, absent from the VGIN footprints. The approach datum is the
river door at wall face. All vertical coordinates are metres NAVD88.
"""

from collections import defaultdict
from functools import cache
from itertools import pairwise
from math import cos, pi, sin, sqrt

from blocks import buildings as c
from blocks.expansion.houses import Timber

ORIGIN = (341.24, 539.10)
A, B = 0.685, sqrt(1 - 0.685**2)
DEPTH = 7.68
MAIN, LINK, END = 10.90, 16.15, 27.65
BAY = (2.65, 5.66, 8.68)
BASE = 28.4
PALE, LIGHT, BLACK = "Stone", "Ivory", "Sash"


def en(x, y, z=0):
    return ORIGIN[0] + A * x + B * y, ORIGIN[1] - B * x + A * y, z


def plane(x, y, nx=0, ny=-1):
    return c.Panel("", (), en(x, y), (A * nx + B * ny, -B * nx + A * ny), 0, 0, (), 0)


def rect(p, mesh, material, a, b, z, t, d=0):
    assert a < b and z < t
    c.add(mesh, material, p.pt(a, z, d), p.pt(b, z, d), p.pt(b, t, d), p.pt(a, t, d))


def opening(p, mesh, panels, label, x, z, w, h, kind):
    door = kind in ("river", "garden", "wing")
    depth = 0.305 if door else 0.212
    a, b, t = x - w / 2, x + w / 2, z + h
    corners = [(a, z), (b, z), (b, t), (a, t)]
    for u, v in pairwise(corners + corners[:1]):
        c.add(
            mesh, c.BRICK, p.pt(*u, 0), p.pt(*v, 0), p.pt(*v, -depth), p.pt(*u, -depth)
        )
    panel = c.Panel(
        "HouseDoor" if door else "HousePane",
        (label, len(panels)),
        p.pt(x, z, -depth),
        p.n,
        w,
        h,
        (),
        depth,
    )
    panels.append(panel)
    j = c.Joinery(mesh, panel)
    r = w / 2
    cell = kind == "cellar"
    rect(panel, mesh, "RetailDark", -r, r, 0, h)
    # Set both the frame and the leaf behind the outer brick plane.
    stile = 0.086 if door else 0.056
    for l, u in ((-r, -r + stile), (r - stile, r)):
        j.box(LIGHT, l, u, 0, h, 0.091)
    for l, u in ((0, stile), (h - stile, h)):
        j.box(LIGHT, -r + stile, r - stile, l, u, 0.091)
    if door:
        portal(j, panel, kind)
        return
    if cell:
        for i in range(-5, 6):
            j.box(LIGHT, i * 0.09 - 0.014, i * 0.09 + 0.014, stile, h - stile, 0.048)
    else:
        for i in (-1, 1):
            u = i * (w - 2 * stile) / 6
            j.box(LIGHT, u - 0.013, u + 0.013, stile, h - stile, 0.032)
        for i in range(1, 6):
            u = stile + (h - 2 * stile) * i / 6
            q = 0.033 if i == 3 else 0.014
            j.box(LIGHT, -r + stile, r - stile, u - q, u + q, 0.052)
        if kind == "sash":
            for sign in (-1, 1):
                s = sign * (r + 0.287)
                j.box(
                    BLACK,
                    s - 0.258,
                    s + 0.258,
                    0.035,
                    h - 0.035,
                    depth + 0.071,
                    depth - 0.012,
                )
                for v in (0.104, h * 0.5, h - 0.104):
                    j.box(
                        "Flashing",
                        s - 0.224,
                        s + 0.224,
                        v - 0.024,
                        v + 0.024,
                        depth + 0.087,
                        depth + 0.06,
                    )
    j.box(LIGHT, -r - 0.064, r + 0.064, -0.063, 0.002, depth + 0.095, 0.005)
    j.box(LIGHT, -r - 0.045, r + 0.045, h - 0.014, h + 0.041, depth + 0.046, 0.008)
    if not cell:
        j.strip(
            c.BRICK,
            (
                (-r, h + 0.045),
                (r, h + 0.045),
                (r + 0.13, h + 0.268),
                (-r - 0.13, h + 0.268),
            ),
            depth + 0.024,
            depth - 0.008,
        )


def portal(j, panel, kind):
    """Paneled leaves and transoms. The two stone pediments have distinct profiles."""
    h, r, d = panel.h, panel.w / 2, panel.depth
    wing = kind == "wing"
    leaf = 0.475 if wing else 0.50
    top = h - 0.486
    j.box(LIGHT, -leaf, leaf, 0, top, 0.092)
    for side in (-1, 1):
        x = side * (leaf + 0.04)
        j.box(LIGHT, x - 0.037, x + 0.037, 0, top, 0.147)
        for v in (0.31, 1.12, 1.76):
            if not wing:
                u = side * (r + leaf) * 0.5
                j.box(LIGHT, u - 0.107, u + 0.107, v - 0.016, v + 0.016, 0.074)
        for z, t in ((0.174, 0.696), (0.873, 1.42), (1.587, top - 0.118)):
            u = side * 0.218
            j.box(LIGHT, u - 0.171, u + 0.171, z, t, 0.13, 0.082)
    j.box(LIGHT, -r + 0.086, r - 0.086, top, top + 0.071, 0.138)
    for i in range(-2, 3):
        x = i * (r - 0.09) / 3
        j.box(LIGHT, x - 0.014, x + 0.014, top + 0.071, h - 0.086, 0.052)
    j.box(BLACK, -0.438, -0.346, 0.887, 1.01, 0.175, 0.087)
    j.box("Gold", -0.432, -0.356, 0.937, 0.989, 0.213, 0.168)
    j.box(BLACK, -0.039, 0.039, 1.619, 1.78, 0.173, 0.10)
    j.box(PALE, -r, r, -0.02, 0.008, d + 0.023, 0.01)
    if wing:
        for side in (-1, 1):
            u = (r + 0.065) * side
            j.box(LIGHT, u - 0.076, u + 0.076, 0, h + 0.057, d + 0.089, d - 0.012)
        j.box(LIGHT, -r - 0.182, r + 0.182, h, h + 0.145, d + 0.15, d - 0.019)
        return
    for side in (-1, 1):
        u = side * 1.157
        j.box(
            PALE,
            side * 1.005 - 0.185,
            side * 1.005 + 0.185,
            0,
            h + 0.238,
            d + 0.144,
            d - 0.02,
        )
        j.box(PALE, u - 0.174, u + 0.174, 0.14, h + 0.145, d + 0.271, d + 0.095)
        for i in (-1, 0, 1):
            j.box(
                PALE,
                u + i * 0.087 - 0.024,
                u + i * 0.087 + 0.024,
                0.26,
                h - 0.03,
                d + 0.294,
                d + 0.244,
            )
        for z, t, w, out in (
            (-0.025, 0.21, 0.239, 0.364),
            (h - 0.04, h + 0.183, 0.239, 0.349),
            (h + 0.161, h + 0.264, 0.285, 0.397),
        ):
            j.box(PALE, u - w, u + w, z, t, d + out, d - 0.024)
    for z, t, w, out in (
        (h, h + 0.199, 1.35, 0.192),
        (h + 0.199, h + 0.485, 1.412, 0.313),
        (h + 0.485, h + 0.558, 1.48, 0.405),
        (h + 0.558, h + 0.653, 1.564, 0.482),
    ):
        j.box(PALE, -w, w, z, t, d + out, d - 0.02)
    for i in range(-6, 7):
        x = i * 0.219
        j.box(PALE, x - 0.059, x + 0.059, h + 0.349, h + 0.502, d + 0.406, d + 0.302)
    # Smooth segment on the river front and reverse curves on the garden side.
    foot = h + 0.653

    def crown(x):
        t = abs(x) / 1.53
        return (
            0.64 * (1 - t * t) if kind == "river" else 0.71 * (1 - 3 * t * t + 2 * t**3)
        )

    for i in range(-12, 12):
        l, u = 1.53 * i / 12, 1.53 * (i + 1) / 12
        a, b = foot + crown(l), foot + crown(u)
        path = list(dict.fromkeys([(l, foot), (u, foot), (u, b), (l, a)]))
        j.strip(PALE, path, d + 0.239, d - 0.01)
        if not -2 <= i < 2:
            for offset, out, thickness in ((0, 0.384, 0.097), (0.097, 0.481, 0.079)):
                j.strip(
                    PALE,
                    (
                        (l, a + offset),
                        (u, b + offset),
                        (u, b + offset + thickness),
                        (l, a + offset + thickness),
                    ),
                    d + out,
                    d - 0.007,
                )
    # Round the crest above the split cornice in shallow relief.
    j.box(PALE, -0.264, 0.264, foot, foot + 0.106, d + 0.42, d + 0.193)
    profile = (
        (0.106, 0.136),
        (0.17, 0.137),
        (0.211, 0.089),
        (0.31, 0.122),
        (0.411, 0.193),
        (0.49, 0.192),
        (0.566, 0.146),
        (0.615, 0.196),
        (0.661, 0.201),
        (0.692, 0.103),
        (0.775, 0.077),
        (0.826, 0.022),
    )

    def crest(k, section):
        z, radius = section
        angle = pi * k / 8
        return panel.pt(radius * cos(angle), foot + z, d + 0.321 - radius * sin(angle))

    for k in range(16):
        for a, b in pairwise(profile):
            c.add(
                j.mesh, PALE, crest(k, a), crest(k + 1, a), crest(k + 1, b), crest(k, b)
            )
        c.add(
            j.mesh,
            PALE,
            crest(k, profile[-1]),
            crest(k + 1, profile[-1]),
            panel.pt(0, foot + 0.84, d + 0.321),
        )


def wall(p, length, cap, cuts, mesh, solid, panels, label, *, eave=True, belt=False):
    """Fill only between openings and split the water table at doors."""
    half = length / 2
    rect(p, solid, c.BRICK, -half, half, BASE, cap)
    levels = {BASE, cap}
    for x, z, w, h, kind in cuts:
        levels.update((z, z + h))
        opening(p, mesh, panels, label, x, z, w, h, kind)
    for z, t in pairwise(sorted(levels)):
        cursor = -half
        for x, k, w, h, _ in sorted(cuts):
            if k < t and k + h > z:
                rect(p, mesh, c.BRICK, cursor, x - w / 2, z, t)
                cursor = x + w / 2
        rect(p, mesh, c.BRICK, cursor, half, z, t)
    j = c.Joinery(mesh, p)
    if cap > 33.5:
        gaps = sorted(
            (x - w / 2 - 0.046, x + w / 2 + 0.046)
            for x, z, w, h, kind in cuts
            if kind in ("wing", "river", "garden")
        )
        left = -half
        for l, r in gaps + [(half, half)]:
            j.box(c.BRICK, left, l, 29.986, 30.073, 0.048)
            left = r
    if belt:
        j.box(c.BRICK, -half, half, 33.277, 33.49, 0.068)
    if eave:
        # Modillions under an overhanging, stepped timber cornice.
        for a, b, d in (
            (0.42, 0.309, 0.117),
            (0.309, 0.142, 0.172),
            (0.14, 0.086, 0.386),
            (0.086, 0.008, 0.448),
        ):
            j.box(LIGHT, -half, half, cap - a, cap - b, d, -0.033)
        count = round(length / 0.37)
        for i in range(count):
            x = length * ((i + 0.5) / count - 0.5)
            j.box(LIGHT, x - 0.061, x + 0.061, cap - 0.252, cap - 0.118, 0.344, 0.142)
        for x in (-half + 0.287, half - 0.287):
            j.box(LIGHT, x - 0.041, x + 0.041, 28.91, cap - 0.216, 0.113, -0.01)


def roof(mesh, solid, x0, x1, y0, y1, eave, ridge, hip=0):
    """Slate and matching solid roof. Positive hip turns the right end down."""
    mid = (y0 + y1) / 2
    a, b = (x0, y0, eave), (x1, y0, eave)
    c1, d = (x1, y1, eave), (x0, y1, eave)
    l, r = (x0 - min(hip, 0), mid, ridge), (x1 - max(hip, 0), mid, ridge)
    faces = [(a, b, r, l), (c1, d, l, r)]
    if hip > 0:
        faces.append((b, c1, r))
    elif hip < 0:
        faces.append((d, a, l))
    for face in faces:
        for target in (mesh, solid):
            c.add(target, c.SLATE, *(en(*pt) for pt in face))
    # Slate thickness and underside at the outer eave.
    eaves = [(a, b), (c1, d)] + ([(b, c1)] if hip > 0 else [(d, a)] if hip < 0 else [])
    for a, b in eaves:
        c.add(
            mesh,
            "Flashing",
            en(*a[:2], eave - 0.069),
            en(*b[:2], eave - 0.069),
            en(*b),
            en(*a),
        )
    c.add(
        mesh,
        LIGHT,
        en(x0, y1, eave - 0.068),
        en(x1, y1, eave - 0.068),
        en(x1, y0, eave - 0.068),
        en(x0, y0, eave - 0.068),
    )


def chimney(mesh, solid, x, top, bottom, width, depth):
    """Corbeled coping, flashing and a narrow lightning rod."""
    p = plane(x, DEPTH / 2)
    for target in (mesh, solid):
        j = Timber(target, p)
        j.box(c.BRICK, -width, width, bottom, top, depth, -depth)
    j = Timber(mesh, p)
    j.box(
        c.BRICK,
        -width - 0.038,
        width + 0.038,
        top - 0.165,
        top - 0.072,
        depth + 0.042,
        -depth - 0.042,
    )
    j.box(
        "Flashing",
        -width - 0.075,
        width + 0.075,
        top - 0.072,
        top + 0.026,
        depth + 0.075,
        -depth - 0.075,
    )
    j.box("Flashing", -0.014, 0.014, top + 0.006, top + 0.731, 0.014, -0.014)


def main_block(mesh, solid, panels):
    cap = 37.73
    for side, label in ((-1, "River"), (1, "Garden")):
        p = plane(0, DEPTH if side > 0 else 0, 0, side)
        cuts = [(0, 30.226, 1.636, 2.668, label.lower())]
        for x in [0] + [sign * s for s in BAY for sign in (-1, 1)]:
            cuts.append((x, 34.58, 1.167, 1.854, "sash"))
            if x:
                cuts.append((x, 30.866, 1.167, 1.927, "sash"))
                if abs(x) > 3:
                    cuts.append((x, 29.272, 1.17, 0.578, "cellar"))
        wall(p, 2 * MAIN, cap, cuts, mesh, solid, panels, label, belt=True)
    for side in (-1, 1):
        p = plane(side * MAIN, DEPTH / 2, side, 0)
        cuts = [(i * 2.47, 35.28, 0.942, 1.55, "end") for i in (-1, 1)]
        wall(p, DEPTH, cap, cuts, mesh, solid, panels, "Gable", eave=False, belt=True)
        for target in (mesh, solid):
            c.add(
                target,
                c.BRICK,
                p.pt(-4.305, cap, 0),
                p.pt(4.305, cap, 0),
                p.pt(0, 40.72, 0),
            )
        for i in (-1, 1):
            c.Joinery(mesh, p).bar(
                LIGHT, i * 4.309, cap - 0.071, 0, 40.65, 0.134, 0.077
            )
        chimney(mesh, solid, side * 10.426, 43.154, 39.57, 0.379, 0.818)
    roof(mesh, solid, -MAIN - 0.074, MAIN + 0.074, -0.465, DEPTH + 0.465, cap, 40.72)


def wing(mesh, solid, panels, side):
    cap = 33.982
    for face in (-1, 1):
        p = plane(side * (LINK + END) / 2, DEPTH if face > 0 else 0, 0, face)
        cuts = []
        for x in (-3.559, 0, 3.559):
            cuts.extend(
                ((x, 30.798, 1.134, 1.889, "sash"), (x, 29.242, 1.138, 0.566, "cellar"))
            )
        wall(p, END - LINK, cap, cuts, mesh, solid, panels, "Pavilion")
        p = plane(side * (MAIN + LINK) / 2, DEPTH - 0.5 if face > 0 else 0.5, 0, face)
        if face < 0:
            cuts = [(0, 30.078, 1.36, 2.651, "wing")]
            cuts.extend((i * 1.824, 30.798, 0.921, 1.889, "end") for i in (-1, 1))
        elif side > 0:
            cuts = [
                (-1.125, 30.078, 1.36, 2.651, "wing"),
                (0.834, 30.798, 1.092, 1.889, "end"),
                (0.834, 29.247, 1.154, 0.566, "cellar"),
            ]
        else:
            cuts = [
                (0, 30.798, 1.092, 1.889, "sash"),
                (0, 29.246, 1.134, 0.566, "cellar"),
            ]
        wall(p, LINK - MAIN, cap - 0.052, cuts, mesh, solid, panels, "Hyphen")
    end = plane(side * END, DEPTH / 2, side, 0)
    wall(
        end,
        DEPTH,
        cap,
        [(1.97 * side, 30.798, 1.128, 1.889, "sash")],
        mesh,
        solid,
        panels,
        "End",
    )
    for y in (0.25, DEPTH - 0.25):
        ret = plane(side * LINK, y, -side, 0)
        for target in (mesh, solid):
            rect(ret, target, c.BRICK, -0.25, 0.25, BASE, cap)
    # Slightly inset connector joins the pavilion slope at the ridge.
    a, b = sorted((side * MAIN, side * LINK))
    roof(mesh, solid, a, b, 0.034, DEPTH - 0.034, cap - 0.052, 36.366)
    x0, x1 = sorted((side * LINK, side * (END + 0.46)))
    roof(mesh, solid, x0, x1, -0.46, DEPTH + 0.46, cap, 36.75, side * 4.271)
    for target in (mesh, solid):
        p = plane(side * LINK, DEPTH / 2, -side, 0)
        rect(p, target, c.BRICK, -DEPTH / 2 + 0.50, DEPTH / 2 - 0.50, cap - 0.052, cap)
        c.add(target, c.BRICK, p.pt(-4.3, cap, 0), p.pt(4.3, cap, 0), p.pt(0, 36.75, 0))
    chimney(mesh, solid, side * 21.934, 38.984, 35.66, 0.695, 0.55)


def stair(mesh, solid, doorway):
    p = doorway
    kind = p.indices[0]
    if kind == "Hyphen":
        # Broad sandstone steps. Foremost riser penetrates sloping ground.
        for target in (mesh, solid):
            j = c.Joinery(target, p)
            for i in range(6):
                top = -0.019 - 0.18 * i
                depth = 0.91 + 0.289 * i
                j.box(
                    PALE,
                    -0.887,
                    0.887,
                    top - (0.18 if i < 5 else 0.398),
                    top,
                    p.depth + depth,
                    -0.02,
                )
            # Flank the short flights with iron rails. Their centre stays clear.
            for sign in (-1, 1):
                x = sign * 0.842
                rail = c.Panel(
                    "", (), p.pt(x, 0, p.depth), (-p.n[1], p.n[0]), 0, 0, (), 0
                )
                bars = Timber(target, rail)
                bars.box(BLACK, -0.902, -0.856, -0.058, 0.871, 0.024, -0.024)
                bars.box(BLACK, -2.25, -2.204, -0.965, 0.047, 0.024, -0.024)
                bars.box(BLACK, -0.882, 0.012, 0.839, 0.89, 0.027, -0.027)
                path = (
                    (-2.251, 0.012),
                    (-0.879, 0.835),
                    (-0.879, 0.893),
                    (-2.251, 0.07),
                )
                bars.strip(BLACK, path, 0.027, -0.027)
        return
    river = kind == "River"
    count = 6 if river else 5
    rise = 0.128 if river else 0.184
    for i in range(count):
        w = (1.654 if river else 1.538) + i * (0.364 if river else 0.324)
        length = (1.38 if river else 1.096) + i * (0.364 if river else 0.326)
        z = -0.018 - i * rise
        bottom = z - (rise if i < count - 1 else 0.577)
        # The noses catch a small highlight, while collision follows the risers.
        for target in (mesh, solid):
            steps = 32

            def corner(k, h, bevel=0, steps=steps, w=w, length=length):
                t = pi * k / steps
                x = -(w - bevel) * cos(t)
                if river:
                    # The ground falls ~27 cm across the curved foot. Match
                    # part of it, easing to a level landing at the door.
                    h -= x * 0.027 * min(1, max(0, (-h - 0.018) / 0.64))
                return p.pt(x, h, p.depth + (length - bevel) * sin(t))

            bevel = 0.024 if target is mesh else 0
            for k in range(steps):
                c.add(
                    target,
                    PALE,
                    corner(k, bottom),
                    corner(k + 1, bottom),
                    corner(k + 1, z - bevel),
                    corner(k, z - bevel),
                )
                if bevel:
                    c.add(
                        target,
                        PALE,
                        corner(k, z - bevel),
                        corner(k + 1, z - bevel),
                        corner(k + 1, z, bevel),
                        corner(k, z, bevel),
                    )
                c.add(
                    target,
                    PALE,
                    p.pt(0, z, p.depth),
                    corner(k, z, bevel),
                    corner(k + 1, z, bevel),
                )
    j = c.Joinery(mesh, p)
    j.box(PALE, -1.493, 1.493, -0.231, -0.022, p.depth + 0.137, -0.006)
    # Sandstone facing beside the elliptical flights.
    end = 3.64 if river else 3.045
    for left, right in ((-end, -1.435), (1.435, end)):
        j.box(PALE, left, right, -1.50, -0.052, p.depth + 0.096, p.depth - 0.013)
        j.box(
            PALE,
            left - 0.018,
            right + 0.018,
            -0.118,
            -0.054,
            p.depth + 0.129,
            p.depth + 0.082,
        )


@cache
def study():
    objects, panels, solid = {}, [], defaultdict(list)
    for name, function, args in (
        ("Central block", main_block, ()),
        ("North wing", wing, (-1,)),
        ("South wing", wing, (1,)),
    ):
        mesh = defaultdict(list)
        function(mesh, solid, panels, *args)
        objects[name] = mesh
    for door in panels:
        if door.mat == "HouseDoor":
            mesh = defaultdict(list)
            stair(mesh, solid, door)
            label, index = door.indices
            objects[f"Stair {label} {index:02d}"] = mesh
    return objects, solid, panels
