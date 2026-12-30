"""Charles–Princess Anne visual study. Preserve the installed C1 batches and collision."""

import math
import sys
from collections import defaultdict
from dataclasses import replace
from functools import cache
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from blocks.hanover import buildings as kit

c = kit.c
BLOCKS = {
    "F": (2317319, 2317328, 2317336, 2317339, 2317347, 2317354),
    "G": (
        2317240,
        2317245,
        2317247,
        2317250,
        2317257,
        2317260,
        2317261,
        2317274,
        2317278,
        2317284,
        2317298,
        2317300,
        2317306,
        2317308,
        2317315,
    ),
}
TARGETS = {f"VGIN:{i}": block for block, ids in BLOCKS.items() for i in ids}
HIDE = kit.HIDE[:4] + ("SM_C_Base_7050f883670a",)


@cache
def sources():
    """Reuse the two pinned C1 readers. Draw no Hanover trial work or A/B geometry."""
    rows = {k: v for k, v in kit.sources().items() if v[0] in HIDE[:4]}
    rows.update(
        {
            k: (HIDE[-1], f)
            for k, (batch, f) in c.sources().items()
            if batch == c.HIDE[0]
        }
    )
    if set(TARGETS) - rows.keys() or rows.keys() & c.TARGETS.keys() != {
        "VGIN:2317343",
        "VGIN:2317349",
        "VGIN:2317350",
        "VGIN:2317352",
        "VGIN:2317360",
        "VGIN:2317368",
        "VGIN:2317372",
        "VGIN:2317383",
    }:
        raise ValueError("Review overlap with installed downtown")
    return rows


def placements():
    for key, (name, _) in sources().items():
        yield {
            "id": "Building_" + key[5:],
            "mesh": "BlockBuilding_" + key[5:],
            "xyz_cm": [0, 0, -1000],
            "rotation": [0, 0, 0],
            "scale": [1, 1, 1],
            "role": "exterior" if key in TARGETS else "retained",
            "evidence": f"{key} in {name}, " + TARGETS.get(key, "unchanged"),
        }


@cache
def geometry():
    result = {}
    for key, (_, faces) in sources().items():
        mesh = defaultdict(list)
        if key in c.TARGETS:
            # C_Trim stays visible. Re-create only the installed base, including cases.
            mesh = c.detail(key, faces, fittings=defaultdict(list))
        elif key in TARGETS:
            detail(mesh, key, faces)
        else:
            for _, tri, path in faces:
                mesh[path].append((tuple(map(c.ue, tri)), c.DEFAULT, c.PIGMENT))
        result["BlockBuilding_" + key[5:]] = dict(mesh)
    return result


# Several C1 apertures are painted to match a sill, shutter or casing. Use
# only their actual recessed faces. Leave the upper loft hatch at 1011 Charles.
EXTRA_DOORS = {
    2317339: {120},
    2317347: {462},
    2317260: {28, *range(446, 458)},
    2317298: {765},
    2317315: {82, 152, 252, 602, 1058, 1331},
}
DOORS = {"EaDoor"}
GLASS = {"EaPane"}


@cache
def panels(key):
    owner = int(key[5:])
    tagged = []
    for i, (mat, tri, path) in enumerate(sources()[key][1]):
        if any(j in EXTRA_DOORS.get(owner, ()) for j in (i, i - 1)) or (
            mat.endswith(("Leaf", "EntryGlass"))
            and mat not in ("NpEntryGlass",)
            and owner != 2317339
        ):
            tag = "EaDoor"
        else:
            tag = "EaPane" if mat.endswith("Glass") else ""
        tagged.append((tag, tri, path))
    return list(c.panels(tagged))


def entrances():
    for i in COURT:
        key = "VGIN:2317339"
        for _, p in court_panels(sources()[key][1], i):
            if p.mat in DOORS:
                yield key, p
    for key in TARGETS:
        for p in panels(key):
            if p.mat in DOORS:
                yield key, p


