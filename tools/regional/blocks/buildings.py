"""Transient detailing of the already-authored William Pilot exteriors.

The original actors provide collision. Use the same clockwise Unreal winding
as the installed source, preserving the individual object origins in C1.
"""

import hashlib
import itertools
import json
import math
import struct
from collections import defaultdict
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "Saved/phase4c/c1/blender/publish/current.json"
INDEX = ROOT / "tools/phase4b/streaming/source/batches.json"
HIDE = tuple(
    "SM_Keep_C1_building_" + k for k in ("block_40", "block_50", "provisional_block_0")
)
# Independent of both regenerated files. Recheck face assignments before repinning.
C1_REVIEWED = "8b47015f481761cc5ecde608cf86a42e103380cda6242d9a7ed471063ac95981"
BLOCKS = {
    "A": (2317343, 2317352, 2317360, 2317368, 2317384, 2317402, 2317388),
    "B": (2317372, 2317383, 2317395, 2317424),
    "C": (2317349, 2317350),
}
TARGETS = {f"VGIN:{k}": block for block, ids in BLOCKS.items() for k in ids}
DEFAULT = ((0.0, 0.0), (1.0, 0.0), (0.0, 1.0))
PIGMENT = ((0.0, 0.0, 0.0),) * 3
LIB = "/Game/MarketSquare/Exteriors_3L1/MI_3L_"
BRICK = "/Game/Fredericksburg/Library/Masonry/CarolineBrick/M_BrickField"
SLATE = "/Game/Fredericksburg/Buildings/OldTownHall/M_OTH_SlateField"
GLASS = {
    "WmGlass",
    "VtGlass",
    "RvGlass",
    "RvBay",
    "EaPane",
    "EaSide",
    "EaBikeGlass",
    "ReGlass",
    "ReTintInset",
    "PdPane",
    "NcGlass",
}
DOORS = {
    "WmDoor",
    "VtDoor",
    "VtDoorRed",
    "EaDoor",
    "EaBikeDoor",
    "EaExit",
    "ReGlassDoor",
    "PdDoor",
    "NcDoor",
    "RvOcean",
    "RvApricot",
    "RvSteel",
    "RvBlue",
    "RvJet",
}


def sub(a, b):
    return a[0] - b[0], a[1] - b[1], a[2] - b[2]


def cross(a, b):
    i, j, k = a
    x, y, z = b
    return j * z - k * y, k * x - i * z, i * y - j * x


def normal(tri):
    a, b, c = tri[:3]
    return cross(sub(b, a), sub(c, a))


def ue(p):
    x, y, z = p
    return x * 100, -y * 100, z * 100


def street(p):
    x, y, z = p
    return (-2 * x - y) / math.sqrt(5), (x - 2 * y) / math.sqrt(5), z


def verify_rows(rows):
    fields = ("ids", "pivot", "materials", "triangles", "digest")
    selected = [(name, *(rows[name][field] for field in fields)) for name in HIDE]
    payload = json.dumps(selected, separators=(",", ":")).encode()
    if hashlib.sha256(payload).hexdigest() != C1_REVIEWED:
        raise ValueError(
            "C1 changed. Review building face assignments before repinning."
        )


@lru_cache(maxsize=1)
def sources():
    """Reproduce the installed binary hash, including all incidental neighbors."""
    rows = json.loads(INDEX.read_bytes())["rows"]
    verify_rows(rows)
    raw = json.loads(SOURCE.read_bytes())
    out = {}
    for name in HIDE:
        row = rows[name]
        xyz, slots = bytearray(), bytearray()
        names = {
            path.split("/")[-1].split(".")[0].rsplit("_", 1)[0][6:]: i
            for i, path in enumerate(row["materials"])
        }
        for m in raw["meshes"]:
            if "building" not in m["name"]:
                continue
            for obj in m["objects"]:
                key = obj["id"]
                if key not in row["ids"]:
                    continue
                if key in out:
                    raise ValueError(f"Duplicate C1 owner {key}")
                faces = []
                for i in range(obj["start"], obj["start"] + obj["count"]):
                    mat = m["materials"][m["slots"][i]].removeprefix("M_WP_")
                    slot = names[mat]
                    tri = tuple(tuple(m["vertices"][j]) for j in m["faces"][i])
                    coords = struct.pack("<9f", *(k for p in tri for k in ue(p)))
                    xyz.extend(coords)
                    slots.extend(struct.pack("<i", slot))
                    faces.append((mat, tri, row["materials"][slot].split(".")[0]))
                out[key] = name, faces
        n = len(slots) // 4
        payload = xyz + struct.pack("<6f", 0, 0, 1, 0, 0, 1) * n + slots
        if (
            row["pivot"] != [0, 0, -1000]
            or n != row["triangles"]
            or hashlib.sha256(payload).hexdigest() != row["digest"]
            or [k for k in out if out[k][0] == name] != row["ids"]
        ):
            raise ValueError(f"Changed C1 grouping, geometry or materials for {name}")
    if TARGETS.keys() - out.keys():
        raise ValueError("Missing retained owner")
    return out


@dataclass
class Panel:
    mat: str
    indices: tuple
    origin: tuple
    n: tuple
    w: float
    h: float
    arch: tuple
    depth: float

    def pt(self, s, z, d):
        """s from center, z from the bottom and d toward the street in metres."""
        nx, ny = self.n
        x, y, b = self.origin
        return x - s * ny + d * nx, y + s * nx + d * ny, b + z


def panels(faces):
    """Walk connected, coplanar glass and door caps, including arched heads."""
    edge = defaultdict(list)
    for i, (_, tri, _) in enumerate(faces):
        for a, b in zip(tri, tri[1:] + tri[:1]):
            edge[a, b].append(i)
    seen = set()
    for i, (mat, tri, _) in enumerate(faces):
        if i in seen or mat not in GLASS | DOORS:
            continue
        n = normal(tri)
        if abs(n[2]) > 0.005 * math.hypot(*n) or math.hypot(*n) < 1e-8:
            continue
        ax, ay = (x / math.hypot(*n[:2]) for x in n[:2])

        def depth(p, anchor=tri[0], dx=ax, dy=ay):
            return (p[0] - anchor[0]) * dx + (p[1] - anchor[1]) * dy

        ring, plane, ids = set(), set(), [i]
        seen.add(i)
        for j in ids:
            q = faces[j][1]
            plane.update(q)
            for a, b in zip(q, q[1:] + q[:1]):
                for k in edge[b, a]:
                    if k in seen:
                        continue
                    name, adj, _ = faces[k]
                    if name == mat and all(abs(depth(p)) < 0.001 for p in adj):
                        seen.add(k)
                        ids.append(k)
                    else:
                        ring.update(adj)
        us = sorted(
            ((p[1] - tri[0][1]) * ax - (p[0] - tri[0][0]) * ay, p[2]) for p in plane
        )
        mid = 0.5 * (us[0][0] + us[-1][0])
        bottom = max(
            min(z for s, z in us if abs(s - u) < 0.002) for u in (us[0][0], us[-1][0])
        )
        width = us[-1][0] - us[0][0]
        left, right = (
            max(z for s, z in us if abs(s - u) < 0.002) for u in (us[0][0], us[-1][0])
        )
        h = min(left, right) - bottom
        if width < 0.22 or h < 0.12 or abs(left - right) > 0.014:
            continue
        if bottom - min(z for _, z in us) > 0.3:
            continue
        arch = tuple((s - mid, z - bottom) for s, z in us if z - bottom > h - 0.002)
        center = tri[0][0] - ay * mid, tri[0][1] + ax * mid, bottom
        if mat in DOORS and (h < 1.7 or h > 4 or width > 3.4):
            continue
        neighbors = {
            r
            for p in ring - plane
            for q in plane
            for j in edge.get((p, q), []) + edge.get((q, p), [])
            for r in faces[j][1]
        }
        surround = {
            r
            for p in neighbors
            for q in neighbors
            for j in edge.get((p, q), [])
            for r in faces[j][1]
        }
        reveal = max(
            (depth(p) for p in surround | ring if 0.005 < depth(p) < 1.45), default=0.0
        )
        if mat == "RvJet" and not (0.93 < width < 0.98 and reveal > 0.32):
            continue
        yield Panel(mat, tuple(ids), center, (ax, ay), width, h, arch, reveal)


def entrances():
    for key, (batch, faces) in sources().items():
        if key in TARGETS:
            for p in panels(faces):
                if p.mat in DOORS:
                    yield key, p


