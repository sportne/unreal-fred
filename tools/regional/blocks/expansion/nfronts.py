"""N. George to Hanover, Charles to Prince Edward."""

import math

from . import npublic
from .fronts import CREAM, MIST, PAINT, Block, Design, c, h
from .westfronts import walls

PLANS = {
    2317135: Design("Whitewash", 1, 1, 1, None, "Zinc"),
    2317146: Design("Whitewash", 1, 1, 1, None, "Zinc"),
    2317152: Design("Whitewash", 1, 7, 2, None, "Tar"),
    2317155: Design(
        "Whitewash", 2, 3, 5, 2, c.SLATE, "Mahogany", shutters=True, cover=True
    ),
    2317157: Design("Whitewash", 1, 6, 2, None, "Tar"),
    2317160: Design("Limewash", 1, 0, 1, 0, "Zinc"),
    2317164: Design("Whitewash", 1, 7, 2, 0, "pale"),
    2317168: Design("Whitewash", 1, 2, 2, 1, "pale"),
    2317170: Design("Whitewash", 2, 3, 3, 1, c.SLATE, "Sash", shutters=True),
    2317172: Design(
        CREAM,
        2,
        3,
        3,
        1,
        c.SLATE,
        "PortWine",
        shutters=True,
        cover=True,
        shield="PortWine",
    ),
    2317181: Design(
        CREAM,
        3,
        9,
        1,
        0,
        c.SLATE,
        "Sash",
        fold="hip",
        landing=0.821,
        raise_eave=0.41,
        extra={7: (2, None), 11: (2, None)},
    ),
    2317183: Design("Ivory", 1, 1, 1, 0, "Zinc"),
    2317185: Design("Whitewash", 1, 3, 3, 1, c.SLATE),
    2317191: Design("Whitewash", 1, 4, 2, 0, "Zinc"),
    2317200: Design(MIST, 2, 8, 3, 1, "redroof", "Mahogany", cross=True),
    2317206: Design("Ivory", 1, 1, 1, None, "Tar"),
    2317215: Design("Ivory", 1, 1, 1, None, "Tar"),
    2317216: Design(c.BRICK, 2, 7, 5, 2, c.SLATE, "Mahogany", fold="hip"),
    2317221: Design(
        c.BRICK,
        1,
        13,
        3,
        1,
        c.SLATE,
        "Mahogany",
        fold="hip",
        extra={5: (1, 0), 11: (3, None), 15: (3, None), 19: (5, 2)},
        raise_eave=1.71,
    ),
}


def porch(mesh, wall, depth, top, count, paint, peak=0, ground=npublic, *, radius=None):
    j = c.Joinery(mesh, wall)
    for k in range(count):
        s = 0.34 + k * (wall.w - 0.68) / (count - 1)
        offsets = (depth - 0.35, 0.43) if depth > 5 else (depth - 0.35,)
        for d in offsets:
            foot = ground.surface(wall.pt(s, 0, d)[:2])[0] - 0.067
            h.column(j, s, d, foot, top, radius or (0.182 if peak else 0.138))
    j.box("Ivory", -0.08, wall.w + 0.08, top, top + 0.255, depth)
    j.box(paint, -0.16, wall.w + 0.16, top + 0.255, top + 0.381, depth + 0.114)
    if peak:
        z = top + 0.38
        x = wall.w * 0.5
        h.Timber(mesh, wall).strip(
            "Ivory", ((0, z), (wall.w, z), (x, z + peak)), depth + 0.039, -0.01
        )
        for end in (0, wall.w):
            j.bar("Ivory", end, z, x, z + peak, 0.14, depth + 0.133)
            j.bar(c.SLATE, end, z + 0.099, x, z + peak + 0.099, 0.084, depth + 0.176)


def cupola(mesh, u, v, z):
    j = h.Timber(mesh, c.east(u, v, z))
    for r, a, b, mat in (
        (1.21, -1.8, 0.29, "Ivory"),
        (1.31, 0.29, 0.45, "Whitewash"),
        (0.90, 0.45, 2.03, "Ivory"),
        (1.032, 2.03, 2.177, "Whitewash"),
    ):
        j.box(mat, -r, r, a, b, r, -r)
    corners = [
        c.xyz(u + a, v + b, z + 2.177)
        for a, b in ((1.14, 1.14), (-1.14, 1.14), (-1.14, -1.14), (1.14, -1.14))
    ]
    for a, b in zip(corners, corners[1:] + corners[:1]):
        c.add(mesh, c.SLATE, a, b, c.xyz(u, v, z + 3.793))
        wall = h.plane(a[:2], b[:2])
        trim = h.Timber(mesh, wall)
        trim.box("Sash", 0.61, 1.67, z + 0.591, z + 1.851, -0.22, -0.252)
        for k in range(8):
            level = z + 0.642 + k * 0.152
            trim.box("Ivory", 0.618, 1.662, level, level + 0.08, -0.18, -0.238)