# First triangle of each authored glass cap. Displays share the project-made
# merchandise and bronze returns. Keep sloping glazing on the William corner.
DISPLAYS = {
    2317336: {
        27: "ware",
        37: "ware",
        183: "print",
        193: "ware",
        203: "print",
        213: "ware",
        454: "print",
        474: "print",
        1004: "books",
        1024: "books",
        1084: "ware",
        1104: "ware",
        1505: "print",
        1525: "print",
        1662: "books",
    },
    2317261: {21: "print", 71: "ware", 81: "ware"},
    2317298: {108: "books", 118: "print"},
    2317306: {76: "print", 86: "print", 96: "ware", 106: "ware"},
}
OPEN = {2317336: {37, 474, 1024, 1104, 1525}, 2317298: {108}, 2317306: {96}}
TILTED = (44, 54, 245, 255, 275, 285, 349, 359)
PAINT = {
    "NwClaret": "PortWine",
    "NwScarlet": "Cardinal",
    "NwTeal": "DeepPine",
    "NwCream": "Limewash",
    "NwPlaster": "Whitewash",
    "NwRed": "RoseInfill",
    "CrSoftGreen": "sage",
    "CrPlaster": "Whitewash",
    "ChPlaster": "WeatheredLime",
    "ChRusset": "InfillBrick",
    "PaRed": c.BRICK,
    "PaBuff": "cream",
    "PaCornice": "Ivory",
    "PaCharcoal": "Sash",
    # Retain smooth C1 PaPlaster on the tall walls.
    "UpTerrace": c.SLATE,
    "UpCream": "Ivory",
    "UpDusk": "Sash",
    "NpGreen": "DeepPine",
    "NpStraw": "Whitewash",
    "NpDusk": "Sash",
    "NpCream": "cream",
    "NpBuff": "Stone",
    "NpTerrace": "Flashing",
}
STAIRS = {
    # The two mirrored pairs have 15 treads per flight and a shared landing.
    2317240: (738,),
    2317245: (738,),
    2317247: (738,),
    2317250: (690,),
    2317257: (1314, 1494),
}


def finish(owner, i, mat, t, path):
    if (
        owner == 2317336
        and 1380 <= i < 1650
        and mat == "NwIvory"
        and abs(c.normal(t)[2]) < 0.00001
        and min(p[2] for p in t) < 29.55
    ):
        return "Whitewash"
    if mat.endswith("Slate"):
        if owner == 2317354:
            return "steel"
        if owner == 2317339:
            return kit.WARM_ROOF
        if owner in STAIRS:
            return "pale" if min(p[2] for p in t) > 32 else "Flashing"
        if owner == 2317298 and 510 <= i < 800:
            return "Zinc"
        return c.SLATE if kit.pitched_roof(t) else "Tar"
    if mat.endswith(("Brick", "Brickwall")):
        if owner in (2317245, 2317240, 2317339):
            return "InfillBrick"
        return c.BRICK
    if mat.endswith("Graphite"):
        return "Sash"
    if mat.endswith("Base"):
        return "Stone"
    if mat.endswith("Ivory"):
        return "Ivory"
    if mat.endswith("Glass"):
        return "RetailDark"
    return PAINT.get(mat, path)


def profile(owner, i):
    if owner == 2317336:
        for end, paint in (
            (420, "PortWine"),
            (583, "Sash"),
            (950, "Ivory"),
            (1083, "DeepPine"),
            (1130, "plum"),
            (1651, "Sash"),
            (1775, "Bronze"),
            (2119, "DeepPine"),
            (2800, "Sash"),
        ):
            if i <= end:
                return paint
    if owner == 2317315:
        return {602: "Cardinal", 1058: "navy", 1331: "Ivory"}.get(i, "Mahogany")
    if owner == 2317261:
        return "navy" if i < 60 else "DeepPine"
    if owner in STAIRS:
        return "DeepPine" if owner in (2317247, 2317250) else "Sash"
    if owner == 2317347:
        return "DeepPine"
    if owner in (2317339, 2317354, 2317284):
        return "Mahogany"
    return "Sash"