def placements():
    result = []
    for key, (batch, _) in sources().items():
        target = TARGETS.get(key)
        result.append(
            {
                "id": "Building_" + key[5:],
                "mesh": "BlockBuilding_" + key[5:],
                "xyz_cm": [0, 0, -1000],
                "rotation": [0, 0, 0],
                "scale": [1, 1, 1],
                "role": "exterior" if target else "retained",
                "evidence": f"{key} in {batch}, "
                + (f"block {target}" if target else "unchanged"),
            }
        )
    return result


# Per-finish overrides for authored Context swatches. Retain the installed
# material wherever the shared palette cannot describe the existing color.
WALLS = {
    **dict.fromkeys(
        (
            "WmBrick",
            "EaBrick",
            "NcBrick",
            "VtBrick",
            "ReBrickHouse",
            "RvBrick",
            "RvPatina",
            "EaShop",
        ),
        BRICK,
    ),
    "EaWarm": "RoseInfill",
    "EaRose": "RoseInfill",
    "EaWash": "Rosewash",
    "NcRose": "RoseInfill",
    "WmRose": "RoseInfill",
    "RvBrick2": "InfillBrick",
    "WmSand": "Limewash",
    "NcSand": "Limewash",
    "VtMilk": "Whitewash",
    "VtStone": "pale",
    "EaStone": "pale",
    "NcStone": "pale",
    "WmStone": "pale",
    "EaDark": "Sash",
    "EaBlack": "Sash",
    "VtDark": "Sash",
    "NcDark": "Sash",
    "WmDark": "Sash",
    "RvJet": "Sash",
    "RvIvory": "Ivory",
    "EaCream": "Ivory",
    "WmIvory": "Ivory",
    "NcIvory": "Ivory",
    "VtIvory": "Ivory",
    "ReIvory": "Ivory",
    "RvCrown": "InfillBrick",
    "RvLead": "redroof",
    "VtRoof": "Tar",
    "PdRoof": SLATE,
    "EaRoof": "Tar",
    "RvHip": SLATE,
    "ReSill": "pale",
    "RvBlock": "Whitewash",
    "RvChalk": "Ivory",
    "PdTrim": "Ivory",
    "PdCream": "Ivory",
    "ReGraphite": "Sash",
}
WASH = {
    "Limewash",
    "RoseInfill",
    "Rosewash",
    "Whitewash",
    "InfillBrick",
    "CoalBrick",
    "CarolineWash",
    BRICK,
}


def finish(key, mat, tri, original):
    x, y, z = street(tuple(sum(axis) / 3 for axis in zip(*tri)))
    a, b, c = normal(tri)
    up = c / math.hypot(a, b, c) if a or b or c else 0.0
    if key == "VGIN:2317395" and mat == "ReBrickHouse":
        return "Limewash"
    if key == "VGIN:2317424":
        if max(p[2] for p in tri) > 25.9 and y < -91:
            return "redroof"
        if mat == "NcRose" and y < -98.3:
            return BRICK
        if mat == "NcRose" and x < -30 and -98 < y < -40 and abs(up) < 0.1:
            return "Whitewash" if y < -71 or y > -55 else "cream"
        if mat == "NcBrick" and up > 0.6 and -62 < y < -53 and z > 19:
            return "mist"
        if (
            mat in ("NcBrick", "NcRose", "NcSand", "NcStone")
            and x > -23
            and abs(up) < 0.1
        ):
            for end, material in (
                (-98.3, BRICK),
                (-91, "Whitewash"),
                (-82, "navy"),
                (-75, "Whitewash"),
                (-68, "CarolineWash"),
                (-61, "cream"),
                (-54, "Whitewash" if z > 16 else "navy"),
                (-47.2, "cream"),
                (-40.1, "InfillBrick"),
                (0, "Limewash"),
            ):
                if y < end:
                    return material
    if key == "VGIN:2317350":
        if mat == "EaWarm" and x < -70:
            return "Whitewash"
        if 98 < y < 105.85 and mat == "EaSlate" and z > 19:
            return "sage"
        if mat == "EaRoof" and x < -25 and up > 0.85 and z > 17.5:
            return "pale"
        if (
            mat in ("EaBrick", "EaWarm", "EaWash", "EaShop", "EaStone")
            and x > -20
            and abs(up) < 0.1
        ):
            if 26.45 < y < 35.38 and mat == "EaWarm":
                return "sage"
            if 35.38 < y < 42.95 and mat == "EaWarm":
                return BRICK
            if 61.5 < y < 76 and z > 19.52:
                return "Whitewash"
            if 76 < y < 82 and mat == "EaBrick":
                return "Whitewash"
            if 98 < y < 105.85 and z < 15.2 and mat == "EaBrick":
                return "navy"
    if key == "VGIN:2317343":
        if mat == "WmBlue" and x > 89 and -38 < y < -24:
            return "redroof"
        if mat == "WmBrick" and -12 < y < 0 and 64 < x < 74:
            return "Whitewash"
    if key == "VGIN:2317360":
        if mat == "WmViolet" and x < 56:
            return "CarolineWash"
        if mat == "WmSlate" and 39 < x < 46.5 and up > 0.5:
            return "mist"
        if mat == "WmSand" and x < 18:
            return "CarolineWash"
    if mat in {"WmSlate", "VtSlate", "NcSlate", "EaSlate", "RvSlate", "ReSlate"}:
        return SLATE if 0.2 < up < 0.994 else ("Tar" if up > 0.994 else "Flashing")
    if mat in GLASS:
        return "RetailDark"
    return WALLS.get(mat, original)


def finishes(key, faces):
    """Choose one finish across a triangulated panel.

    A store's paint can stop on a vertical division or a horizontal belt.
    The oblique edges of a tessellated quad cannot represent a paint break.
    """
    colors = [finish(key, *face) for face in faces]
    linked = defaultdict(set)
    borders = {}
    normals = [normal(t) for _, t, _ in faces]
    areas = [math.hypot(*n) for n in normals]
    for i, (mat, tri, _) in enumerate(faces):
        if areas[i] < 1.0e-8:
            continue
        for a, b in zip(tri, tri[1:] + tri[:1]):
            j = borders.get((b, a))
            borders[a, b] = i
            if j is None or mat != faces[j][0]:
                continue
            if math.hypot(*cross(normals[i], normals[j])) > 0.001 * areas[i] * areas[j]:
                continue
            horizontal = abs(normals[i][2]) > 0.99 * areas[i]
            if not horizontal and (
                abs(a[2] - b[2]) < 0.001 or math.dist(a[:2], b[:2]) < 0.001
            ):
                continue
            linked[i].add(j)
            linked[j].add(i)
    seen = set()
    for i in linked:
        if i in seen:
            continue
        ids = [i]
        seen.add(i)
        weights = defaultdict(float)
        for j in ids:
            weights[colors[j]] += areas[j]
            for k in sorted(linked[j] - seen):
                seen.add(k)
                ids.append(k)
        choice = max(weights, key=weights.get)
        for j in ids:
            colors[j] = choice
    return colors


def add(mesh, mat, *points):
    """World-aligned masonry courses. Use a fixed texture origin per plane."""
    path = mat if mat.startswith("/") else LIB + mat
    size = (
        (2.532, 2.448)
        if mat in WASH
        else ((2.88, 2.88) if mat == SLATE else (1.6, 1.6))
    )
    a, b, c = normal(points)
    if abs(c) > 0.999 * math.hypot(a, b, c) or not (a or b):
        tex = tuple((x / size[0], -y / size[1]) for x, y, z in points)
    else:
        length = math.hypot(a, b)
        tex = tuple(
            ((a * y - b * x) / (length * size[0]), -z / size[1]) for x, y, z in points
        )
    pos = tuple(ue(q) for q in points)
    mesh[path].append((pos[:3], tex[:3], PIGMENT))
    if len(points) == 4:
        mesh[path].append(((pos[0], pos[2], pos[3]), (tex[0], tex[2], tex[3]), PIGMENT))


