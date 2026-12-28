"""Small exterior assemblies in the local plane of each entrance or return.

X follows the directed wall, Y is positive into the building. The landing need
not be at the same elevation as an entrance on a different wing. Nothing here
adds a door to an exposed corner or treats an upper deck as a street entrance.
"""

import json
from functools import cache
from hashlib import sha256
from itertools import pairwise
from math import ceil
from pathlib import Path

from residential.joinery import model
from storefronts.form import require, transform
from storefronts.form_parts import box, face, section
from urban.urban_sites import grade


class Run:
    def __init__(self, f, name, origin, yaw):
        self.f = f
        self.name = name
        self.origin = tuple(origin)
        self.yaw = yaw

    def pt(self, x, y):
        return transform((x, y, 0), (*self.origin, 0), self.yaw)[:2]

    def level(self, x, y):
        return grade(self.f.site, *self.pt(x, y))

    def piece(self, tag, paint, l, r, y, back, z, top, solid=False):
        self.f.bar(
            f"{self.name}/{tag}",
            paint,
            l,
            r,
            y,
            back,
            z,
            top,
            origin=self.origin,
            yaw=self.yaw,
            solid=solid,
        )

    def part(self, tag, mesh, x, y, z, paint):
        model(self.f, f"{self.name}/{tag}", mesh, (*self.pt(x, y), z), self.yaw, paint)


def brick_faces(run, pad, w, a, b, top, back, index):
    """Cap the solid substep with exposed brick faces at the kit's real scale."""
    hw = w * 0.5 + 0.01
    v = a - 0.015
    y = back
    points = [
        [(-hw, v, top), (hw, v, top), (hw, y, top), (-hw, y, top)],
        [(-hw, v, b), (hw, v, b), (hw, v, top), (-hw, v, top)],
        [(-hw, y, b), (-hw, v, b), (-hw, v, top), (-hw, y, top)],
        [(hw, v, b), (hw, y, b), (hw, y, top), (hw, v, top)],
    ]
    mesh = []
    for i, quad in enumerate(points):
        uv = [
            (x / 2.16, (s if i == 0 else z) / 1.92) if i <= 1 else (s / 2.16, z / 1.92)
            for x, s, z in quad
        ]
        mesh.append(("trim", quad, uv))
    lip = v - 0.027
    below = top - 0.043
    for quad in (
        [(-hw, lip, top), (hw, lip, top), (hw, v, top), (-hw, v, top)],
        [(-hw, lip, below), (hw, lip, below), (hw, lip, top), (-hw, lip, top)],
        [(-hw, v, below), (hw, v, below), (hw, lip, below), (-hw, lip, below)],
        [(-hw, v, below), (-hw, lip, below), (-hw, lip, top), (-hw, v, top)],
        [(hw, lip, below), (hw, v, below), (hw, v, top), (hw, lip, top)],
    ):
        mesh.append(face("trim", quad))
    run.part(f"pavers/{index}", mesh, 0, 0, 0, {"trim": pad["pavers"]})