def door(mesh, owner, p):
    i = p.indices[0]
    color = profile(owner, i)
    j = kit.Sash(mesh, p, color)
    opaque = (
        owner
        in (2317240, 2317245, 2317247, 2317250, 2317284, 2317354, 2317347, 2317260)
        or owner == 2317315
        and i != 1331
        or owner == 2317336
        and i in (1776, 1939, 1969, 2381, 2481, 3444)
        or owner == 2317261
        and i == 285
    )
    if opaque:
        j.door("")
        return color
    # Low kick plates and slim paired stiles on glazed street doors.
    r, h = p.w / 2, min(2.32, p.h)
    count = 2 if p.w >= 1.4 else 1
    for side in range(count):
        a, d = p.w * side / count - r, p.w * (side + 1) / count - r
        for x in (a, d - 0.067):
            j.box(color, x, x + 0.067, 0, h, 0.057)
        for z, top in ((0, 0.34), (0.92, 0.985), (h - 0.1, h)):
            j.box(color, a + 0.067, d - 0.067, z, top, 0.044)
        x = a + 0.042 if side or (owner == 2317298 and i == 1062) else d - 0.042
        j.box("Gold", x - 0.017, x + 0.017, 0.86, 1.19, 0.101, 0.052)
        j.box("Bronze", a + 0.086, d - 0.086, 0.024, 0.132, 0.052, 0.04)
    if p.h > h + 0.10:
        for x in (-r, r - 0.043):
            j.box(color, x, x + 0.043, h, p.h, 0.046)
        j.box(color, -r, r, p.h - 0.04, p.h, 0.04)
    if len(p.arch) > 2:
        for a, d in zip(p.arch, p.arch[1:]):
            j.bar(color, *a, *d, 0.036, 0.048)
        for point in p.arch[2:-1:2]:
            j.bar(color, 0, p.h, *point, 0.022, 0.037)
    return "RetailGlass"


class Tilted(c.Panel):
    """Use the actual bottom and head depths of the slanted William windows."""

    def pt(self, s, z, depth):
        return super().pt(s, z, depth + self.slope * z)


def slanted(mesh, faces, i):
    a, d, e = faces[i][1]
    w = math.dist(a, d)
    x, y = (d[1] - a[1]) / w, (a[0] - d[0]) / w
    p = Tilted(
        "ChGlass",
        (i, i + 1),
        tuple((u + v) / 2 for u, v in zip(a, d)),
        (x, y),
        w,
        e[2] - d[2],
        (),
        0.19,
    )
    p.slope = ((e[0] - d[0]) * x + (e[1] - d[1]) * y) / p.h
    kit.grid(c.Joinery(mesh, p), "Bronze", round(w / 1.15), 1)
    c.Joinery(mesh, p).box("Bronze", -w / 2, w / 2, p.h - 0.39, p.h - 0.34, 0.053)
    return p


def detail(mesh, key, faces):
    owner = int(key[5:])
    paint, remove = {}, set()
    if owner == 2317339:
        for i in COURT:
            remove.update((i, i + 1))
            court(mesh, faces, i)
        remove.add(27)
    if owner in WINGS:
        i, other = WINGS[owner]
        remove.update((i, other))
        wing(mesh, owner, faces)
    service(mesh, faces, owner)
    for p in panels(key):
        i = p.indices[0]
        if p.mat in DOORS:
            mat = door(mesh, owner, p)
        else:
            display = i in DISPLAYS.get(owner, {})
            if display:
                c.display(mesh, p, DISPLAYS[owner][i], i in OPEN.get(owner, ()))
                remove.update(p.indices)
                # A single transom bar coincides with the head of each case.
                kit.Sash(mesh, replace(p, mat="EaBikeGlass"), profile(owner, i)).window(
                    ""
                )
            else:
                color = (
                    "Sash"
                    if owner == 2317306 or owner == 2317336 and 1380 <= i < 1505
                    else "Ivory"
                )
                kit.Sash(mesh, p, color).window("")
            mat = "RetailGlass" if p.origin[2] < 22 else "RetailDark"
        paint.update(dict.fromkeys(p.indices, mat))
    for i, (name, tri, path) in enumerate(faces):
        if i in remove:
            continue
        c.add(mesh, paint.get(i) or finish(owner, i, name, tri, path), *tri)
    if owner == 2317298:
        for i in TILTED:
            slanted(mesh, faces, i)
    architecture(mesh, owner, faces)


