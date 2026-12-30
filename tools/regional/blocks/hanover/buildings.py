"""Transient George–Hanover exteriors based on the authored C1 publication.

The five actors stay in place for collision. Re-emit the unchanged neighbors
at their existing pivot, including only the visible *base* of the A church.
"""

import hashlib
import itertools
import json
import math
import struct
import sys
from collections import defaultdict
from dataclasses import replace
from functools import cache
from pathlib import Path

# Use a qualified module name so both building generations can coexist.
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from blocks import buildings as c

BATCHES = tuple("SM_Keep_C1_building_block_" + str(i) for i in (0, 10, 20, 30)) + (
    c.HIDE[-1],
)
HIDE = BATCHES[:-1] + ("SM_A_Base_88d13d0cb41f",)
C1_REVIEWED = "8bd0b46046748b2faa3df466ef16132739c88bd8569aa4ca3fff2da461f14b53"
BLOCKS = {
    "D": (2317223, 2317228, 2317238, 2317244, 2317255, 2317271),
    "E": (2317249, 2317256, 2317268, 2317291, 2317296, 2317302, 2317303),
}
TARGETS = {f"VGIN:{i}": block for block, ids in BLOCKS.items() for i in ids}
CHURCH = "VGIN:2317388"


@cache
def sources():
    """Check C1 order, face assignments and all floats of the original render transfers."""
    rows = json.loads(c.INDEX.read_bytes())["rows"]
    fields = "ids", "pivot", "materials", "triangles", "digest"
    chosen = [(k, *(rows[k][f] for f in fields)) for k in BATCHES]
    if (
        hashlib.sha256(json.dumps(chosen, separators=(",", ":")).encode()).hexdigest()
        != C1_REVIEWED
    ):
        raise ValueError("Review Hanover face assignments before updating C1")
    publication = json.loads(c.SOURCE.read_bytes())
    objects = {}
    for mesh in publication["meshes"]:
        if "building" in mesh["name"]:
            for obj in mesh["objects"]:
                if obj["id"] in objects:
                    raise ValueError(obj["id"])
                objects[obj["id"]] = mesh, obj
    result = {}
    for batch, live in zip(BATCHES, HIDE):
        row = rows[batch]
        paths = [path.split(".")[0] for path in row["materials"]]
        slots = {
            path.rsplit("/", 1)[1].rsplit("_", 1)[0][6:]: i
            for i, path in enumerate(paths)
        }
        pos, indices = bytearray(), bytearray()
        for key in row["ids"]:
            mesh, obj = objects[key]
            faces = []
            for i in range(obj["start"], obj["start"] + obj["count"]):
                mat = mesh["materials"][mesh["slots"][i]].removeprefix("M_WP_")
                tri = tuple(tuple(mesh["vertices"][j]) for j in mesh["faces"][i])
                slot = slots[mat]
                pos.extend(struct.pack("<9f", *(n for p in tri for n in c.ue(p))))
                indices.extend(struct.pack("<i", slot))
                faces.append((mat, tri, paths[slot]))
            if key in result:
                raise ValueError(key)
            result[key] = live, faces
        payload = (
            pos + struct.pack("<6f", 0, 0, 1, 0, 0, 1) * row["triangles"] + indices
        )
        if (
            row["pivot"] != [0, 0, -1000]
            or hashlib.sha256(payload).hexdigest() != row["digest"]
        ):
            raise ValueError("Source changed in " + batch)
    if set(TARGETS) - result.keys() or set(result) & c.TARGETS.keys() != {CHURCH}:
        raise ValueError("Unexpected overlap with previous blocks")
    return result


GLASS = {
    "SoGlass",
    "SoBay",
    "SoScreen",
    "SoArch",
    "SoShop",
    "PdPane",
    "ReGlass",
    "GeGlass",
    "SeGlass",
    "SpGlass",
    "HnGlass",
}
DOORS = {
    "SoGlassDoor",
    "SoWhiteDoor",
    "SoBlue",
    "SoPurple",
    "SoFir",
    "PdOak",
    "PdJailDoor",
    "ReGlassDoor",
    "ReDark",
    "ReFir",
    "GeDark",
    "GeWine",
    "SeGlassDoor",
    "SeBlue",
    "SeCore",
    "SpWine",
    "SpInk",
    "HnDoor",
}