def stoop(f, door):
    """Fit the last riser against both ends of the slope, independently per entry."""
    x, y, z = door["loc"]
    run = Run(
        f, door["id"].removeprefix(f.site["id"] + "/") + "/steps", (x, y), door["yaw"]
    )
    pad = door.get("landing", {})
    w = door["width"] + pad.get("extra", 0.33)
    d = pad.get("depth", 0.50)
    tread = pad.get("tread", 0.32)
    mat = pad.get("finish", "cast")
    require(w >= door["width"] and d > 0.1 and tread > 0.12, "Invalid entry pad")
    sill = z - 0.012

    def edge(v):
        return [run.level(s, v) for s in (-w / 2, 0, w / 2)]

    n = 1
    while n <= 15:
        toe = -d - tread * (n - 1)
        road = edge(toe)
        rise = (sill - sum(road) / 3) / n
        if rise <= 0.19:
            break
        n += 1
    require(
        n <= 15 and sill > max(road) and rise > 0, f"Check {door['id']} against grade"
    )
    first = sill - (n - 1) * rise
    require(first > max(road), f"Bottom step buried at {door['id']}")
    depth = min(edge(0) + road) - 0.18
    run.piece("landing", mat, -w / 2, w / 2, -d, 0, depth, sill, True)
    for i in range(n):
        a = -d - tread * i
        z0 = sill - rise * i
        if i:
            run.piece(f"step/{i}", mat, -w / 2, w / 2, a, a + tread, depth, z0, True)
        if pad.get("pavers"):
            brick_faces(
                run,
                pad,
                w,
                a,
                z0 - rise if i < n - 1 else depth,
                z0 + 0.003,
                0 if i == 0 else a + tread,
                i,
            )
        else:
            run.piece(
                f"nosing/{i}",
                pad.get("nose", mat),
                -w / 2 - 0.012,
                w / 2 + 0.012,
                a - 0.028,
                a + 0.025,
                z0 - 0.044,
                z0 + 0.002,
            )
    if pad.get("rails", n > 3) and n > 1:
        for index, s in enumerate((-1, 1)):
            u = s * (w / 2 - 0.115)
            for j, v in enumerate((-0.18, -d + 0.04, toe + 0.04)):
                foot = sill if j < 2 else first
                run.piece(
                    f"post/{index}/{j}",
                    "iron",
                    u - 0.024,
                    u + 0.024,
                    v - 0.024,
                    v + 0.024,
                    foot,
                    foot + 0.86,
                )
                if f.rich:
                    run.piece(
                        f"shoe/{index}/{j}",
                        "iron",
                        u - 0.053,
                        u + 0.053,
                        v - 0.05,
                        v + 0.05,
                        foot,
                        foot + 0.055,
                    )
            front = toe - 0.035
            back = -d + 0.04
            for j, h in enumerate((0.86, 0.47) if f.rich else (0.86,)):
                head = sill + h
                base = head + (front - back) * rise / tread
                rail = section(
                    [
                        (front, base - 0.024),
                        (back, head - 0.024),
                        (back, head + 0.024),
                        (front, base + 0.024),
                    ],
                    x0=-0.027,
                    x1=0.027,
                )
                run.part(f"slope/{index}/{j}", rail, u, 0, 0, {"trim": "iron"})
                run.piece(
                    f"return/{index}/{j}",
                    "iron",
                    u - 0.027,
                    u + 0.027,
                    back,
                    -0.15,
                    head - 0.024,
                    head + 0.024,
                )
    f.design["landings"].append(
        {
            "door": door["id"],
            "loc": [x, y, sill],
            "yaw": door["yaw"],
            "extent": w,
            "depth": d,
            "steps": n,
            "step": rise,
            "toe": run.pt(0, toe),
            "edge": road,
            "first": first,
        }
    )


def rail(run, prefix, a, b, v, z, paint):
    """Repeat a single metal panel between supports. Keep Light's rail open."""
    width = b - a
    panel = box("trim", 0, width, -0.028, 0.028, 0.948, 1.014)
    panel += box("trim", 0, width, -0.018, 0.018, 0.117, 0.159)
    n = ceil(width / (0.148 if run.f.rich else 0.31))
    if run.f.rich:
        panel += box("trim", 0, width, -0.024, 0.024, 0.835, 0.877)
    for i in range(1, n):
        x = i * width / n
        r = 0.011 if run.f.rich else 0.016
        panel += box("trim", x - r, x + r, -r, r, 0.159, 0.948)
    run.part(prefix, panel, a, v, z, {"trim": paint})


def canopy(run, width, depth, low, spec):
    """Standing-seam lean-to or flat hood, anchored at the wall above the doors."""
    rise = spec.get("rise", 0.16)
    skin = spec.get("skin", "lead")
    fascia = spec.get("fascia", skin)
    top = low + rise
    pitch = section(
        [(-depth, low), (0.015, top), (0.015, top + 0.085), (-depth, low + 0.085)],
        x1=width,
    )
    run.part("cover", pitch, 0, 0, 0, {"trim": skin})
    run.piece(
        "lip",
        fascia,
        -0.025,
        width + 0.025,
        -depth - 0.024,
        -depth + 0.045,
        low - 0.07,
        low + 0.082,
    )
    if run.f.rich:
        seam = section(
            [
                (-depth, low + 0.08),
                (0, top + 0.08),
                (0, top + 0.11),
                (-depth, low + 0.11),
            ],
            x0=-0.012,
            x1=0.012,
        )
        n = ceil(width / 0.46)
        for i in range(n + 1):
            run.part(f"seam/{i}", seam, width * i / n, 0, 0, {"trim": fascia})
    if spec.get("brackets"):
        require(depth > 0.36 and width > 0.56, "No room for canopy brackets")
        for i, x in enumerate((0.23, width - 0.23)):
            # The horizontal arm carries the low fascia. Both it and the
            # inclined brace seat just inside the wall, even on a pitched hood.
            run.piece(
                f"bracket/{i}",
                fascia,
                x - 0.046,
                x + 0.046,
                -depth + 0.025,
                0.002,
                low - 0.076,
                low + 0.012,
            )
            profile = [
                (-depth + 0.18, low - 0.07),
                (0.002, low - 0.51),
                (0.002, low - 0.405),
                (-depth + 0.36, low - 0.07),
            ]
            run.part(
                f"brace/{i}",
                section(profile, x0=-0.04, x1=0.04),
                x,
                0,
                0,
                {"trim": fascia},
            )