# Fascias use their existing exposed edges, including the separate canopies.
# Captions and merchandise are illustrative. No modern tenant is asserted.
BOARDS = {
    2317319: ((6, "Sash", "ARTS", "Ivory"),),
    2317328: ((38, "PortWine", 1, "Ivory"),),
    2317336: (
        (434, "Sash", "PRINTS", "Ivory"),
        (494, "DeepPine", 1, "Gold"),
        (1034, "DeepPine", "POETRY", "Gold"),
        (1114, "plum", "TEA", "Ivory"),
        (1672, "Bronze", "STORIES", "Ivory"),
        (2132, "Ivory", 0, "Sash"),
    ),
    2317274: ((4, "navy", "PRINTS", "Ivory"),),
    2317261: ((41, "navy", "ARTS", "Ivory"), (51, "DeepPine", "OLIVE", "Ivory")),
    2317306: ((116, "Sash", "SPICE", "Ivory"),),
    2317315: ((712, "Ivory", 1, "Gold"),),
}
CROWNS = {
    2317336: (267, 273, 424, 514, 1044, 1124, 1537, 1682, 1796, 1879, 2122, 2311, 3332),
    2317339: (144, 154),
    2317347: (86, 204, 472),
    2317354: (122,),
    2317240: (25, 718),
    2317245: (25, 718),
    2317247: (25, 718),
    2317250: (26, 670),
    2317257: (759, 856, 995, 1258),
    2317260: (228, 364, 712),
    2317261: (295,),
    2317284: (437,),
    2317308: (149,),
    2317315: (372, 692, 1128, 1458),
}


def crown(mesh, owner, p, i):
    j = c.Joinery(mesh, p)
    r, h = p.w / 2, p.h
    mat = {
        (2317336, 267): "PortWine",
        (2317336, 273): "PortWine",
        (2317336, 424): "Flashing",
        (2317308, 149): "Flashing",
        (2317261, 295): "Flashing",
    }.get((owner, i), "Ivory")
    j.box(mat, -r, r, 0.65 * h, h, 0.132)
    j.box(mat, -r - 0.01, r + 0.01, h, h + 0.055, 0.18)
    if h > 0.34 and owner not in STAIRS:
        count = round(p.w / 0.46)
        for n in range(count):
            x = p.w * ((n + 0.5) / count - 0.5)
            j.box(mat, x - 0.061, x + 0.061, 0.18 * h, 0.65 * h, 0.096)


def railing(mesh, faces, first):
    """One open-side guard on each existing flight. Follow the actual tread pitch."""
    treads = []
    for i in range(first, first + 180, 12):
        points = sorted({c.street(p) for _, t, _ in faces[i : i + 2] for p in t})
        if (
            len(points) != 4
            or max(p[2] for p in points) - min(p[2] for p in points) > 0.001
        ):
            raise ValueError(("Stair changed", i))
        u, v, z = zip(*points)
        treads.append((sum(u) / 4, max(v) - 0.07, min(z)))
    # Front faces point toward George. Screen-right runs down the u axis.
    start, end = treads[0], treads[-1]
    p = c.Panel("", (), c.xyz(0, start[1] - 0.16, 0), c.xyz(0, 1, 0)[:2], 1, 1, (), 0)
    j = c.Joinery(mesh, p)
    du, dz = (end[0] - start[0]) / 14, (end[2] - start[2]) / 14
    for k, (u, _, z) in enumerate(treads):
        for offset in (-0.24, 0.24):
            x = -(u + offset * du)
            post = (k == 0 and offset < 0) or (k == 14 and offset > 0)
            r = 0.055 if post else 0.019
            h = z + 0.94 + dz * offset
            j.box("Ivory", x - r, x + r, z - 0.052, h, 0.16 + r, 0.16 - r)
            if post:
                j.box("Ivory", x - 0.074, x + 0.074, h, h + 0.063, 0.234, 0.086)
    a, h = -start[0] + du * 0.24, start[2] + 0.92 - 0.24 * dz
    d, e = -end[0] - du * 0.24, end[2] + 0.92 + dz * 0.24
    if a > d:
        a, d, h, e = d, a, e, h
    j.strip("Ivory", ((a, h - 0.072), (d, e - 0.072), (d, e), (a, h)), 0.205, 0.115)