@cache
def panels(key):
    """Label glazing for the shared C1 connected-cap walker without editing its palette."""
    faces = sources()[key][1]
    caps = []
    for i, (mat, tri, path) in enumerate(faces):
        if mat == "GeWine" and i not in {
            1687,
            1688,
            1727,
            1728,
            2739,
            2740,
            2878,
            2879,
            3121,
            3122,
            3131,
            3132,
            3141,
            3142,
        }:
            # Other wine-painted pieces are fascia boards or deep side returns.
            mat = ""
        tag = "EaPane" if mat in GLASS else "EaDoor" if mat in DOORS else ""
        caps.append((tag, tri, path))
    result = []
    for p in c.panels(caps):
        i = p.indices[0]
        if key == "VGIN:2317302" and i in (146, 230):
            # Glazed cutouts already inset into the two SpInk leaves.
            continue
        depth = p.depth
        if key == "VGIN:2317271" and i == 3432:
            depth = 1.48
        if key == "VGIN:2317268" and i == 1662:
            depth = 1.66
        if key == "VGIN:2317271" and i in (3121, 3131, 3141):
            # Set the leaf above the uphill jamb on George's steep return.
            p = replace(p, origin=p.pt(0, 0.106, 0), h=p.h - 0.106)
        result.append(replace(p, mat=faces[i][0], depth=depth))
    return result


def entrances():
    for key in TARGETS:
        for p in panels(key):
            if p.mat in DOORS:
                yield key, p


def placements():
    return [
        {
            "id": "Building_" + key[5:],
            "mesh": "BlockBuilding_" + key[5:],
            "xyz_cm": [0, 0, -1000],
            "rotation": [0, 0, 0],
            "scale": [1, 1, 1],
            "role": "exterior" if key in TARGETS else "retained",
            "evidence": f"{key} in {live}, "
            + (f"block {TARGETS[key]}" if key in TARGETS else "unchanged"),
        }
        for key, (live, _) in sources().items()
    ]


@cache
def geometry():
    result = {}
    for key, (_, faces) in sources().items():
        mesh = defaultdict(list)
        if key == CHURCH:
            # The current A_Trim child stays live. Match baseline/downtown_shapes.split().
            mesh = c.detail(key, faces, fittings=defaultdict(list))
        elif key in TARGETS:
            detail(mesh, key, faces)
        else:
            for _, tri, path in faces:
                mesh[path].append((tuple(map(c.ue, tri)), c.DEFAULT, c.PIGMENT))
        result["BlockBuilding_" + key[5:]] = dict(mesh)
    return result


# Context paint where the actual palette has no equivalent. Use the old 3L
# brick bond on painted and raw masonry, never break swatches within a plane.
FINISH = {
    **dict.fromkeys(
        ["SoRed", "SoRose", "SeBrick", "PdBrick", "HnBrick", "ReMasonry", "GeBrick"],
        c.BRICK,
    ),
    "SoAddition": c.BRICK,
    "SoHall": "InfillBrick",
    "ReRed": "InfillBrick",
    "PdLime": "Whitewash",
    "PdStucco": "Whitewash",
    "PdPlinth": "WeatheredLime",
    "GeIvory": "Whitewash",
    "GeInk": "Sash",
    "GeWine": "PortWine",
    "HnMilk": "Whitewash",
    "HnStone": "Limewash",
    "HnDark": "Sash",
    "SoStoneFace": "Ash",
    "SoSteps": "Stone",
    "SoIvory": "Ivory",
    "SoLime": "cream",
    "RePlaster": "Limewash",
    "ReScreenInset": "RetailGlass",
    "SpShell": "Limewash",
    "SpCream": "Whitewash",
    "SpTar": "Sash",
    "SpStone": "pale",
    "SpPave": "Stone",
    "SpShutter": "navy",
    "SpWine": "PortWine",
    "PdRoof": c.SLATE,
    "SeSlate": c.SLATE,
    "SpSlate": c.SLATE,
    "SoSlate": c.SLATE,
}