class Joinery:
    """Local cutters in C1 have already produced the head, jambs and sill.
    Set every new opaque section onto the back face within that opening.
    """

    def __init__(self, mesh, panel):
        self.mesh, self.p = mesh, panel

    def strip(self, mat, path, d, back=-0.005):
        front = [self.p.pt(s, z, d) for s, z in path]
        rear = [self.p.pt(s, z, back) for s, z in path]
        add(self.mesh, mat, *front)
        for i in range(len(path)):
            add(self.mesh, mat, rear[i - 1], rear[i], front[i], front[i - 1])
        if back > 0:
            add(self.mesh, mat, *reversed(rear))

    def box(self, mat, a, b, z, t, d, back=-0.005):
        if not (a < b and z < t and d > back):
            raise ValueError((self.p, a, b, z, t, d, back))
        self.strip(mat, ((a, z), (b, z), (b, t), (a, t)), d, back)

    def bar(self, mat, x, z, u, v, w, d):
        s = w * 0.5 / math.hypot(u - x, v - z)
        dx, dz = s * (v - z), s * (x - u)
        self.strip(
            mat,
            ((x + dx, z + dz), (u + dx, v + dz), (u - dx, v - dz), (x - dx, z - dz)),
            d,
        )

    def window(self, key):
        p = self.p
        x, y, z = street(p.origin)
        r, H = p.w / 2, p.h
        if H < 0.21 or r < 0.145:
            return
        high = H > 3 or len(p.arch) > 3
        shop = (
            p.w >= 1.55 and H > 1.4 and z < 18 and not high
        ) or p.mat == "EaBikeGlass"
        chapel = key == "VGIN:2317388" and x > 40 and high
        theatre = key == "VGIN:2317388" and x < 25
        casing = "Sash" if shop or theatre or chapel else "Ivory"
        if key == "VGIN:2317402":
            casing = "Ivory"
        rim = min(0.044, p.w * 0.065, H * 0.1)
        projection = min(0.052, p.depth * 0.68)
        for a in (-r, r - rim):
            self.box(casing, a, a + rim, 0, H, projection)
        self.box(casing, -r + rim, r - rim, 0, rim, projection * 0.91)
        if len(p.arch) > 2:
            for a, b in zip(p.arch, p.arch[1:]):
                self.bar(casing, *a, *b, rim, projection)
            if H > 0.45:
                for s, t in p.arch[1:-1]:
                    self.bar(casing, 0, H, s, t, 0.027, projection * 0.75)
        self.box(casing, -r + rim, r - rim, H - rim, H, projection * 0.91)
        if H < 0.36:
            return
        if shop:
            cols = max(1, round(p.w / 1.32))
            levels = [H - 0.435] if H > 1.78 else []
        elif high:
            cols = max(2, round(p.w / 0.51))
            levels = [H * i / 4 for i in (1, 2, 3)] if H > 3 else [H * 0.5]
        else:
            cols = max(1, round(p.w / (0.32 if key == "VGIN:2317402" else 0.51)))
            levels = (
                ([H * 0.25, H * 0.5, H * 0.75] if H > 1.15 else [H * 0.5])
                if H > 0.57
                else []
            )
        for i in range(1, cols):
            s = p.w * i / cols - r
            half = 0.031 if shop else (0.023 if chapel or high else 0.012)
            self.box(
                casing,
                s - half,
                s + half,
                rim,
                H - rim,
                projection * (0.85 if shop else 0.58),
            )
        for i, h in enumerate(levels):
            half = 0.033 if shop else (0.029 if i == 1 else 0.012)
            self.box(casing, -r + rim, r - rim, h - half, h + half, projection * 0.71)
        if H > 1.22 and not shop and p.depth > 0.07:
            self.box("pale", -r - 0.065, r + 0.065, -0.067, -0.006, p.depth + 0.055)
        if key == "VGIN:2317424" and -68 < y < -61 and 16 < z < 19 and x > -11:
            for side in (-1, 1):
                mid = side * (r + 0.276)
                self.box(
                    "navy",
                    mid - 0.189,
                    mid + 0.189,
                    -0.05,
                    H + 0.05,
                    p.depth + 0.048,
                    p.depth - 0.02,
                )
                for i in range(11):
                    top = H * (i + 0.8) / 11
                    self.box(
                        "steel",
                        mid - 0.149,
                        mid + 0.149,
                        top - 0.025,
                        top,
                        p.depth + 0.056,
                        p.depth + 0.047,
                    )
        if key == "VGIN:2317350" and 82 < y < 98 and x > -12 and z > 15:
            self.box(
                "Ivory", -r - 0.153, r + 0.153, H + 0.035, H + 0.265, p.depth + 0.103
            )
            self.box(
                "Ivory", -r - 0.201, r + 0.201, H + 0.265, H + 0.325, p.depth + 0.155
            )
        if chapel:
            for i in range(cols):
                s = p.w * (i + 0.5) / cols - r
                for h in (0.375 * H, 0.625 * H):
                    self.bar("Gold", s - 0.07, h, s, h + 0.118, 0.016, 0.021)
                    self.bar("Gold", s, h + 0.118, s + 0.07, h, 0.016, 0.021)
                    self.bar("Gold", s + 0.07, h, s, h - 0.118, 0.016, 0.021)
                    self.bar("Gold", s, h - 0.118, s - 0.07, h, 0.016, 0.021)

    def door(self, key):
        p = self.p
        r, H = p.w * 0.5, p.h
        x, _y, _z = street(p.origin)
        panelling = (
            key in ("VGIN:2317352", "VGIN:2317402")
            or p.mat in {"VtDoorRed", "EaExit"}
            or x > 75
        )
        trim = {
            "VtDoorRed": "Cardinal",
            "EaExit": "Cardinal",
            "RvOcean": "navy",
            "PdDoor": "Mahogany",
            "RvApricot": "DeliOchre",
            "RvSteel": "steel",
        }.get(p.mat, "Mahogany" if panelling else "Sash")
        if key == "VGIN:2317402":
            trim = "DeepPine"
        if key == "VGIN:2317388" and x < 20:
            trim = "Bronze"
        leaves = max(1, round(p.w / 0.97))
        head = min(H, 2.28) if H > 2.48 else H
        if H > head:
            self.box(trim, -r, r, head, head + 0.075, 0.054)
            self.box(trim, -r, r, H - 0.05, H, 0.047)
            for j in range(leaves + 1):
                s = (p.w - 0.048) * j / leaves - r + 0.024
                self.box(trim, s - 0.024, s + 0.024, head + 0.075, H - 0.05, 0.044)
        if len(p.arch) > 2:
            for a, b in zip(p.arch, p.arch[1:]):
                self.bar(trim, *a, *b, 0.047, 0.05)
            for s, t in p.arch[1:-1]:
                self.bar(trim, 0, H, s, t, 0.025, 0.029)
        for i in range(leaves):
            a, b = p.w * i / leaves - r, p.w * (i + 1) / leaves - r
            w = min((b - a) * 0.1, 0.082)
            for s in (a, b - w):
                self.box(trim, s, s + w, 0, head, 0.061)
            self.box(trim, a + w, b - w, head - 0.114, head, 0.054)
            kick = 0.49 if p.w < 1.52 else 0.28
            self.box(trim, a + w, b - w, 0, kick, 0.05)
            self.box("Bronze", a + w + 0.02, b - w - 0.02, 0.019, 0.121, 0.057, 0.049)
            if panelling:
                for j in range(2):
                    for lo, hi in ((0.2, 0.86), (1.06, head - 0.22)):
                        mid = a + (b - a) * (0.25 + j * 0.5)
                        t = (b - a) * 0.143
                        self.box(trim, mid - t, mid + t, lo, hi, 0.073)
                self.box(trim, a + w, b - w, 0.92, 1.01, 0.051)
            else:
                self.box(trim, a + w, b - w, kick + 0.012, kick + 0.046, 0.042)
                if key == "VGIN:2317388":
                    self.box(trim, a + w, b - w, 0.91, 0.95, 0.049)
            s = a + w * 0.51 if i % 2 else b - w * 0.51
            self.box("Gold", s - 0.019, s + 0.019, 0.86, 1.19, 0.109, 0.088)
            for h in (0.88, 1.17):
                self.box(
                    "Gold", s - 0.015, s + 0.015, h - 0.015, h + 0.015, 0.089, 0.057
                )