def landing(mesh, faces, first):
    points = [c.street(p) for _, t, _ in faces[first : first + 2] for p in t]
    u, v, z = zip(*points)
    w = max(u) - min(u) - 0.12
    p = c.Panel(
        "",
        (),
        c.xyz(sum((min(u), max(u))) / 2, max(v) - 0.2, max(z)),
        c.xyz(0, 1, 0)[:2],
        w,
        1,
        (),
        0,
    )
    j = c.Joinery(mesh, p)
    count = round(w / 0.165)
    for i in range(count + 1):
        x = w * (i / count - 0.5)
        r = 0.048 if i in (0, count) else 0.018
        j.box("Ivory", x - r, x + r, -0.034, 0.92, 0.13 + r, 0.13 - r)
    j.box("Ivory", -w / 2 - 0.064, w / 2 + 0.064, 0.91, 0.992, 0.19, 0.07)


def dormers(mesh, centers, v, z, facing, half, height, rise, depth):
    """Rotate one recessed William Pilot dormer to either street slope."""
    unit = defaultdict(list)
    c.dormer(unit, 0, 0, 0, half, height, rise, depth)
    for u in centers:
        x, y, _ = c.xyz(u, v, z)
        for path, faces in unit.items():
            for tri, uv, pigment in faces:
                points = tuple(
                    (100 * x + facing * b, -100 * y - facing * a, 100 * z + d)
                    for a, b, d in tri
                )
                mesh[path].append((points, uv, pigment))


def copper_hip(mesh):
    """A shallow standing-seam cap over the flat C1 roof, clear of the rear notch."""
    low, high = 28.104, 30.13
    a, b, d, e, f = (
        (111.87, 9.29),
        (112.63, 8.67),
        (119.23, 8.67),
        (119.23, 28.41),
        (111.87, 28.41),
    )
    near, far = (115.55, 12.35), (115.55, 24.73)
    for p, q, end, start in (
        (a, b, near, near),
        (b, d, near, near),
        (d, e, far, near),
        (e, f, far, far),
        (f, a, near, far),
    ):
        edge = [c.xyz(*p, low), c.xyz(*q, low), c.xyz(*end, high)]
        if end != start:
            edge.append(c.xyz(*start, high))
        c.add(mesh, "sage", *edge)
        c.add(mesh, "Flashing", c.xyz(*p, 28.06), c.xyz(*q, 28.06), edge[1], edge[0])
    # Narrow folded seams follow the visible two slopes, clipped by the hips.
    for normal, length, base, direction in (
        ((-1, 0), 19.74, (111.87, 8.67), (0, 1)),
        ((0, -1), 7.36, (111.87, 8.67), (1, 0)),
    ):
        for i in range(1, round(length / 0.6)):
            s = i * length / round(length / 0.6)
            if s < 0.80:
                continue
            run = min(s, length - s, 3.68) - 0.035

            def point(offset, d, s=s, base=base, direction=direction, normal=normal):
                u, v = (
                    a + b * (s + offset) - n * d
                    for a, b, n in zip(base, direction, normal)
                )
                return c.xyz(u, v, low + 0.026 + d * (high - low) / 3.68)

            quad = (
                point(-0.014, 0),
                point(0.014, 0),
                point(0.014, run),
                point(-0.014, run),
            )
            c.add(mesh, "Zinc", *quad[:: 1 if normal[0] == 0 else -1])


def architecture(mesh, owner, faces):
    for i in CROWNS.get(owner, ()):
        crown(mesh, owner, c.plane(faces, i), i)
    for i, paint, text, ink in BOARDS.get(owner, ()):
        kit.sign(mesh, c.plane(faces, i), paint, text, ink)
    if owner in STAIRS:
        for first in STAIRS[owner]:
            railing(mesh, faces, first)
        landing(mesh, faces, 1126 if owner == 2317257 else 2)
    if owner == 2317315:
        copper_hip(mesh)
    if owner == 2317336:
        dormers(mesh, (171.13, 176.25), -11.94, 27.57, 1, 0.78, 1.55, 0.55, 3.50)
    if owner == 2317339:
        for centers, v, z in COURT_DORMERS:
            dormers(mesh, centers, v, z, 1, 0.71, 1.42, 0.52, 2.18)
        dormers(
            mesh,
            (162.3, 176.3),
            -70.14,
            27.24,
            -1,
            0.72,
            1.43,
            0.56,
            2.22,
        )
        for u in (158.2, 164, 171.4, 178.1, 183.5):
            kit.stack(mesh, u, -65.5, 30.2, 32.11, 0.9)
    if owner == 2317300:
        for i in (2, 4):
            p = c.plane(faces, i)
            j = c.Joinery(mesh, p)
            j.box("Flashing", -p.w / 2, p.w / 2, 0, 0.036, 0.034)
            j.box("Zinc", -p.w / 2, p.w / 2, p.h, p.h + 0.035, 0.052)