# Shop displays use *existing openings*, keyed by the first triangle of each
# C1 recessed glass cap. Leave the transoms, café lights and narrower panes.
DISPLAYS = {
    2317228: {779: "print", 789: "print", 895: "ware", 905: "ware", 2526: "print"},
    2317271: {
        46: "ware",
        481: "print",
        664: "books",
        889: "ware",
        909: "ware",
        1146: "print",
        1156: "print",
        1323: "books",
        1343: "books",
        1500: "print",
        1520: "print",
        1677: "ware",
        1697: "ware",
        2729: "print",
        2749: "print",
        3422: "ware",
        3442: "print",
        4210: "books",
        4230: "books",
        4250: "ware",
    },
    2317268: {
        29: "print",
        37: "print",
        137: "ware",
        153: "ware",
        1229: "books",
        1237: "books",
        2067: "ware",
        2091: "ware",
        2147: "print",
        2163: "print",
    },
    2317291: {
        555: "ware",
        577: "ware",
        647: "print",
        669: "print",
        739: "books",
        761: "books",
        1252: "ware",
    },
}
OPEN = {
    2317228: {789},
    2317271: {481, 889, 1520, 2749, 4210},
    2317268: {37, 1237, 2147},
    2317291: {577},
}

# The same fascia color continues through the frame and leaf in a bay.
FRAMES = {
    2317271: (
        (490, "Sash"),
        (888, "PortWine"),
        (1145, "DeepPine"),
        (1322, "DeepPine"),
        (1499, "Sash"),
        (1676, "navy"),
        (1950, "PortWine"),
        (2799, "Sash"),
        (3400, "PortWine"),
        (4181, "Bronze"),
        (4564, "DeepPine"),
    ),
    2317268: (
        (136, "plum"),
        (536, "DeepPine"),
        (618, "Bronze"),
        (952, "Cardinal"),
        (1228, "DeepPine"),
        (1629, "navy"),
        (2066, "sage"),
        (2146, "DeepPine"),
        (2242, "Sash"),
        (2649, "navy"),
        (4098, "Mahogany"),
    ),
    2317291: (
        (554, "Sash"),
        (646, "navy"),
        (738, "Sash"),
        (1251, "DeepPine"),
        (1437, "navy"),
        (1439, "navy"),
        (1440, "Sash"),
        (1744, "DeepPine"),
    ),
}

OPAQUE = {
    "SoWhiteDoor": "SoWhiteDoor",
    "SoPurple": "PortWine",
    "SoFir": "DeepPine",
    "SoBlue": "navy",
    "PdOak": "Mahogany",
    "PdJailDoor": "DeepPine",
    "ReDark": "Sash",
    "ReFir": "DeepPine",
    "SeBlue": "navy",
    "SeCore": "steel",
    "SpWine": "PortWine",
}


@cache
def context_door():
    return next(
        path for name, _, path in sources()["VGIN:2317223"][1] if name == "SoWhiteDoor"
    )


def profile(owner, p):
    if p.mat == "SoWhiteDoor":
        return context_door()
    if p.mat in OPAQUE:
        return OPAQUE[p.mat]
    if owner in FRAMES:
        return next(color for end, color in FRAMES[owner] if p.indices[0] <= end)
    return "Bronze" if owner in {2317228, 2317249} else "Sash"


class Sash(c.Joinery):
    """Reuse the 3L fittings with a site-specific frame finish."""

    def __init__(self, mesh, panel, color):
        super().__init__(mesh, panel)
        self.color = color

    def strip(self, mat, path, d, back=-0.005):
        if mat in {"Mahogany", "Sash", "Ivory"}:
            mat = self.color
        super().strip(mat, path, d, back)