def detail(key, faces, *, fittings=None, showcases=None):
    """Optionally separate fine detail and showcase interiors from solid shells.

    The transient trial keeps all three in one mesh. Permanent installations
    close display fronts with their original C1 glass planes for collision.
    """
    mesh = defaultdict(list)
    trim_mesh = mesh if fittings is None else fittings
    cases_mesh = mesh if showcases is None else showcases
    ps = list(panels(faces))
    paints = finishes(key, faces)
    glazing = {}
    number = int(key[5:])
    selected = DISPLAYS.get(number, {})
    cases = set()
    for p in ps:
        if p.indices[0] in selected:
            cases.update(p.indices)
            display(
                cases_mesh, p, selected[p.indices[0]], p.indices[0] in OPEN.get(number, set()),
                fittings=trim_mesh,
            )
            continue
        x, _y, z = street(p.origin)
        if p.mat in DOORS:
            opaque = (
                key in ("VGIN:2317352", "VGIN:2317402")
                or p.mat in ("VtDoorRed", "EaExit")
                or x > 75
            )
            mat = "Mahogany" if opaque else "RetailDark"
        else:
            mat = (
                "RetailLight"
                if z < 15 and p.w > 1.55
                else "RetailGlass"
                if z < 16
                else "RetailDark"
            )
        glazing.update(dict.fromkeys(p.indices, mat))
    for i, (mat, t, path) in enumerate(faces):
        if i in cases or math.hypot(*normal(t)) < 1.0e-10:
            continue
        if key == "VGIN:2317350":
            if i in (1046, 1047, 1048, 3489, 3490):
                continue
            if i in REAR or i - 1 in REAR:
                continue
            if i in (1735, 1736, 1745, 1746):
                glazing[i] = "RetailDark"
        add(mesh, glazing.get(i) or paints[i], *t)
    for p in ps:
        frame = Joinery(trim_mesh, p)
        if p.mat in DOORS:
            frame.door(key)
        else:
            frame.window(key)
    if key == "VGIN:2317350":
        caroline_south(mesh, fittings=trim_mesh)
        for index in REAR:
            repanel(mesh, faces, index, fittings=trim_mesh)
    trim(trim_mesh, key, faces, structure=mesh)
    service_trim(mesh, number, faces)
    return dict(mesh)


@lru_cache(maxsize=1)
def geometry():
    result = {}
    for key, (batch, faces) in sources().items():
        if key in TARGETS:
            mesh = detail(key, faces)
        else:
            mesh = defaultdict(list)
            for _, tri, path in faces:
                coords = struct.unpack(
                    "<9f", struct.pack("<9f", *(v for p in tri for v in ue(p)))
                )
                mesh[path].append(
                    ((coords[:3], coords[3:6], coords[6:]), DEFAULT, PIGMENT)
                )
        result["BlockBuilding_" + key[5:]] = dict(mesh)
    return result


# Small edits to selected faces of the frozen transfer only. All coordinates
# in this section are the William/Caroline u,v street frame and NAVD88 metres.
def xyz(u, v, z):
    return (-2 * u + v) / math.sqrt(5), (-u - 2 * v) / math.sqrt(5), z


def east(u, v, z, w=1, h=1, depth=0.16, arch=()):
    return Panel("EaPane", (), xyz(u, v, z), xyz(1, 0, 0)[:2], w, h, arch, depth)


def upper_row(
    mesh, u, left, right, bays, base, top, width, sill, head, paint, arch=0.0,
    *, fittings=None,
):
    """A contiguous perforated wall, returned to every glass edge.

    The low and high limits can have different lengths and slopes. Factor
    interpolated band ends back into the adjacent triangles of the source.
    """

    def band(x0, x1, z0, z1, h0, h1):
        add(mesh, paint, xyz(u, x0, z0), xyz(u, x1, z1), xyz(u, x1, h1), xyz(u, x0, h0))

    def cap(x):
        return top[0] + (top[1] - top[0]) * (x - left[1]) / (right[1] - left[1])

    a, b = left
    for center in bays:
        l, r = center - width / 2, center + width / 2
        # Narrow piers stop at the vertical jamb lines.
        add(
            mesh,
            paint,
            xyz(u, a, base),
            xyz(u, l, base),
            xyz(u, l, cap(l)),
            xyz(u, b, cap(b)),
        )
        band(l, r, base, base, sill, sill)
        n = 12 if arch else 1
        crown = [
            (
                center + width * 0.5 * math.cos(math.pi * i / n),
                head + arch * math.sin(math.pi * i / n),
            )
            for i in range(n + 1)
        ]
        for (x1, t1), (x0, t0) in itertools.pairwise(crown):
            band(x0, x1, t0, t1, cap(x0), cap(x1))
        ring = [(l, sill), (r, sill), *crown]
        back = u - 0.21
        for i, (x, z) in enumerate(ring):
            prev = ring[i - 1]
            add(
                mesh,
                "Ivory",
                xyz(u, *prev),
                xyz(u, x, z),
                xyz(back, x, z),
                xyz(back, *prev),
            )
        for i in range(1, len(ring) - 1):
            add(
                mesh,
                "RetailDark",
                xyz(back, *ring[0]),
                xyz(back, *ring[i]),
                xyz(back, *ring[i + 1]),
            )
        p = east(
            back,
            center,
            sill,
            width,
            head - sill,
            0.21,
            tuple((x - center, z - sill) for x, z in reversed(crown)),
        )
        frame = Joinery(mesh if fittings is None else fittings, p)
        frame.window("VGIN:2317350")
        if arch:
            for side in (-1, 1):
                s = side * (width / 2 - 0.012)
                frame.box("Ivory", s - 0.07, s + 0.07, -0.05, head - sill, 0.255)
            for first, last in zip(p.arch, p.arch[1:]):
                frame.bar("Ivory", *first, *last, 0.147, 0.252)
        a = b = r
    add(
        mesh,
        paint,
        xyz(u, a, base),
        xyz(u, right[0], base),
        xyz(u, right[1], top[1]),
        xyz(u, b, cap(b)),
    )


def canopy(mesh, p, width, reach, fall, mat, *, curve=False, stripe=None):
    """Closed sloping canvas, optional bowed profile and short valance."""
    size = 12 if curve else 1
    q = p.pt

    def profile(i):
        t = i / size
        return (
            (math.sin(t * math.pi / 2) * reach, fall * (math.cos(t * math.pi / 2) - 1))
            if curve
            else (t * reach, -fall * t)
        )

    r = width / 2
    count = round(width / 0.18) if stripe else 1
    for i in range(size):
        d, z = profile(i)
        D, Z = profile(i + 1)
        for j in range(count):
            a, b = -r + width * j / count, -r + width * (j + 1) / count
            m = stripe if j % 2 else mat
            add(mesh, m, q(a, Z, D), q(b, Z, D), q(b, z, d), q(a, z, d))
            add(
                mesh,
                m,
                q(a, z - 0.032, d),
                q(b, z - 0.032, d),
                q(b, Z - 0.032, D),
                q(a, Z - 0.032, D),
            )
        for s, sign in ((-r, -1), (r, 1)):
            shape = [q(s, z, d), q(s, Z, D), q(s, Z - 0.032, D), q(s, z - 0.032, d)]
            add(mesh, mat, *shape[::sign])
    J = Joinery(mesh, p)
    J.box(mat, -r, r, -fall - 0.163, -fall, reach + 0.012, reach - 0.035)
    J.box("Ivory", -r, r, -fall - 0.14, -fall - 0.12, reach + 0.018, reach + 0.011)
    for i in range(math.ceil(width / 2.6) + 1):
        s = (width - 0.15) * (i / math.ceil(width / 2.6) - 0.5)
        J.box(
            "Bronze", s - 0.023, s + 0.023, -fall - 0.074, -fall - 0.036, reach - 0.03
        )