# The larger v coordinate faces the court. The central notch reaches almost to
# the ridge, so keep its 3.29 m width clear. Sills track the stepped eaves.
COURT_DORMERS = (
    ((159.0, 162.5, 168.85, 171.83), -61.95, 27.94),
    ((174.72, 177.67), -61.22, 27.23),
    ((180.30, 182.75), -60.45, 26.53),
)


def eaves(mesh, faces, i, p):
    j = c.Joinery(mesh, p)
    a, d, h = -p.w / 2, p.w / 2, p.h
    if i == 24:
        # Follow both original rakes of the brick gable up to its apex.
        def local(point):
            x, y, z = c.sub(point, p.origin)
            return y * p.n[0] - x * p.n[1], z

        foot, apex, corner = map(local, faces[26][1])
        for l, r in ((corner, apex), (apex, foot)):
            j.bar("Ivory", *l, *r, 0.166, 0.147)
            j.bar("Zinc", l[0], l[1] + 0.08, r[0], r[1] + 0.08, 0.058, 0.166)
        a = foot[0]
    j.box("Ivory", a, d, h - 0.205, h - 0.024, 0.146)
    j.box("Zinc", a - 0.016, d + 0.016, h - 0.085, h + 0.027, 0.227)
    if i != 40:
        x = d - 0.15
        j.box("Zinc", x - 0.042, x + 0.042, 0.28, h - 0.086, 0.201, 0.111)
        for z in (1.15, 3.17, 5.4):
            j.box("Flashing", x - 0.058, x + 0.058, z, z + 0.041, 0.213)


# The interior of 1011 Charles is visible from both the court and the mews.
# Retain each original wall edge, including the jogs at 24 and 40. Sill levels
# on the four court doors follow the ground. Upper rows are illustrative.
COURT = {
    6: ("InfillBrick", 7, None),
    10: ("Limewash", 2, None),
    14: ("InfillBrick", 2, None),
    24: ("InfillBrick", 5, (3, 20.32)),
    30: ("Limewash", 3, (0, 20.36)),
    34: ("Whitewash", 3, (2, 20.46)),
    40: ("InfillBrick", 1, None),
    46: ("InfillBrick", 3, (1, 20.50)),
}


def court_panels(faces, i):
    p = c.plane(faces, i)
    _, count, threshold = COURT[i]
    for j in range(count):
        x = p.w * ((j + 0.5) / count - 0.5)
        for level in range(2):
            is_door = threshold and j == threshold[0] and level == 0
            z = threshold[1] if is_door else (23.73 if level else 21.23)
            tag = "EaDoor" if is_door else "EaPane"
            yield (
                x,
                c.Panel(
                    tag,
                    (i,),
                    p.pt(x, z - p.origin[2], -0.18),
                    p.n,
                    1.04,
                    2.25 if is_door else 1.48,
                    (),
                    0.18,
                ),
            )


def court(mesh, faces, i):
    paint = COURT[i][0]
    p = c.plane(faces, i)
    eaves(mesh, faces, i, p)
    # Preserve the original roof break across the irregular gable.
    left = faces[i + 1][1][2]
    right = faces[i][1][2]
    top = 6.15
    a, d = -p.w / 2, p.w / 2
    q = lambda s, z: p.pt(s, z, 0)
    if i == 24:
        corner = faces[27][1][2]
        c.add(mesh, paint, q(a, top), q(d, top), right)
        c.add(mesh, paint, q(a, top), right, left)
        c.add(mesh, paint, q(a, top), left, corner)
    else:
        c.add(mesh, paint, q(a, top), q(d, top), right, left)
    bays(mesh, paint, p, top, court_panels(faces, i))