def leaf(mesh, owner, p):
    trim = profile(owner, p)
    i = p.indices[0]
    r = p.w / 2
    j = c.Joinery(mesh, p)
    if owner == 2317271 and i in (3121, 3131, 3141):
        j.box("pale", -r - 0.05, r + 0.05, -0.246, 0, p.depth + 0.042)
    if owner == 2317244 and i in (524, 838):
        j.box(
            "Stone", -r - 0.14, r + 0.14, -0.48, -0.135, p.depth + 0.32, p.depth - 0.018
        )
    if p.mat == "SpInk":
        # Keep the dark front doors' small inset vision panels unobstructed.
        s = (-1 if i == 332 else 1) * (r - 0.047)
        j.box("Bronze", s - 0.019, s + 0.019, 0.84, 1.16, 0.091)
        j.box("Bronze", -r + 0.04, r - 0.04, 0.036, 0.132, 0.019)
        return
    closed = p.mat in OPAQUE or owner == 2317255
    if p.w < 0.82:
        # Paired narrow leaves. A single floating panel and mirrored handles.
        left = i in {595, 746, 1140, 1522, 827, 2562, 69, 663, 140, 567, 659, 751}
        edge = (r - 0.044) * (1 if left else -1)
        for x in (-r, r - 0.064):
            j.box(trim, x, x + 0.064, 0, p.h, 0.058)
        j.box(trim, -r + 0.064, r - 0.064, 0, 0.34, 0.047)
        j.box(trim, -r + 0.064, r - 0.064, p.h - 0.102, p.h, 0.047)
        if closed:
            for a, h in ((0.22, 0.85), (1.02, p.h - 0.2)):
                j.box(trim, -r + 0.094, r - 0.094, a, h, 0.066)
                j.box(trim, -r + 0.11, r - 0.11, a + 0.024, h - 0.024, 0.08)
        else:
            j.box(trim, -r + 0.064, r - 0.064, 1, 1.045, 0.047)
        j.box("Gold", edge - 0.021, edge + 0.021, 0.86, 1.16, 0.096, 0.051)
        return
    Sash(mesh, p, trim).door("VGIN:2317352" if closed else "")


def light(mesh, owner, p):
    i = p.indices[0]
    if i in DISPLAYS.get(owner, {}):
        c.display(mesh, p, DISPLAYS[owner][i], i in OPEN.get(owner, set()))
    color = "Ivory"
    if p.origin[2] < 15 and owner in FRAMES:
        color = profile(owner, p)
    if p.mat in {"SoShop", "SoBay"} or owner == 2317249:
        color = "Bronze"
    if p.mat == "PdPane" and p.h > 4:
        color = "Mahogany"
    if owner == 2317302:
        color = "Sash"
    j = Sash(mesh, p, color)
    if owner == 2317268 and i in range(1271, 1328):
        # Industrial paired lights, fifteen panes each.
        grid(j, "Sash", 3, 5)
    elif owner == 2317271 and i in (3596, 3627, 3658):
        j.window("")
        for x in (-p.w / 6, p.w / 6):
            j.box("Ivory", x - 0.037, x + 0.037, 0, p.h, 0.068)
    elif p.h < 1 and p.w > 1.4:
        # Clerestory above a display. Leave a single row of small lights.
        count = round(p.w / 0.58)
        for n in range(1, count):
            x = p.w * (n / count - 0.5)
            j.box(color, x - 0.018, x + 0.018, 0, p.h, 0.038)
    elif owner == 2317303:
        # Each half sash is a separate authored opening.
        for x in (-p.w / 6, p.w / 6):
            j.box(color, x - 0.011, x + 0.011, 0, p.h, 0.028)
        j.box(color, -p.w / 2, p.w / 2, p.h * 0.5 - 0.012, p.h * 0.5 + 0.012, 0.03)
    else:
        j.window("")
    if owner == 2317268 and i in (953, 973):
        # Green arch applied around each of the existing side lights.
        arch = [
            (
                math.cos(k * math.pi / 16) * (p.w / 2 + 0.092),
                p.h - 0.025 + math.sin(k * math.pi / 16) * 0.445,
            )
            for k in range(17)
        ]
        for a, z in itertools.pairwise(arch):
            j.bar("DeepPine", *a, *z, 0.108, p.depth + 0.115)
        for x in (-p.w / 2 - 0.092, p.w / 2 + 0.092):
            j.box("DeepPine", x - 0.056, x + 0.056, -0.06, p.h, p.depth + 0.117)
        j.box(
            "DeepPine",
            -p.w / 2 - 0.149,
            p.w / 2 + 0.149,
            p.h - 0.05,
            p.h + 0.054,
            p.depth + 0.105,
        )
    if owner == 2317268 and i in (
        2115,
        2123,
        2131,
        2203,
        2211,
        2219,
        2227,
        2301,
        2309,
        2317,
    ):
        for side in (-1, 1):
            x = side * (p.w / 2 + 0.257)
            mat = "navy" if i > 2240 else "DeepPine" if i < 2200 else "Sash"
            j.box(
                mat,
                x - 0.182,
                x + 0.182,
                -0.02,
                p.h + 0.02,
                p.depth + 0.058,
                p.depth - 0.01,
            )
            for z in (0.06, 0.5 * p.h, p.h - 0.06):
                j.box(
                    mat,
                    x - 0.178,
                    x + 0.178,
                    z - 0.033,
                    z + 0.033,
                    p.depth + 0.082,
                    p.depth + 0.05,
                )
    if p.mat == "PdPane" and p.h > 4:
        for side in (-1, 1):
            x = side * p.w * 0.25
            for n in range(1, 5):
                z = p.h * n / 5
                for a, b in ((-0.15, 0.15), (0.15, -0.15)):
                    j.bar("Gold", x + a, z - 0.21, x + b, z + 0.21, 0.017, 0.035)