def caroline_south(mesh, *, fittings=None):
    # 2317350, 1046-1048. Irregular perimeter retained at both party walls.
    upper_row(
        mesh,
        -11.2,
        (26.662, 26.482),
        (35.172, 35.312),
        (28.15, 30.93, 33.71),
        15.94,
        (19.8, 20.05),
        1.22,
        16.56,
        18.53,
        "sage",
        0.61,
        fittings=fittings,
    )
    add(
        mesh,
        "sage",
        xyz(-11.2, 35.172, 15.94),
        xyz(-11.2, 35.374, 18.14),
        xyz(-11.2, 35.312, 20.05),
    )
    # 2317350, 3489-3490. Cream setback over the existing recessed cases.
    upper_row(
        mesh,
        -15.2,
        (61.5, 61.5),
        (72.4, 72.4),
        (63.7, 66.95, 70.2),
        19.60,
        (24.5, 24.5),
        1.36,
        20.64,
        22.96,
        "Whitewash",
        fittings=fittings,
    )
    J = Joinery(mesh, east(-11.48, 68.49, 19.6))
    for low, high in ((0.058, 0.128), (0.934, 1.004)):
        J.box("Sash", -6.66, 6.66, low, high, 0.062, -0.023)
    for j in range(73):
        a = -6.64 + j * 13.28 / 72
        size = 0.038 if j % 9 == 0 else 0.011
        J.box("Sash", a - size, a + size, -0.005, 0.995, 0.039)
    for center, w in ((65.18, 6.04), (72.015, 6.65)):
        p = east(-12.25, center, 16.22, w, 2.55, 1.05)
        Joinery(mesh if fittings is None else fittings, p).window("VGIN:2317350")
    canopy(mesh, east(-11.015, 30.92, 15.87), 8.2, 0.94, 0.72, "Sash", curve=True)
    canopy(mesh, east(-10.86, 79.0, 14.89), 5.61, 0.74, 0.53, "Sash")
    canopy(mesh, east(-11.07, 90, 15.13), 15.1, 0.85, 0.5, "Sash")
    # The black and green awning edges here already project from VGIN.
    # Continue the hem around the original George corner.
    for y, z, w, u in (
        (57.3, 14.9, 7.78, -10.49),
        (101.93, 14.81, 7.39, -10.74),
        (108.53, 14.12, 5.05, -10.51),
    ):
        J = Joinery(mesh, east(u, y, z))
        J.box("Ivory", -w / 2, w / 2, 0, 0.033, 0.015)


# Pinned to the front of authored pilaster, lintel or canopy pieces.
# New lettering is original, drawn with short strokes rather than a font.
CORNICES = {
    2317343: ((292, "Ivory"), (352, "Ivory"), (684, "pale")),
    2317350: (
        (160, "Ivory"),
        (1042, "Ivory"),
        (1152, "pale"),
        (1377, "pale"),
        (2280, "Ivory"),
        (2643, "Ivory"),
        (3140, "Ivory"),
    ),
    2317360: ((241, "Ivory"), (557, "Ivory"), (1255, "pale"), (1952, "Ivory")),
    2317424: (
        (101, "Ivory"),
        (1975, "Ivory"),
        (2189, "Ivory"),
        (3182, "Ivory"),
        (3199, "Ivory"),
        (3457, "Ivory"),
        (3758, "pale"),
        (3838, "Ivory"),
    ),
}
# The words refer to building names, an established use or an address.
# Empty copy means an ornamental panel only, without guessing a tenant.
BANDS = {
    2317343: ((49, "navy", "Gold", ""), (282, "DeepPine", "Gold", "")),
    2317350: (
        (62, "Ivory", "Sash", "925"),
        (539, "Sash", "Ivory", "BICYCLES"),
        (1123, "navy", "Ivory", ""),
        (1524, "Sash", "Gold", ""),
        (2593, "navy", "Ivory", ""),
        (3090, "DeepPine", "Ivory", ""),
    ),
    2317360: (
        (53, "Ivory", "Sash", ""),
        (191, "Ivory", "Sash", ""),
        (477, "Sash", "Gold", ""),
        (1165, "Sash", "Ivory", ""),
        (1650, "Sash", "Gold", ""),
        (1778, "navy", "Ivory", ""),
        (2323, "DeepPine", "Gold", ""),
    ),
    2317368: ((131, "Sash", "Ivory", ""),),
    2317372: ((256, "Ivory", "Sash", ""),),
    2317384: ((0, "PortWine", "Ivory", "VICTORIA"),),
    2317424: (
        (2399, "Sash", "Ivory", ""),
        (1935, "navy", "Ivory", ""),
        (3357, "navy", "Ivory", ""),
        (3688, "cream", "Bronze", ""),
        (4340, "pale", "Sash", "1001"),
        (4532, "pale", "Bronze", ""),
    ),
}
STROKES = {
    "P": "00 08 58 67 65 54 04",
    "N": "00 08 60 68",
    "V": "08 30 68",
    "I": "08 68/38 30/00 60",
    "C": "67 58 18 07 01 10 50 61",
    "T": "08 68/38 30",
    "O": "01 07 18 58 67 61 50 10 01",
    "R": "00 08 58 67 65 54 04/34 60",
    "A": "00 38 60/12 52",
    "B": "00 08 58 67 65 54 04/54 63 61 50 00",
    "Y": "08 34 68/34 30",
    "L": "08 00 60",
    "E": "68 08 00 60/04 54",
    "S": "67 58 18 07 05 14 54 63 61 50 10 01",
    "1": "16 38 30/10 50",
    "0": "01 07 18 58 67 61 50 10 01",
    "9": "01 10 50 61 67 58 18 07 05 14 54 65",
    "2": "07 18 58 67 65 00 60",
    "5": "68 08 04 54 63 61 50 10 01",
}


def plane(faces, index):
    _, (a, b, c), _ = faces[index]
    if b[2] == c[2]:
        a, b, c = b, c, a
    elif c[2] == a[2]:
        a, b, c = c, a, b
    w = math.dist(a, b)
    if abs(a[2] - b[2]) > 0.001 or c[2] <= a[2] or w < 2:
        raise ValueError(f"Cannot fit to source band {index}")
    return Panel(
        "",
        (),
        ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, a[2]),
        ((b[1] - a[1]) / w, (a[0] - b[0]) / w),
        w,
        c[2] - a[2],
        (),
        0.0,
    )


def inscription(j, text, mat):
    size = j.p.h * 0.59 / 8
    tracking = 13 if text == "VICTORIA" else 11
    start = -size * tracking * (len(text) - 1) / 2
    for i, letter in enumerate(text):
        for shape in STROKES[letter].split("/"):
            line = [
                (
                    start + (i * tracking + int(s) - 3) * size,
                    j.p.h * 0.205 + int(z) * size,
                )
                for s, z in shape.split()
            ]
            for a, b in itertools.pairwise(line):
                j.bar(mat, *a, *b, size * 0.95, 0.058)


def trim(mesh, key, faces, *, structure=None):
    structure = mesh if structure is None else structure
    k = int(key[5:])
    for index, mat in CORNICES.get(k, ()):
        p = plane(faces, index)
        j = Joinery(mesh, p)
        r = p.w / 2 - 0.036
        j.box(mat, -r, r, -0.061, 0.025, 0.157)
        j.box(mat, -r, r, p.h - 0.046, p.h + 0.022, 0.228)
        j.box("Flashing", -r - 0.012, r + 0.012, p.h + 0.022, p.h + 0.043, 0.239)
        count = round(p.w / 0.43)
        if p.h > 0.155:
            for i in range(count):
                x = (i + 0.5) * p.w / count - p.w / 2
                j.box(mat, x - 0.062, x + 0.062, 0.024, p.h - 0.046, 0.134)
    for index, base, gilt, text in BANDS.get(k, ()):
        p = plane(faces, index)
        j = Joinery(mesh, p)
        r, H = p.w / 2 - 0.018, p.h
        j.box(base, -r, r, 0.008, H - 0.008, 0.021)
        for h in (0.09 * H, 0.91 * H):
            j.box(gilt, -r + 0.08, r - 0.08, h - 0.008, h + 0.008, 0.027, 0.019)
        if text:
            inscription(j, text, gilt)
        else:
            emblem(j, base, gilt, index)
        if k == 2317384:
            for side in (-1, 1):
                for n in range(3):
                    mid = side * (r * 0.5 + 0.19 * n)
                    j.box(
                        "Gold",
                        mid - r * 0.31,
                        mid + r * 0.31,
                        H * (0.32 + 0.16 * n),
                        H * (0.35 + 0.16 * n),
                        0.034,
                    )
            for i in range(55):
                s = (i - 27) * 0.28
                j.box("Ivory", s - 0.029, s + 0.029, 0.007, 0.062, 0.057)
        elif index in (49, 477, 1165, 3357, 3688, 1123, 1524, 2593):
            for side in (-1, 1):
                a = side * (r - 0.38)
                h = 0.241 * H
                j.strip(
                    gilt,
                    ((a - h, H / 2), (a, H / 2 - h), (a + h, H / 2), (a, H / 2 + h)),
                    0.035,
                )
                j.strip(
                    base,
                    (
                        (a - h * 0.62, H / 2),
                        (a, H / 2 - h * 0.62),
                        (a + h * 0.62, H / 2),
                        (a, H / 2 + h * 0.62),
                    ),
                    0.044,
                )
            if index in (477, 1123, 2593, 3357):
                canopy(
                    structure,
                    p,
                    p.w - 0.22,
                    0.79,
                    0.41,
                    base,
                    stripe=("Ivory" if index == 477 else None),
                )
    if k == 2317424:
        canopy(structure, plane(faces, 3798), 6.19, 0.81, 0.49, "Sash")
        northern_roofs(structure)
    if k == 2317343:
        canopy(structure, plane(faces, 1360), 12.75, 0.65, 0.47, "redroof")
    if k == 2317360:
        canopy(structure, plane(faces, 2223), 4.26, 0.76, 0.47, "navy")
    if k == 2317388:
        fire_escape(structure, faces)