def stair(mesh, door):
    j = c.Joinery(mesh, door)
    start = door.depth
    j.box("Sash", -1.09, 1.09, -1.375, -0.102, start + 1.021, start - 0.008)
    toe = start + 1.021 + 4 * 0.346
    base = min(npublic.surface(door.pt(x, 0, toe)[:2])[0] for x in (-1.09, 0, 1.09))
    rise = (door.origin[2] - 0.102 - base) / 5
    if not 0.11 < rise < 0.19:
        raise ValueError(("Check Hanover steps", rise))
    for k in range(1, 5):
        end = start + 1.021 + k * 0.346
        j.box("Sash", -1.09, 1.09, -1.353, -0.102 - rise * k, end, end - 0.355)
    for x in (-1, 1):
        a, b = (door.pt(x, 0, start + d)[:2] for d in (0.97, 2.354))
        side = h.plane(a, b)
        rail = h.Timber(mesh, side)
        for height in (0.47, 0.97):
            z = door.origin[2] + height
            rail.strip(
                "Sash",
                (
                    (-0.072, z - 0.064),
                    (1.455, z - 0.064 - 4 * rise),
                    (1.455, z + 0.021 - 4 * rise),
                    (-0.072, z + 0.021),
                ),
                0.059,
                -0.059,
            )
        j.box("Sash", x - 0.054, x + 0.054, 0.86, 0.965, start + 0.99, start - 0.012)
        for i in range(5):
            d = start + 0.97 + i * 0.346
            z = 0.908 - rise * i
            j.box("Sash", x - 0.051, x + 0.051, z - 1.08, z, d + 0.042, d - 0.042)
            j.box("Ivory", x - 0.071, x + 0.071, z, z + 0.061, d + 0.072, d - 0.072)


class George(Block):
    def build(self, key):
        mesh, panels = super().build(key)
        owner = int(key[5:])
        edges = walls(h.footprint(key))
        wall = edges[PLANS[owner].front]
        level = self.grade(wall, wall.w / 2)
        if owner == 2317221:
            porch(mesh, wall, 1.91, level + 4.176, 4, "Ivory", 1.416)
            porch(mesh, edges[5], 5.56, level + 3.953, 2, "Ivory", 1.087)
            cupola(mesh, 224.39, 143.52, level + 7.37)
            for u in (216.2, 248.13):
                h.kit.stack(mesh, u, 142.55, level + 5.1, level + 8.32)
        if owner == 2317216:
            j = c.Joinery(mesh, wall)
            mid = wall.w * 0.5
            z = level + 2.28
            for x in (mid - 1.05, mid + 1.05):
                j.box("Ivory", x - 0.14, x + 0.14, level - 0.15, z, 0.361)
            for i in range(18):
                a, b = (math.pi * k / 18 for k in (i, i + 1))
                j.bar(
                    "Ivory",
                    mid + 1.05 * math.cos(a),
                    z + 1.05 * math.sin(a),
                    mid + 1.05 * math.cos(b),
                    z + 1.05 * math.sin(b),
                    0.274,
                    0.389,
                )
        if owner == 2317181:
            stair(mesh, next(p for p in panels if p.mat == "HouseDoor"))
        if owner == 2317170:
            porch(mesh, wall, 1.483, level + 2.895, 4, c.SLATE)
        if owner == 2317200:
            peach = PAINT + "RvApricot_04a87b633fc1bae0"
            ivory = mesh[c.LIB + "Ivory"]
            keep = len(ivory)
            porch(mesh, wall, 1.389, level + 2.99, 4, peach)
            mesh[peach].extend(ivory[keep:])
            del ivory[keep:]
        if owner == 2317155:
            h.kit.stack(mesh, 276.7, 215.8, level + 7.3, level + 10.78)
        return mesh, panels


group = George("N", npublic, PLANS)
REGIONAL = group.ids
HIDE = ()
BLOCKS = {"N": REGIONAL}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