# The upper lights over the lower paired lancets have unequal jamb heights,
# so the common rectangular and arched panel walker leaves them untouched.
LANCETS = (3792, 3802, 3858, 3868, 3924, 3934, 3990, 4000)
CONTEXT = "/Game/World/MarketStreets/Context/Materials/MI_WP_"
PORCELAIN = CONTEXT + "PaCornice_1dd3b9ddf35a1271"
WARM_ROOF = CONTEXT + "VtRoof_19d9f68fc38727e7"


def detail(mesh, key, faces):
    owner = int(key[5:])
    glazing, remove = {}, set()
    for p in panels(key):
        i = p.indices[0]
        if p.mat in DOORS:
            leaf(mesh, owner, p)
            mat = OPAQUE.get(p.mat, "RetailDark")
            if p.mat == "SoWhiteDoor":
                mat = context_door()
            if p.mat == "SpInk":
                mat = "Sash"
        else:
            light(mesh, owner, p)
            mat = "RetailGlass" if p.origin[2] < 15 else "RetailDark"
            if i in DISPLAYS.get(owner, {}):
                remove.update(p.indices)
        glazing.update(dict.fromkeys(p.indices, mat))
    if owner == 2317238:
        for i in LANCETS:
            a, b, _ = faces[i][1]
            width = math.dist(a, b)
            normal = ((b[1] - a[1]) / width, (a[0] - b[0]) / width)
            p = c.Panel("PdPane", (i, i + 1), a, normal, width, 1.79, (), 0.026)
            j = c.Joinery(mesh, p)
            for z in (0.57, 1.14, 1.71):
                j.box("Ivory", 0, width, z - 0.021, z + 0.021, 0.021)
            glazing[i] = glazing[i + 1] = "RetailDark"
    for i, (mat, tri, path) in enumerate(faces):
        # This C1 sliver becomes collinear at the installed float32 precision.
        if i in remove or (owner == 2317268 and i == 2426):
            continue
        finish = glazing.get(i, exterior(owner, mat, tri, path))
        if owner == 2317268 and 1215 <= i <= 1612 and mat == "HnMilk":
            finish = PORCELAIN
        c.add(mesh, finish, *tri)
    architecture(mesh, owner, faces)


def grid(j, mat, columns, rows):
    r, h = j.p.w / 2, j.p.h
    for k in range(columns + 1):
        x = -r + 0.018 + (2 * r - 0.036) * k / columns
        j.box(mat, x - 0.018, x + 0.018, 0, h, 0.064)
    for k in range(rows + 1):
        z = 0.018 + (h - 0.036) * k / rows
        j.box(mat, -r, r, z - 0.018, z + 0.018, 0.047)


def exterior(owner, mat, tri, path):
    if mat == "PdCopper":
        return path
    if owner == 2317255:
        if mat == "GeStone":
            return "WeatheredLime"
        if mat == "GeIvory":
            return "Whitewash"
    if mat == "GeSlate":
        return c.SLATE if pitched_roof(tri) else "Tar"
    if mat == "HnSlate":
        v = sum(c.street(pt)[1] for pt in tri) / 3
        if 192 < v < 201 and min(pt[2] for pt in tri) > 24.5:
            return "mist"
        if v >= 208 and min(pt[2] for pt in tri) > 15.55 and pitched_roof(tri):
            return WARM_ROOF if 215.35 <= v < 224.45 else c.SLATE
    if mat == "HnMarine":
        return "DeepPine"
    if mat == "HnLemon" and c.normal(tri)[2] > 0.01 and min(p[2] for p in tri) > 17:
        return "Tar"
    if mat == "SeBrick" and all(c.street(pt)[0] < -16.96 for pt in tri):
        return "Whitewash"
    return FINISH.get(mat, path)


def pitched_roof(tri):
    x, y, z = c.normal(tri)
    return 0 < z < 0.972 * math.hypot(x, y, z)