# These rectangular returns had no inset detail in the C1 transfer. Use the
# original panel basis and grade sampled per jamb, never one level per street.
# Entries describe center, width, left and right threshold, head and arch rise.
REAR = {
    1091: (
        BRICK,
        [
            (-1.28, 3.34, 9.34, 9.58, 12.88, 0.0, "shutter"),
            (2.23, 1.08, 9.67, 9.76, 12.01, 0.0, "leaf"),
        ],
    ),
    1481: ("Whitewash", [(0.0, 4.72, 8.5, 8.78, 12.42, 0.0, "shutter")]),
    3505: ("Whitewash", [(0.0, 3.84, 8.66, 8.72, 11.82, 1.54, "green")]),
    3027: (
        BRICK,
        [
            (s, 1.04, z, z, z + 1.72, 0.0, "sash")
            for pair in (-9.86, -4.96, 0.0, 4.96, 9.86)
            for s in (pair - 0.665, pair + 0.665)
            for z in (11.79, 15.83)
        ],
    ),
}


def repanel(mesh, faces, index, *, fittings=None):
    paint, cuts = REAR[index]
    p = plane(faces, index)

    def pt(x, z, d=0.0):
        return p.pt(x, z - p.origin[2], d)

    def fill(a, b, t0, t1, h0, h1):
        add(mesh, paint, pt(a, t0), pt(b, t1), pt(b, h1), pt(a, h0))

    floor = p.origin[2]
    top = floor + p.h
    edge = -p.w / 2
    for center, width in sorted({(row[0], row[1]) for row in cuts}):
        a, b = center - width / 2, center + width / 2
        fill(edge, a, floor, floor, top, top)
        base = floor
        for mid, span, left, right, height, arch, kind in cuts:
            if (mid, span) != (center, width):
                continue
            fill(a, b, base, base, left, right)
            n = 16 if arch else 1
            ring = [(a, left), (b, right)]
            for i in range(n + 1):
                t = math.pi * i / n
                ring.append(
                    (center + width * 0.5 * math.cos(t), height + arch * math.sin(t))
                )
            for i in range(2, len(ring) - 1):
                x, h = ring[i]
                y, z = ring[i + 1]
                if arch:
                    fill(y, x, z, h, top, top)
            base = top if arch else height
            d = -0.16
            for j, v in enumerate(ring):
                last = ring[j - 1]
                add(
                    mesh,
                    "pale" if j == 1 else paint,
                    pt(*last),
                    pt(*v),
                    pt(*v, d),
                    pt(*last, d),
                )
            color = {
                "green": "RetailDark",
                "sash": "RetailDark",
                "leaf": "Mahogany",
                "shutter": "mist" if index == 1481 else "steel",
            }[kind]
            for j in range(1, len(ring) - 1):
                add(mesh, color, pt(*ring[0], d), pt(*ring[j], d), pt(*ring[j + 1], d))
            sill = max(left, right)
            cap = Panel(
                "",
                (),
                pt(center, sill, d),
                p.n,
                width,
                height - sill,
                tuple((x - center, z - sill) for x, z in reversed(ring[2:])),
                -d,
            )
            J = Joinery(mesh if fittings is None else fittings, cap)
            if kind == "sash":
                J.window("")
                J.box(
                    "pale",
                    -width / 2 - 0.12,
                    width / 2 + 0.12,
                    cap.h + 0.025,
                    cap.h + 0.188,
                    0.223,
                )
            elif kind == "leaf":
                J.door("VGIN:2317352")
            elif kind == "green":
                J.window("")
                for j in range(5):
                    s = (j / 4 - 0.5) * (width - 0.096)
                    J.box("DeepPine", s - 0.047, s + 0.047, 0, cap.h, 0.111)
                J.box("DeepPine", -width / 2, width / 2, 0, 0.302, 0.098)
                J.box(
                    "DeepPine",
                    -width / 2,
                    width / 2,
                    cap.h - 0.08,
                    cap.h + 0.017,
                    0.103,
                )
                for v, q in zip(cap.arch, cap.arch[1:]):
                    J.bar("DeepPine", *v, *q, 0.14, 0.131)
            else:
                r = width / 2
                for j in range(1, 13):
                    z = j * cap.h / 13
                    J.box(
                        "Flashing", -r + 0.015, r - 0.015, z - 0.015, z + 0.015, 0.027
                    )
                for s in (-r, r - 0.078):
                    J.box("Flashing", s, s + 0.078, 0, cap.h, 0.084)
                J.box("pale", -r - 0.16, r + 0.16, cap.h + 0.044, cap.h + 0.306, 0.239)
        if base < top:
            fill(a, b, base, base, top, top)
        edge = b
    fill(edge, p.w / 2, floor, floor, top, top)
    if index == 3027:
        for center in (-9.86, -4.96, 0.0, 4.96, 9.86):
            anchor = Panel("", (), pt(center, 14.22), p.n, 3.78, 1.0, (), 0.0)
            canopy(mesh, anchor, 3.78, 0.86, 0.54, "CrownGreen")


def dormer(mesh, u, v, sill, half, height, rise, depth):
    """Set the recess, sill and gable cheeks right on the existing slopes."""
    p = east(u, v, sill, half * 2 - 0.3, height - 0.25, 0.136)
    q = p.pt
    window = Panel(p.mat, (), q(0, 0.13, -0.136), p.n, p.w, p.h, (), 0.136)
    r = p.w / 2
    # Fill the end around the aperture and return both jambs to the glazing.
    b, t = 0.13, 0.13 + p.h
    for a, c, z, Z in (
        (-half, -r, 0, height),
        (r, half, 0, height),
        (-r, r, 0, b),
        (-r, r, t, height),
    ):
        add(mesh, "Ivory", q(a, z, 0), q(c, z, 0), q(c, Z, 0), q(a, Z, 0))
    ring = [(-r, b), (r, b), (r, t), (-r, t)]
    for i, vtx in enumerate(ring):
        prev = ring[i - 1]
        add(mesh, "Ivory", q(*prev, 0), q(*vtx, 0), q(*vtx, -0.136), q(*prev, -0.136))
    add(mesh, "RetailDark", *(q(*vtx, -0.136) for vtx in ring))
    Joinery(mesh, window).window("")
    add(
        mesh,
        "Whitewash",
        q(-half, height, 0),
        q(half, height, 0),
        q(0, height + rise, 0),
    )
    J = Joinery(mesh, p)
    for sign in (-1, 1):
        a = sign * half
        J.bar("Ivory", a, height, 0, height + rise, 0.137, 0.099)
        side = (
            q(a, -0.28, 0),
            q(a, -0.28, -depth),
            q(a, height, -depth),
            q(a, height, 0),
        )
        add(mesh, "Ivory", *side[::sign])
        roof = (
            q(a * 1.1, height, 0.132),
            q(a * 1.1, height, -depth),
            q(0, height + rise, -depth),
            q(0, height + rise, 0.132),
        )
        add(mesh, SLATE, *roof[::sign])
        soffit = tuple((x, y, z - 0.041) for x, y, z in roof)
        add(mesh, "Ivory", *soffit[::-sign])
        add(mesh, "Ivory", *(roof[3], roof[0], soffit[0], soffit[3])[::-sign])
        add(mesh, "Ivory", *(roof[0], roof[1], soffit[1], soffit[0])[::-sign])
    J.box("pale", -half - 0.04, half + 0.04, -0.023, 0.063, 0.098, -0.19)


def northern_roofs(mesh):
    # Two paired dormers on each of the slate roofs identified from the west.
    for v in (-88.52, -84.55):
        dormer(mesh, -10.35, v, 20.24, 1.01, 1.60, 0.91, 5.72)
    for v in (-45.41, -42.65):
        dormer(mesh, -10.18, v, 20.62, 0.69, 0.93, 0.34, 1.25)