WINGS = {2317284: (48, 50), 2317315: (1904, 1905)}


def wing_panels(owner, p):
    if owner == 2317284:
        centers = (-1.40, 1.40)
        levels, width, height = (20.68, 23.58), 1.17, 1.69
    else:
        centers = (-9.14, -6.64, -3.31, -0.81, 2.53, 5.03, 8.36, 10.86)
        levels, width, height = (21.05, 25.21), 1.19, 2.17
    for x in centers:
        for z in levels:
            yield (
                x,
                c.Panel(
                    "EaPane",
                    (),
                    p.pt(x, z - p.origin[2], -0.18),
                    p.n,
                    width,
                    height,
                    (),
                    0.18,
                ),
            )


def wing(mesh, owner, faces):
    i, other = WINGS[owner]
    p = c.plane(faces, i)
    if owner == 2317284:
        # Preserve the original high return. Cut only the two lower triangles.
        paint = faces[i][2]
        top = p.h - 0.19
        b = p.w / 2
        tip, right, corner = faces[other][1]
        # A sloping diagonal from the origin to the upper notch must be
        # retained. Rebuild the rectangular low wing beginning at that notch.
        x = b - math.dist(right, corner)
        c.add(mesh, paint, tip, p.pt(x, 0, 0), corner)
        p = replace(p, origin=p.pt((x + b) / 2, 0, 0), w=b - x)
        c.add(mesh, paint, p.pt(-p.w / 2, top, 0), p.pt(p.w / 2, top, 0), right, corner)
    else:
        paint = c.BRICK
        top = p.h
    bays(mesh, paint, p, top, wing_panels(owner, p))


def bays(mesh, paint, p, top, openings):
    a, d = -p.w / 2, p.w / 2
    q = lambda s, z: p.pt(s, z, 0)
    edge = a
    for n, (x, pane) in enumerate(openings):
        l, r = x - pane.w / 2, x + pane.w / 2
        if n % 2 == 0:
            c.add(mesh, paint, q(edge, 0), q(l, 0), q(l, top), q(edge, top))
            base = 0
        z = pane.origin[2] - p.origin[2]
        c.add(mesh, paint, q(l, base), q(r, base), q(r, z), q(l, z))
        base = z + pane.h
        if n % 2:
            c.add(mesh, paint, q(l, base), q(r, base), q(r, top), q(l, top))
            edge = r
        ring = ((l, z), (r, z), (r, base), (l, base))
        for k, point in enumerate(ring):
            prev = ring[k - 1]
            c.add(
                mesh,
                paint,
                q(*prev),
                q(*point),
                p.pt(*point, -0.18),
                p.pt(*prev, -0.18),
            )
        mat = "DeepPine" if pane.mat in DOORS else "RetailDark"
        c.add(mesh, mat, *(p.pt(*point, -0.18) for point in ring))
        j = kit.Sash(mesh, pane, mat if pane.mat in DOORS else "Ivory")
        if pane.mat in DOORS:
            j.door("")
            j.box("Stone", -0.63, 0.63, -0.23, -0.005, 0.23)
            j.box("Ivory", -0.68, 0.68, pane.h, pane.h + 0.14, 0.31)
        else:
            j.window("")
    c.add(mesh, paint, q(edge, 0), q(d, 0), q(d, top), q(edge, top))


def service(mesh, faces, owner):
    # Reinforce the long plain service stretches without inferring more exits.
    for i in {
        2317336: (3302, 3304, 3316),
        2317298: (12, 14),
        2317284: (14, 16, 20),
    }.get(owner, ()):
        p = c.plane(faces, i)
        paint = faces[i][2] if owner == 2317284 else "InfillBrick"
        kit.coping(mesh, p, paint)
        j = c.Joinery(mesh, p)
        count = max(2, round(p.w / 5.5))
        for n in range(1, count):
            x = (n / count - 0.5) * p.w
            j.box(paint, x - 0.17, x + 0.17, 0.02, p.h - 0.29, 0.104)
            j.box("Stone", x - 0.21, x + 0.21, p.h - 0.46, p.h - 0.29, 0.139)