# C1 face number, finish, ornament (number = painted emblem), ink.
# Letters describe an illustrated trade, not an asserted modern business.
BOARDS = {
    2317271: (
        (491, "Sash", "PRINTS", "Ivory"),
        (694, "PortWine", 0, "Gold"),
        (919, "DeepPine", "TEA", "Ivory"),
        (1353, "Sash", 0, "Ivory"),
        (1530, "navy", "ARTS", "Ivory"),
        (1707, "PortWine", 3, "Gold"),
        (2759, "Sash", "PRINTS", "Ivory"),
        (4260, "DeepPine", 0, "Gold"),
        (4270, "Sash", 1, "Ivory"),
    ),
    2317268: (
        (63, "plum", "ARTS", "Ivory"),
        (163, "navy", 1, "Ivory"),
        (643, "Cardinal", "SPICE", "Ivory"),
        (1263, "DeepPine", "POETRY", "Gold"),
        (1670, "sage", 1, "Ivory"),
        (2107, "DeepPine", "TEA", "Ivory"),
        (2171, "Sash", 2, "Gold"),
        (2293, "navy", "PASTRY", "Ivory"),
    ),
    2317291: (
        (180, "Sash", 1, "Ivory"),
        (597, "navy", "OLIVE", "Ivory"),
        (781, "DeepPine", 0, "Gold"),
        (1272, "navy", 1, "Ivory"),
    ),
    2317249: ((46, "PortWine", 1, "Ivory"),),
}
CROWNS = {
    2317223: (461,),
    2317228: (49, 1529, 6728),
    2317255: (23, 233),
    2317271: (
        301,
        501,
        704,
        929,
        1186,
        1363,
        1540,
        1717,
        2769,
        2888,
        3201,
        3211,
        3572,
        3675,
        4375,
    ),
    2317268: (121, 195, 611, 651, 1076, 1335, 1710, 2139, 2235, 2325),
    2317291: (190, 831, 841, 957, 1282, 1354),
    2317249: (36, 164),
    2317256: (57, 393),
    2317296: (94, 96, 100),
}


def sign(mesh, p, finish, legend, ink):
    # Raised edge and small bevel return in front of existing painted panels.
    w, h = p.w, p.h
    j = c.Joinery(mesh, p)
    j.box(finish, -w / 2, w / 2, 0, h, 0.033)
    for z in (0.012, h - 0.024):
        j.box(ink, -w / 2 + 0.025, w / 2 - 0.025, z, z + 0.011, 0.04, 0.025)
    field = min(0.64, h * 0.93, w * 0.22)
    face = replace(p, h=field, origin=p.pt(0, (h - field) / 2, 0.03))
    if isinstance(legend, int):
        c.emblem(c.Joinery(mesh, face), finish, ink, legend)
    else:
        c.inscription(c.Joinery(mesh, face), legend, ink)


def molding(mesh, owner, i, p):
    j = c.Joinery(mesh, p)
    r, h = p.w / 2, p.h
    dark = owner == 2317228 and i != 6728 or owner == 2317268 and i in (121, 1335)
    finish = "Flashing" if dark else "Ivory"
    if dark:
        j.box(finish, -r, r, 0, h, 0.06)
    j.box(finish, -r - 0.012, r + 0.012, h * 0.62, h, 0.178)
    j.box("Zinc" if dark else "pale", -r - 0.032, r + 0.032, h, h + 0.054, 0.203)
    if (owner, i) in {(2317291, 190), (2317256, 393)}:
        return
    if owner in (2317228, 2317255) or i in (3675, 1717, 1540, 1335, 957, 461):
        count = round(p.w / (0.45 if dark else 0.56))
        for k in range(count):
            x = p.w * ((k + 0.5) / count - 0.5)
            j.box(finish, x - 0.064, x + 0.064, h * 0.09, h * 0.62, 0.129)