def balcony(run, spec):
    width, depth = spec["width"], spec["depth"]
    low = spec["z"]
    n = spec["bays"]
    beam = spec.get("timber", "teak")
    guard = spec.get("rail", "iron")
    floors = spec["decks"]
    require(width > 0 and n > 0 and low > max(floors), "Deck and canopy sequence")
    canopy(run, width, depth, low, spec)
    centers = [0.125 + (width - 0.25) * i / n for i in range(n + 1)]
    for i, x in enumerate(centers):
        y = -depth + 0.145
        z = run.level(x, y)
        run.piece(
            f"pier/{i}",
            "cast",
            x - 0.21,
            x + 0.21,
            y - 0.21,
            y + 0.21,
            z - 0.32,
            z + 0.48,
            True,
        )
        run.piece(
            f"timber/{i}",
            beam,
            x - 0.083,
            x + 0.083,
            y - 0.083,
            y + 0.083,
            z + 0.48,
            low,
            True,
        )
        if run.f.rich:
            run.piece(
                f"cap/{i}",
                "trim",
                x - 0.235,
                x + 0.235,
                y - 0.235,
                y + 0.235,
                z + 0.42,
                z + 0.485,
            )
            run.piece(
                f"join/{i}",
                beam,
                x - 0.155,
                x + 0.155,
                y - 0.114,
                y + 0.114,
                low - 0.18,
                low + 0.015,
            )
    run.piece(
        "beam", beam, 0, width, -depth + 0.048, -depth + 0.246, low - 0.20, low + 0.022
    )
    for j, z in enumerate(floors):
        prefix = f"deck/{j}"
        run.piece(prefix, beam, 0, width, -depth, 0, z - 0.193, z, True)
        if run.f.rich:
            run.piece(
                prefix + "/board",
                "warm_wood",
                -0.014,
                width + 0.014,
                -depth - 0.029,
                -depth + 0.04,
                z - 0.063,
                z + 0.004,
            )
            for i, x in enumerate(centers):
                run.piece(
                    prefix + f"/joist/{i}",
                    beam,
                    x - 0.065,
                    x + 0.065,
                    -depth + 0.047,
                    0,
                    z - 0.309,
                    z - 0.193,
                )
        for i, (a, b) in enumerate(pairwise(centers)):
            rail(
                run,
                prefix + f"/rail/{i}",
                a + 0.083,
                b - 0.083,
                -depth + 0.145,
                z,
                guard,
            )
        for i, x in enumerate((centers[0], centers[-1])):
            back = Run(
                run.f,
                run.name + prefix + f"/end/{i}",
                run.pt(x, -depth + 0.225),
                run.yaw + 90,
            )
            rail(back, "railing", 0, depth - 0.245, 0, z, guard)
    run.f.design.setdefault("decks", []).append(spec)


def sign(f, key, spec):
    """A replaceable line of painted type. No boxes, backing plate or collision."""
    at = spec["loc"]
    stamp = "|".join(map(str, spec["line"]))
    line = letters()[stamp]
    x, z = (max(p[i] for p in line["points"]) for i in (0, 1))
    vertices = [(u / x, 0, v / z) for u, v in line["points"]]
    name = "painted_" + sha256(stamp.encode("utf-8")).hexdigest()[:12]
    f.parts[name] = [face("trim", [vertices[i] for i in tri]) for tri in line["faces"]]
    f.put(
        "sign/" + key,
        name,
        at,
        (spec["width"], 1, spec["height"]),
        yaw=spec.get("yaw", 0),
        paint={"trim": spec["ink"]},
    )


@cache
def letters():
    return json.loads(Path(__file__).with_name("lettering.json").read_bytes())