def fire_escape(mesh, faces):
    """A, north annex. The lowest opening row and grade stay clear of stairs."""
    p = plane(faces, 1691)
    p.origin = (*p.origin[:2], 0.0)
    J = Joinery(mesh, p)
    color = "Ivory"
    # Landings sit one short step below alternate recessed sills. The upper
    # run reaches the flat roof at the edge of C1 face 3022.
    sills = {p.indices[0]: p.origin[2] for p in panels(faces)}
    levels = [sills[i] - 0.19 for i in (1469, 1499, 1569)]
    levels.append(faces[3022][1][0][2])
    for level, z in enumerate(levels):
        side = (-1) ** level
        c = 3.27 * side
        J.box(color, c - 0.79, c + 0.79, z - 0.146, z, 1.29, -0.03)
        J.box(color, c - 0.79, c + 0.79, z + 0.931, z + 0.986, 1.282, 1.23)
        for j in range(10):
            s = c - 0.769 + j * 0.171
            J.box(color, s - 0.015, s + 0.015, z - 0.03, z + 0.952, 1.27, 1.239)
        end = c + 0.765 * side
        J.box(color, end - 0.025, end + 0.025, z + 0.931, z + 0.986, 1.279)
        for j in range(7):
            d = 0.13 + j * 0.159
            J.box(color, end - 0.015, end + 0.015, z, z + 0.932, d + 0.024, d)
        if level == 3:
            # Carry the guard over the roof edge leaving a clear central path.
            for x in (end, c - 0.765 * side):
                J.box(color, x - 0.025, x + 0.025, z + 0.931, z + 0.986, 0.19, -0.97)
                for d in (-0.97, -0.18, 0.132):
                    J.box(
                        color, x - 0.024, x + 0.024, z - 0.03, z + 0.932, d + 0.048, d
                    )
            break
        start = side * 2.48
        rise = levels[level + 1] - z
        steps = math.ceil(rise / 0.18)
        for j in range(steps):
            a = start * (1 - 2 * j / steps)
            b = start * (1 - 2 * (j + 1) / steps)
            h = z + rise * (j + 1) / steps
            J.box(color, min(a, b), max(a, b), h - 0.046, h, 1.21, 0.143)
            s = (a + b) / 2
            J.box(color, s - 0.02, s + 0.02, h - 0.15, h + 0.86, 1.191, 1.156)
        for d in (1.213, 0.181):
            # Exposed stair stringer, and matching handrail on both sides.
            for height, w in ((-0.061, 0.129), (0.939, 0.059)):
                dx, dz = -2 * start, rise
                span = 0.5 * w / math.hypot(dx, dz)
                a, b = dz * span, -dx * span
                left, right = z + height, z + rise + height
                J.strip(
                    color,
                    (
                        (start + a, left + b),
                        (-start + a, right + b),
                        (-start - a, right - b),
                        (start - a, left - b),
                    ),
                    d,
                    d - 0.058,
                )
        for x in (-1.56, 1.56):
            h = z + rise * (x - start) / (-2 * start) - 0.13
            J.box("Flashing", x - 0.057, x + 0.057, h - 0.092, h, 1.215)


# Hand-picked ground-floor display openings, indexed by the original cap.
# The objects inside the showcases are set dressing, never occupancy evidence.
DISPLAYS = {
    2317343: {19: "print", 39: "vases"},
    2317350: {
        32: "books",
        52: "print",
        296: "vases",
        499: "print",
        529: "print",
        982: "vases",
        1002: "print",
        1103: "books",
        1209: "print",
        1229: "vases",
        1494: "books",
        1514: "vases",
        1918: "print",
        2049: "vases",
        2069: "books",
        2109: "print",
        2563: "vases",
        2583: "vases",
        3040: "print",
    },
    2317360: {
        33: "print",
        181: "books",
        447: "vases",
        467: "print",
        497: "vases",
        1352: "books",
        1362: "print",
        1620: "vases",
        1640: "print",
        1748: "books",
        1768: "print",
        1788: "vases",
    },
    2317368: {31: "print", 41: "print", 71: "vases", 111: "books", 121: "print"},
    2317424: {
        31: "vases",
        41: "print",
        71: "books",
        81: "vases",
        1381: "print",
        2129: "vases",
        2139: "vases",
        3327: "print",
        3347: "books",
        3658: "print",
        3678: "vases",
        3778: "vases",
        3788: "vases",
        4162: "print",
        4382: "print",
        4422: "books",
        4452: "print",
        4472: "vases",
        4512: "print",
    },
}
OPEN = {
    2317343: {19},
    2317350: {52, 1103, 1514, 2563},
    2317360: {467, 1768},
    2317368: {71},
    2317424: {41, 2139, 3327, 3778, 4472},
}


def display(mesh, p, style, placard, *, fittings=None):
    """Recess the opaque reflective backing. Leave high transoms in place."""
    r = p.w / 2
    H = p.h - 0.435 if p.h > 1.78 else p.h
    if len(p.arch) != 2 or p.w < 1.48 or H < 1.36:
        raise ValueError(f"Review display bounds {p}")
    q = p.pt
    if H < p.h:
        add(mesh, "RetailGlass", q(-r, H, 0), q(r, H, 0), q(r, p.h, 0), q(-r, p.h, 0))
    ring = ((-r, 0), (r, 0), (r, H), (-r, H))
    for i, v in enumerate(ring):
        prev = ring[i - 1]
        add(mesh, "Bronze", q(*prev, 0), q(*v, 0), q(*v, -0.57), q(*prev, -0.57))
    add(mesh, "RetailDark", *(q(*v, -0.57) for v in ring))
    if fittings is not None:
        mesh = fittings
    J = Joinery(mesh, p)
    J.box("Mahogany", -r, r, 0.005, 0.117, -0.049, -0.571)
    J.box("Gold", -r, r, 0.104, 0.125, -0.042, -0.07)
    seed = p.indices[0]
    count = max(1, round(p.w / 1.29))
    swatches = (
        "DeepPine",
        "Cardinal",
        "Ivory",
        "navy",
        "DeliOchre",
        "PortWine",
        "sage",
    )
    for i in range(count):
        x = p.w * (i + 0.5) / count - r
        tone = swatches[(seed + i) % len(swatches)]
        # Dark bronze pendant and a small warm shade.
        h = H - 0.21 - ((seed + i) % 3) * 0.065
        J.box("Sash", x - 0.012, x + 0.012, h, H, -0.186, -0.21)
        J.strip(
            "Gold",
            (
                (x - 0.141, h - 0.108),
                (x + 0.141, h - 0.108),
                (x + 0.048, h),
                (x - 0.048, h),
            ),
            -0.135,
            -0.261,
        )
        J.box("Ivory", x - 0.108, x + 0.108, h - 0.14, h - 0.108, -0.151, -0.235)
        if style == "print":
            width = min(0.71, p.w / count * 0.65)
            base = 0.176 + ((seed + i) % 2) * 0.123
            j = width / 2
            J.box("Bronze", x - j, x + j, 0.124, base + 0.71, -0.263, -0.363)
            J.box(
                "Ivory",
                x - j + 0.027,
                x + j - 0.027,
                base,
                base + 0.675,
                -0.247,
                -0.268,
            )
            J.box(
                tone,
                x - j + 0.081,
                x + j - 0.081,
                base + 0.086,
                base + 0.601,
                -0.243,
                -0.25,
            )
            J.strip(
                "Gold",
                ((x - 0.169, base + 0.25), (x, base + 0.51), (x + 0.169, base + 0.25)),
                -0.236,
                -0.245,
            )
            J.box(
                "Ivory", x - 0.127, x + 0.127, base + 0.18, base + 0.203, -0.235, -0.246
            )
        elif style == "books":
            for row in range(2):
                base = 0.125 + row * 0.397
                if row:
                    J.box(
                        "Mahogany",
                        x - 0.423,
                        x + 0.423,
                        base - 0.031,
                        base,
                        -0.16,
                        -0.57,
                    )
                volumes = 5 + (i * 3 + seed + row * 2) % 4
                for m in range(volumes):
                    u = x + (m - (volumes - 1) / 2) * 0.096
                    color = swatches[(m * 3 + i + row + seed) % len(swatches)]
                    top = base + 0.19 + ((seed + m * 5 + row * 3 + i * 2) % 7) * 0.021
                    J.box(color, u - 0.045, u + 0.045, base, top, -0.215, -0.44)
                    J.box(
                        "Gold",
                        u - 0.041,
                        u + 0.041,
                        top - 0.047,
                        top - 0.035,
                        -0.209,
                        -0.22,
                    )
        else:
            for sign in (-1, 1):
                s = x + sign * 0.189
                h = 0.393 if (seed + sign + i) % 3 else 0.26
                if sign > 0:
                    J.box("pale", s - 0.16, s + 0.16, 0.125, 0.365, -0.078, -0.498)
                z = 0.365 if sign > 0 else 0.125
                material = tone if sign > 0 else "Ivory"
                rings = []
                for height, radius in (
                    (0, 0.072),
                    (0.42, 0.145),
                    (0.79, 0.074),
                    (1, 0.072),
                ):
                    rings.append(
                        [
                            q(
                                s + radius * math.sin(j * math.tau / 8),
                                z + h * height,
                                -0.283 + radius * math.cos(j * math.tau / 8),
                            )
                            for j in range(8)
                        ]
                    )
                for low, high in itertools.pairwise(rings):
                    for j in range(8):
                        add(mesh, material, low[j - 1], low[j], high[j], high[j - 1])
                for j in range(8):
                    add(
                        mesh,
                        "Sash",
                        q(s, z + h, -0.283),
                        rings[-1][j - 1],
                        rings[-1][j],
                    )
    if placard:
        # Suspend a small sign in the first pane rather than across a mullion.
        x = p.w / (2 * count) - r
        h = H - 0.48
        for s in (x - 0.22, x + 0.22):
            J.box("Bronze", s - 0.007, s + 0.007, h + 0.176, H, -0.052, -0.07)
        J.box("Gold", x - 0.331, x + 0.331, h, h + 0.209, -0.038, -0.087)
        J.box("DeepPine", x - 0.319, x + 0.319, h + 0.012, h + 0.197, -0.031, -0.041)
        badge = Panel("", (), p.pt(x, h, -0.061), p.n, 0.652, 0.209, (), 0.0)
        inscription(Joinery(mesh, badge), "OPEN", "Ivory")