def stack(mesh, u, v, low, high, width=0.78):
    panel = c.Panel(
        "", (), c.xyz(u, v, low), c.xyz(1, 0, 0)[:2], width, high - low, (), 0
    )
    # Standalone boxes need a back face. Locate their origin behind the shaft.
    j = c.Joinery(mesh, replace(panel, origin=panel.pt(0, 0, -0.55)))
    h = high - low
    j.box(c.BRICK, -width / 2, width / 2, 0, h, 0.87, 0.23)
    j.box("InfillBrick", -width / 2 - 0.075, width / 2 + 0.075, h - 0.21, h, 0.94, 0.16)
    j.box("Mortar", -width / 2 - 0.102, width / 2 + 0.102, h, h + 0.078, 0.97, 0.13)
    for x in (-0.18, 0.18):
        j.box("Oxide", x - 0.098, x + 0.098, h + 0.078, h + 0.31, 0.651, 0.449)
        j.box("Sash", x - 0.075, x + 0.075, h + 0.30, h + 0.313, 0.625, 0.475)


def west_row(mesh, faces):
    # Paired brick stacks just below the ridge line at the party walls.
    for v, top in (
        (139.5, 25.98),
        (146.7, 25.62),
        (154, 24.95),
        (160.93, 25.39),
        (170.41, 25.08),
        (178.95, 25.23),
    ):
        stack(mesh, 15.42, v, 22.34, top, 0.93)
    stack(mesh, 47.63, 135.07, 20.2, 23.85)
    # Three tall arched windows align with three projecting parapet steps.
    p = c.plane(faces, 3685)
    j = c.Joinery(mesh, p)
    for x, rise in ((-4.90, 0.66), (0, 1.09), (4.90, 0.66)):
        for level, half in enumerate((1.87, 1.56, 1.19)):
            z = 0.28 + rise * level / 3
            j.box("cream", x - half, x + half, z, z + rise / 3 + 0.012, 0.196, 0.036)
        j.box("pale", x - 1.255, x + 1.255, 0.28 + rise, 0.365 + rise, 0.235, 0.015)
    # Continuous skirt ties the three steps into the top of the C1 wall.
    j.box("cream", -p.w / 2, p.w / 2, 0.13, 0.379, 0.159, -0.37)
    # Recessed display transoms, bronze rails above the two paired plate lights.
    for i in (3422, 3442):
        q = c.plane(faces, i)
        g = c.Joinery(mesh, q)
        g.box("Bronze", -q.w / 2 - 0.15, q.w / 2 + 0.15, q.h + 0.21, q.h + 0.41, 0.291)
    # Existing high panels on the middle bays support shallow canvas hoods.
    for i, finish, stripe in ((1483, "DeepPine", None), (1304, "navy", "Ivory")):
        q = c.plane(faces, i)
        c.canopy(
            mesh,
            replace(q, origin=q.pt(0, 0.32, 0)),
            q.w - 0.04,
            1.05,
            0.54,
            finish,
            stripe=stripe,
        )


def hanover_corner(mesh, faces):
    # Narrow ribbed skylight atop the broad flat roof.
    anchor = c.Panel("", (), c.xyz(15.2, 223.5, 27.46), c.xyz(1, 0, 0)[:2], 1, 1, (), 0)
    j = c.Joinery(mesh, anchor)
    j.box("Zinc", -1.06, 1.06, 0, 0.37, 0.2, 0.04)
    j.box("Zinc", -1.06, 1.06, 0, 0.37, 12, 0.19)
    j.box("RetailGlass", -0.97, 0.97, 0.37, 0.53, 11.93, 0.12)
    for k in range(16):
        d = 0.12 + 11.8 * k / 15
        j.box("Flashing", -1, 1, 0.52, 0.57, d + 0.025, d - 0.025)
    for i in (59, 1539):
        p = c.plane(faces, i)
        r = p.w / 2
        g = c.Joinery(mesh, p)
        g.box("Flashing", -r, r, -0.18, 0.16, 0.155)
        g.box("Zinc", -r - 0.02, r + 0.02, 0.16, 0.26, 0.246)
    for i in (1400, 3181):
        p = c.plane(faces, i)
        j = c.Joinery(mesh, p)
        j.box("pale", -p.w / 2, p.w / 2, 0.10, 0.24, 0.162)
        j.box("cream", -p.w / 2, p.w / 2, 0.24, 0.31, 0.206)


def coping(mesh, p, paint):
    """Cap the actual horizontal roof edge. Keep a projecting drip over the wall."""
    j = c.Joinery(mesh, p)
    r = p.w / 2
    j.box(paint, -r, r, p.h - 0.285, p.h - 0.08, 0.054)
    cap = c.Joinery(mesh, replace(p, origin=p.pt(0, 0, -0.15)))
    cap.box("Zinc", -r, r, p.h - 0.08, p.h + 0.058, 0.259, 0.139)


