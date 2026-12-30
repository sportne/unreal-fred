"""Editable exterior details on the pinned downtown and regional bodies."""

import sys
from collections import defaultdict
from dataclasses import replace
from functools import cache
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from blocks.hanover import buildings as kit

from . import houses, regional

c = kit.c
HIDE = kit.HIDE[:1]
BLOCKS = {
    "H": (
        2317220,
        2317224,
        2317227,
        2317230,
        2317234,
        2317235,
        2317197,
        2317217,
        2317210,
    ),
}
TARGETS = {f"VGIN:{i}": block for block, ids in BLOCKS.items() for i in ids}
DOORS = {
    "GwBlue": "navy",
    "GwNere": "PortWine",
    "GwFir": "DeepPine",
    "SwDoor": "Mahogany",
    "HouseDoor": "Sash",
}
GLASS = {"GwGlass", "SwGlass", "SwVent"}
FINISH = {
    "GwVeneer": c.BRICK,
    "GwRed": c.BRICK,
    "GwBrick": "RoseInfill",
    "GwWash": "Whitewash",
    "GwShell": "Limewash",
    "GwIvory": "Ivory",
    "GwMetal": "redroof",
    "GwTar": "Sash",
    "GwLead": "Zinc",
    "GwLip": "DeepPine",
    "GwBay": "RetailGlass",
    "GwGlass": "RetailDark",
    "SwBrick": c.BRICK,
    "SwRoof": "redroof",
    "SwGlass": "RetailGlass",
    "SwVent": "Sash",
    **DOORS,
}


@cache
def sources():
    rows = {k: v for k, v in kit.sources().items() if v[0] in HIDE}
    if rows.keys() - TARGETS.keys() != {
        "VGIN:2317223",
        "VGIN:2317228",
        "VGIN:2317238",
        "VGIN:2317240",
    }:
        raise ValueError("Review the shared C1 George Street batch")
    rows.update(regional.sources(sorted(TARGETS.keys() - rows.keys())))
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
def panels(key):
    if sources()[key][0] not in HIDE:
        return houses.build(key)[1]
    faces = sources()[key][1]
    caps = [
        ("EaPane" if mat in GLASS else "EaDoor" if mat in DOORS else "", t, a)
        for mat, t, a in faces
    ]
    return [replace(p, mat=faces[p.indices[0]][0]) for p in c.panels(caps)]


def entrances():
    for key in TARGETS:
        for p in panels(key):
            if p.mat in DOORS:
                yield key, p


def detail(mesh, key, faces):
    for mat, tri, path in faces:
        finish = FINISH.get(mat, path)
        if mat == "GwSlate":
            finish = c.SLATE if kit.pitched_roof(tri) else "Tar"
        if mat == "SwPale" and min(p[2] for p in tri) > 37.6:
            finish = "redroof"
        c.add(mesh, finish, *tri)
    for p in panels(key):
        j = c.Joinery(mesh, p)
        if p.mat in DOORS:
            kit.Sash(mesh, p, DOORS[p.mat]).door(key)
        elif p.mat == "SwVent":
            # Louvered tower. Blades sit fully inside the existing reveals.
            for k in range(16):
                h = (k + 0.5) * p.h / 16
                j.box("Ivory", -p.w / 2, p.w / 2, h - 0.032, h + 0.032, 0.148)
        elif p.mat == "SwGlass":
            kit.grid(j, "Ivory", 4, 8 if p.h > 3 else 4)
            if p.h > 3:
                for z in (0.25, 0.50, 0.75):
                    j.box(
                        "Ivory",
                        -p.w / 2,
                        p.w / 2,
                        p.h * z - 0.044,
                        p.h * z + 0.044,
                        0.078,
                    )
        elif p.h > 0.19:
            # C1 splits the upper and lower sash with a modeled meeting rail.
            kit.grid(j, "Ivory", 3 if p.w > 1.1 else 2, 2 if p.h > 0.5 else 1)
    for first, count in STAIRS.get(key, ()):
        rails(mesh, faces, first, count)
    if key == "VGIN:2317224":
        west_colonnade(mesh)
    if key == "VGIN:2317230":
        george_balusters(mesh)