def pediment(run, s):
    """A short pitched cap with a painted triangular tympanum and turned-out eaves."""
    w, z, d = s["width"], s["z"], s["depth"]
    h = s.get("rise", w * 0.18)
    skin = s.get("skin", "lead")
    trim = s.get("fascia", "warm_white")
    require(w > 0.6 and h > 0 and d > 0.05, "Small pediment")
    points = [(0, z), (w, z), (w * 0.5, z + h)]

    def shape(poly, y, back, slot):
        a = [(x, y, t) for x, t in poly]
        b = [(x, back, t) for x, t in poly]
        faces = [face(slot, a), face(slot, b[::-1])]
        for i in range(len(poly)):
            faces.append(face(slot, [a[i - 1], b[i - 1], b[i], a[i]]))
        return faces

    def roof(dy, base, t, lip, slot):
        def point(i):
            x = [-lip, w * 0.5, w + lip][i]
            return (x, z + base + (h if i == 1 else -lip * 2 * h / w))

        out = []
        for a, b in pairwise(map(point, range(3))):
            out.extend(
                shape([a, b, (b[0], b[1] + t), (a[0], a[1] + t)], dy, 0.004, slot)
            )
        return out

    mesh = shape(points, -d, 0.003, "trim")
    mesh += roof(-d - 0.058, -0.005, 0.095, 0.085, "trim")
    mesh += roof(-d - 0.071, 0.09, 0.044, 0.097, "iron")
    if run.f.rich:
        mesh += roof(-d - 0.031, -0.061, 0.06, 0.054, "trim")
    run.part("gable", mesh, 0, 0, 0, {"trim": trim, "iron": skin})
    run.piece("ledge", trim, -0.04, w + 0.04, -d - 0.022, 0, z - 0.09, z)
    if s.get("brackets"):
        for i, x in enumerate((0.15, w - 0.15)):
            run.piece(
                f"cheek/{i}",
                trim,
                x - 0.083,
                x + 0.083,
                -d + 0.02,
                0.001,
                z - 0.18,
                z - 0.088,
            )
            if run.f.rich:
                brace = section(
                    [(-d + 0.07, z - 0.17), (-0.025, z - 0.53), (-0.025, z - 0.17)],
                    x0=-0.068,
                    x1=0.068,
                )
                run.part(f"brace/{i}", brace, x, 0, 0, {"trim": trim})


def board_shutter(run, settings):
    """One board pattern turns with the wall. Relief and the catch are optional."""
    width, high = settings["width"], settings["height"]
    depth, z = settings.get("depth", 0.091), settings["z"]
    n, gap = settings["count"], settings.get("gap", 0.014)
    require(type(n) == int and n > 0 and 0 < gap < width / n, "Invalid plank spacing")
    require(high > 0 and depth > 0, "Invalid shutter section")
    pitch = width / n
    parts = box("espresso", 0, width, 0, depth + 0.002, 0, high)
    for i in range(n):
        lo, hi = i * pitch + gap / 2, (i + 1) * pitch - gap / 2
        if run.f.rich:
            parts += box("trim", lo, hi, -0.016 - (i % 3) * 0.005, 0.002, 0, high)
        else:
            parts.append(
                face(
                    "trim",
                    [
                        (lo, -0.003, 0),
                        (hi, -0.003, 0),
                        (hi, -0.003, high),
                        (lo, -0.003, high),
                    ],
                )
            )
    name = "boards_" + sha256(repr(parts).encode()).hexdigest()[:12]
    run.f.parts.setdefault(name, parts)
    run.f.put(
        run.name + "/panel",
        name,
        (*run.pt(0, -depth), z),
        yaw=run.yaw,
        paint={
            "espresso": settings.get("back", "espresso"),
            "trim": settings.get("finish", "rut"),
        },
    )
    if run.f.rich and "catch" in settings:
        at = settings["catch"]
        require(0.023 < at < width - 0.023 and high >= 0.398, "Catch outside shutter")
        run.piece(
            "catch",
            "brass",
            at - 0.0225,
            at + 0.0225,
            -depth - 0.044,
            -depth + 0.001,
            z + 0.25,
            z + 0.398,
        )


def add(f, cfg):
    for key, spec in cfg.get("lettering", {}).items():
        sign(f, key, spec)
    for door in f.design["doors"]:
        if door.get("level", 0) == 0:
            stoop(f, door)
    for name, s in cfg.get("attachments", {}).items():
        run = Run(f, "attachment/" + name, s["at"], s.get("yaw", 0))
        if s["kind"] == "balcony":
            balcony(run, s)
        elif s["kind"] == "canopy":
            canopy(run, s["width"], s["depth"], s["z"], s)
        elif s["kind"] == "pediment":
            pediment(run, s)
        elif s["kind"] == "board_shutter":
            board_shutter(run, s)
        elif s["kind"] == "rail":
            rail(run, "guard", 0, s["width"], 0, s["z"], s["finish"])
        else:
            raise ValueError("Unknown attachment " + name)
    for name, s in cfg.get("courses", {}).items():
        # Uninterrupted fascia, piers and slab edges are spans, never fake openings.
        mat = s["finish"]
        for i, rect in enumerate(s["boxes"]):
            x, y, z, r, t, h = rect
            f.bar(
                f"course/{name}/{i}", mat, x, r, y, t, z, h, solid=s.get("solid", False)
            )
    if f.rich:
        for name, s in cfg.get("detail", {}).items():
            for i, (x, y, z, r, t, h) in enumerate(s["boxes"]):
                f.bar(f"relief/{name}/{i}", s["finish"], x, r, y, t, z, h)