def emblem(j, base, gilt, index):
    """Painted trades and ornaments fitted to existing fascia lengths."""
    h = j.p.h
    choice = index % 4
    if index in (282, 1935, 2323):
        choice = 2

    def line(path, width=0.041):
        for (x, z), (u, v) in itertools.pairwise(path):
            j.bar(gilt, x * h, z * h, u * h, v * h, width * h, 0.041)

    if choice == 0:
        # Open volume with two sets of leaves.
        for sign in (-1, 1):
            line(
                [
                    (0, 0.27),
                    (0.213 * sign, 0.38),
                    (0.55 * sign, 0.38),
                    (0.55 * sign, 0.74),
                    (0.28 * sign, 0.74),
                    (0, 0.62),
                ]
            )
            line(
                [
                    (0, 0.22),
                    (0.23 * sign, 0.31),
                    (0.64 * sign, 0.31),
                    (0.64 * sign, 0.69),
                ]
            )
        line([(0, 0.22), (0, 0.63)])
    elif choice == 1:
        for side in (-1, 1):
            line([(0, 0.23), (0.35 * side, 0.51), (0.23 * side, 0.76), (0, 0.58)])
            line(
                [
                    (0.23 * side, 0.38),
                    (0.58 * side, 0.58),
                    (0.58 * side, 0.39),
                    (0.31 * side, 0.26),
                ]
            )
        line([(0, 0.23), (0, 0.58)])
    elif choice == 2:
        # Fanlight pattern in a framed field.
        for x in (-1.25, 0, 1.25):
            pts = [
                (
                    x + 0.43 * math.cos(v * math.pi / 8),
                    0.285 + 0.43 * math.sin(v * math.pi / 8),
                )
                for v in range(9)
            ]
            line([*pts, pts[0]])
            for end in pts[2:8:2]:
                line([(x, 0.285), end], 0.029)
    else:
        line(
            [
                (-0.54, 0.69),
                (-0.34, 0.49),
                (-0.13, 0.42),
                (-0.13, 0.29),
                (-0.31, 0.23),
                (0.31, 0.23),
                (0.13, 0.29),
                (0.13, 0.42),
                (0.34, 0.49),
                (0.54, 0.69),
                (-0.54, 0.69),
            ]
        )
        line([(-0.36, 0.78), (0.36, 0.78)])
    outside = j.p.w * 0.36
    inside = (1.87 if choice == 2 else 0.85) * h
    if outside > inside + 0.14:
        for sign in (-1, 1):
            lo, hi = sorted((inside * sign, outside * sign))
            j.box(gilt, lo, hi, 0.48 * h, 0.52 * h, 0.047, 0.019)
            j.box(gilt, lo * 0.96, hi * 0.96, 0.54 * h, 0.556 * h, 0.046, 0.019)


# Plainer warehouse and garden walls. The source establishes the parapet line.
# The coping profile, straps and downpipe positions are estimated.
SERVICE = {
    2317350: {
        1091: (16.35, 9.81, (-3.72,)),
        1093: (16.35, 9.8, (-22.1, -8.5, 5.2)),
        1481: (15.70, 8.91, (-3.44,)),
        1483: (15.70, 8.98, (-18.56, -5.61, 7.52)),
        3027: (19.1, 11.06, (-11.7, 11.7)),
        3498: (24.5, 10.96, (-14.5, 0.0, 14.5)),
        3503: (24.5, 8.72, ()),
        3505: (24.5, 8.69, (-3.27,)),
        3507: (24.5, 8.8, (0.63,)),
        3509: (24.5, 15.96, ()),
        3556: (21.1, 9.43, (-11.88, 10.91)),
        3559: (21.1, 8.74, ()),
        3561: (21.1, 8.52, ()),
        3563: (21.1, 8.49, (-4.68, 4.68)),
        3565: (21.1, 8.53, ()),
        3567: (21.1, 8.57, ()),
        3569: (21.1, 9.5, (-12.15, 1.4)),
    },
    2317388: {18: (22.50, 15.9, (-12.33, 1.6, 13.75))},
    2317424: {
        4139: (17.80, 11.91, (-6.62,)),
        5146: (17.40, 12.02, (2.51,)),
        5150: (17.40, 12.02, (-4.1,)),
        5152: (17.40, 12.02, (-7.1, 7.1)),
    },
}


# Surface samples in NAVD88, taken 10 cm out at each clamp using street_ground.
PIPE_FOOT = {
    1091: (9.25,),
    1093: (9.86, 10.42, 10.67),
    1481: (8.43,),
    1483: (8.92, 9.35, 10.18),
    3027: (11.05, 10.45),
    3498: (9.62, 8.89, 8.69),
    3505: (8.58,),
    3507: (8.62,),
    3556: (9.29, 8.47),
    3563: (8.23, 8.35),
    3569: (8.65, 8.97),
    18: (12.91, 13.39, 15.54),
    4139: (11.61,),
    5146: (11.15,),
    5150: (11.39,),
    5152: (11.50, 12.17),
}


def service_trim(mesh, key, faces):
    for index, (top, base, pipes) in SERVICE.get(key, {}).items():
        p = plane(faces, index)
        p.origin = (*p.origin[:2], 0.0)
        j = Joinery(mesh, p)
        r = p.w / 2
        j.box("pale", -r, r, top - 0.238, top - 0.063, 0.086)
        j.box("Flashing", -r, r, top - 0.063, top + 0.036, 0.129, -0.179)
        if index in (1091, 1481, 3027, 3505, 3507, 3509, 3563):
            for s in (-r + 0.21, r - 0.21):
                j.box("pale", s - 0.093, s + 0.093, base - 0.68, top - 0.238, 0.049)
        for s, grade in zip(pipes, PIPE_FOOT.get(index, ()), strict=True):
            j.box(
                "Flashing",
                s - 0.053,
                s + 0.053,
                grade - 0.08,
                top - 0.057,
                0.139,
                0.037,
            )
            for z in (grade + 0.44, grade + 2.31, top - 0.92):
                j.box("Sash", s - 0.098, s + 0.098, z, z + 0.063, 0.159)
            j.box("Flashing", s - 0.156, s + 0.156, top - 0.549, top - 0.163, 0.219)
            j.box("Zinc", s - 0.171, s + 0.171, top - 0.228, top - 0.183, 0.227)