def west_colonnade(mesh):
    # 810. Follow the center of each pier, including the wide paired doorway.
    wall = c.Panel("", (), c.xyz(157.96, 0, 0), c.xyz(1, 0, 0)[:2], 1, 1, (), 0)
    j = c.Joinery(mesh, wall)
    for v, foot in (
        (178.68, 20.22),
        (181.64, 20.18),
        (185.05, 20.07),
        (188.28, 19.92),
        (191.09, 19.88),
    ):
        houses.column(j, v, 1.64, foot, 26.96, 0.22)
    j.box("Ivory", 178.31, 191.53, 26.96, 27.32, 1.97)
    j.box("Ivory", 178.26, 191.58, 27.32, 27.44, 2.05)
    j.box("Zinc", 178.21, 191.63, 27.44, 27.53, 2.09)


def george_balusters(mesh):
    # Preserve the central opening and the clear width of the original steps.
    p = c.Panel("", (), c.xyz(0, 133.0, 21.29), c.xyz(0, -1, 0)[:2], 1, 1, (), 0)
    j = c.Joinery(mesh, p)
    for a, b in ((160.98, 163.70), (167.35, 169.94)):
        for z in (0.14, 0.88):
            j.box("Ivory", a, b, z, z + 0.083, 0.224, 0.107)
        count = round((b - a) / 0.147)
        for k in range(count):
            x = a + (k + 0.5) * (b - a) / count
            j.box("Ivory", x - 0.02, x + 0.02, 0.219, 0.89, 0.185, 0.145)


STAIRS = {
    "VGIN:2317230": ((1796, 11), (1979, 12)),
    "VGIN:2317227": ((125, 13),),
}


def rails(mesh, faces, first, count):
    """Black ironwork fitted to three individually pitched George flights."""
    treads = []
    for i in range(first, first + 4 * count, 4):
        u, v, z = zip(*(c.street(p) for _, t, _ in faces[i : i + 2] for p in t))
        if max(z) - min(z) > 0.001 or max(u) - min(u) < 1.8:
            raise ValueError(("Changed tread", i))
        treads.append((min(v) + 0.059, max(z)))
    a, b = treads[0]
    d, e = treads[-1]
    for x in (min(u) + 0.084, max(u) - 0.084):
        p = c.Panel("", (), c.xyz(x - 0.12, 0, 0), c.xyz(1, 0, 0)[:2], 1, 1, (), 0)
        j = c.Joinery(mesh, p)
        for k, (v, z) in enumerate(treads):
            r = 0.034 if k in (0, count - 1) else 0.017
            h = b + 0.91 + (e - b) * (v - a) / (d - a)
            j.box("Sash", v - r, v + r, z - 0.03, h, 0.12 + r, 0.12 - r)
            if k in (0, count - 1):
                j.box("Sash", v - 0.052, v + 0.052, z - 0.014, z + 0.067, 0.172, 0.068)
        for h in (0.22, 0.91):
            j.strip(
                "Sash",
                (
                    (a, b + h - 0.027),
                    (d, e + h - 0.027),
                    (d, e + h + 0.027),
                    (a, b + h + 0.027),
                ),
                0.152,
                0.088,
            )


@cache
def geometry():
    result = {}
    for key, (_, faces) in sources().items():
        mesh = defaultdict(list)
        if sources()[key][0] not in HIDE:
            mesh = houses.build(key)[0]
        elif key in TARGETS:
            detail(mesh, key, faces)
        else:
            for _, tri, path in faces:
                mesh[path].append((tuple(map(c.ue, tri)), c.DEFAULT, c.PIGMENT))
        result["BlockBuilding_" + key[5:]] = dict(mesh)
    return result