def dock(mesh, faces):
    """The 106 George dock doors are C1 cuts, with an existing raised apron."""
    south = c.plane(faces, 4)
    end = replace(c.plane(faces, 426), h=south.h)
    for wall in (south, end):
        coping(mesh, wall, "Limewash")
        j = c.Joinery(mesh, wall)
        # Narrow bonded pilasters on blind stretches, clear of the east doors.
        for x in (
            (-13.6, -6.8, 0, 6.8, 13.6, 20.4) if wall == south else (-2.2, 3.9, 10.1)
        ):
            j.box("Limewash", x - 0.2, x + 0.2, 0, wall.h - 0.29, 0.076)
            j.box("pale", x - 0.24, x + 0.24, wall.h - 0.41, wall.h - 0.286, 0.117)
    for p in panels("VGIN:2317291"):
        if p.indices[0] in (341, 351, 361):
            j = c.Joinery(mesh, p)
            r = p.w / 2
            j.box(
                "Zinc",
                -r - 0.16,
                r + 0.16,
                p.h + 0.052,
                p.h + 0.181,
                p.depth + 0.061,
                p.depth - 0.06,
            )
            j.box(
                "Flashing",
                -r - 0.18,
                r + 0.18,
                p.h + 0.18,
                p.h + 0.233,
                p.depth + 0.148,
                p.depth - 0.08,
            )
    # Metal nosing follows the existing long front of the platform.
    edge = c.plane(faces, 403)
    _, a, b = faces[402][1]
    top = a[2] - edge.origin[2]
    # The lower foundation continues beyond the top landing under the steps.
    left = -edge.w / 2
    c.Joinery(mesh, edge).box(
        "Flashing", left, left + math.dist(a, b), top - 0.11, top, 0.028
    )


def architecture(mesh, owner, faces):
    if owner == 2317238:
        # Pointed surround, fitted to the shoulders of the existing portal.
        p = panels("VGIN:2317238")[0]
        j = c.Joinery(mesh, p)
        for side in (-1, 1):
            x = side * (p.w / 2 + 0.174)
            j.box(
                "Whitewash",
                x - 0.127,
                x + 0.127,
                -0.13,
                p.h,
                p.depth + 0.108,
                p.depth - 0.04,
            )
            j.box(
                "pale", x - 0.18, x + 0.18, -0.14, 0.23, p.depth + 0.17, p.depth - 0.035
            )
            j.box(
                "pale",
                x - 0.163,
                x + 0.163,
                p.h - 0.09,
                p.h + 0.06,
                p.depth + 0.169,
                p.depth - 0.04,
            )
            j.bar("pale", x, p.h, 0, p.arch[1][1] + 0.17, 0.17, p.depth + 0.13)
        # Narrow blades inside the tower's eight existing black louver panels.
        vents = [("EaPane" if m == "PdLouver" else "", t, path) for m, t, path in faces]
        for vent in c.panels(vents):
            if vent.h > 3.0:
                j = c.Joinery(mesh, vent)
                for k in range(1, 15):
                    z = k * vent.h / 15
                    j.box("Zinc", -vent.w / 2, vent.w / 2, z - 0.024, z + 0.024, 0.074)
    for i in CROWNS.get(owner, ()):
        molding(mesh, owner, i, c.plane(faces, i))
    for i, finish, legend, ink in BOARDS.get(owner, ()):
        sign(mesh, c.plane(faces, i), finish, legend, ink)
    if owner == 2317271:
        west_row(mesh, faces)
    elif owner == 2317228:
        hanover_corner(mesh, faces)
    elif owner == 2317291:
        dock(mesh, faces)
    elif owner == 2317268:
        for i in (1207, *range(3732, 3740, 2), *range(3742, 3778, 2)):
            wall = c.plane(faces, i)
            coping(mesh, wall, "InfillBrick" if i != 1207 else "Limewash")
            if i in (3744, 3768):
                j = c.Joinery(mesh, wall)
                n = round(wall.w / 6)
                for k in range(1, n):
                    x = wall.w * (k / n - 0.5)
                    j.box(c.BRICK, x - 0.19, x + 0.19, 0, wall.h - 0.287, 0.102)
    elif owner == 2317223:
        coping(mesh, c.plane(faces, 1510), "InfillBrick")
