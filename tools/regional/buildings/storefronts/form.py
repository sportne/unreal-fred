"""Offline shop exteriors in local metres, X left to right, Y inward.

build(site, profile, detail) is independent of the address. Site controls the
plan, ground datum, setbacks and roof. A profile supplies the street elevation.
The two detail settings share each opening, footprint and primary projection.
Returns D-kit placements plus definitions for the additional parts they use.
"""

import math
import sys
from hashlib import sha256
from itertools import pairwise
from pathlib import Path

if __package__:
    from . import form_parts, form_shop
else:
    import form_parts
    import form_shop

sys.path.append(str(Path(__file__).resolve().parents[3] / "phase4b/residential"))
from layout import transform, wall_uv

FINISHES = {
    "front": "brick",
    "left": "brick",
    "right": "brick",
    "rear": "brick",
    "roof": "iron",
    "trim": "trim",
    "sash": "trim",
    "shutter": "pine",
    "leaf": "pine",
    "service": "oxblood",
    "base": "pine",
    "fascia": "pine",
    "cornice": "trim",
    "sill": "stone",
    "lintel": "stone",
    "backing": "frost",
    "glazing": "street_glass",
}


def require(valid, message):
    if not valid:
        raise ValueError(message)


def edges(points):
    return pairwise([*points, points[0]])


def direction(a, b):
    return math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))


def side(a, b):
    x, y = b[0] - a[0], b[1] - a[1]
    if abs(x) > abs(y):
        return "rear" if x < 0 else "front"
    return "left" if y < 0 else "right"


class Assembly:
    """Keep placement IDs relative to the host, with one row per editable part."""

    def __init__(self, site, profile, detail):
        require(detail in ("economy", "detailed"), "Unknown level of detail")
        self.site = site
        self.rich = detail == "detailed"
        self.width = site["width"]
        self.mat = {**FINISHES, **profile.get("finishes", {})}
        self.design = {"windows": [], "cases": [], "landings": [], "finishes": self.mat}
        self.items = {}
        self.parts = form_parts.library()

    def put(self, tag, mesh, loc, scale=(1, 1, 1), yaw=0, paint=None, solid=False):
        key = f"{self.site['id']}/{tag}"
        require(key not in self.items, f"Duplicate placement {key}")
        require(
            min(scale) > 0 and all(math.isfinite(v) for v in [*loc, *scale, yaw]),
            f"Invalid placement {key} {scale}",
        )
        row = self.items[key] = {
            "id": key,
            "site": self.site["id"],
            "mesh": mesh,
            "loc": list(loc),
            "scale": list(scale),
            "yaw": yaw % 360,
            "overrides": paint or {},
            "solid": solid,
        }
        return row

    def bar(
        self,
        tag,
        mat,
        x0,
        x1,
        y0,
        y1,
        z0,
        z1,
        *,
        origin=(0, 0),
        yaw=0,
        mesh="molding",
        solid=False,
    ):
        p = transform((x0, y0, z0), (*origin, 0), yaw)
        return self.put(tag, mesh, p, (x1 - x0, y1 - y0, z1 - z0), yaw, {"trim": mat}, solid)

    def panel(self, tag, a, yaw, u, v, z, t, finish, mesh="wall_unit"):
        loc = transform((u, 0, z), (*a, 0), yaw)
        scale = (v - u, 1, t - z)
        mat = finish.removeprefix("d_")
        tile = (2.16 if mat in ("brick", "limewash") else 2.4, 1.92)
        row = self.put(tag, mesh, loc, scale, yaw, {"cream": "d_" + mat}, True)
        row["wall_uv"] = wall_uv(loc, yaw, scale, tile)


def window_row(f, tag, level, name, a, b, bottom, top, spec):
    """Cut all apertures together. R9 sash carries full head, jamb and sill returns."""
    length, yaw = math.dist(a, b), direction(a, b)
    material = f.mat[name]
    centers = spec["centers"]
    require(centers, "Missing window positions")
    w, h, z = spec["width"], spec["height"], bottom + spec["sill"]
    lintel = spec.get("lintel", False)
    meshes = {
        "two_over_two": "r9_sash",
        "one_over_one": "sf_one_over_one",
        "six_over_one": "sf_six_over_one",
        "six": "sf_six",
    }
    pattern = spec.get("pattern", "two_over_two")
    require(pattern in meshes, "Unknown sash pattern")
    require(
        0.55 <= w <= 2
        and h >= (0.5 if pattern == "six" else 0.75)
        and z >= bottom + 0.12
        and z + h + (0.25 if lintel else 0.1 * h / 1.65) + 0.02 <= top,
        f"Window height at {tag}",
    )
    # Convert the Y station to distance on a possibly skewed passage wall.
    i = int(name in ("left", "right"))
    centers = sorted(centers)
    stations = [(c - a[i]) * length / (b[i] - a[i]) for c in centers]
    half = w / 2
    spacing = min(
        [abs(u - v) for u, v in pairwise(stations)] + [2 * min(u, length - u) for u in stations]
    )
    require(spacing > w * 1.19 + 0.03, f"Tight opening spacing at {tag}")
    margin = w * 0.065 / 1.12
    flap = min(w * 0.435, (spacing - w) / 2 - margin - 0.045)
    shutters = spec.get("shutters", False)
    require(not shutters or flap >= 0.18, f"No room for shutters at {tag}")
    for j, (c, u) in enumerate(zip(centers, stations)):
        key = f"{tag}/opening/{j}"
        point = transform((u, 0, z), (*a, 0), yaw)
        row = f.put(
            key,
            meshes[pattern],
            point,
            (w / 1.12, 1, h / (0.86 if pattern == "six" else 1.65)),
            yaw,
            {"trim": f.mat["sash"]},
            True,
        )
        f.design["windows"].append(
            {
                "id": row["id"],
                "level": level,
                "side": name,
                "center": c,
                "loc": point,
                "yaw": row["yaw"],
                "width": w,
                "height": h,
                "sill": z,
                "pattern": pattern,
            }
        )
        if shutters:
            for k, x in enumerate((u - half - margin - 0.022 - flap, u + half + margin + 0.022)):
                pt = transform((x, 0.004 if f.rich else 0, z), (*a, 0), yaw)
                mat = f.mat["shutter"]
                if f.rich:
                    f.put(
                        f"{key}/shutter/{k}",
                        "shutter",
                        pt,
                        (flap / 0.42, 1, h / 1.65),
                        yaw,
                        {"pine": mat, "dark": "dark"},
                    )
                else:
                    f.put(
                        f"{key}/shutter/{k}",
                        "r9_shutter",
                        pt,
                        (flap / 0.39, 1, h / 1.65),
                        yaw,
                        {"iron": mat, "glass": mat},
                    )
        if lintel:
            l, r = u - half - 0.116, u + half + 0.116
            f.bar(
                key + "/lintel",
                f.mat["lintel"],
                l,
                r,
                -0.107,
                0.012,
                z + h + 0.018,
                z + h + 0.19,
                origin=a,
                yaw=yaw,
            )
            f.bar(
                key + "/sill",
                f.mat["sill"],
                l,
                r,
                -0.134,
                0.017,
                z - 0.115,
                z - 0.018,
                origin=a,
                yaw=yaw,
            )
            if f.rich:
                f.bar(
                    key + "/hood",
                    f.mat["lintel"],
                    l - 0.042,
                    r + 0.042,
                    -0.171,
                    0.012,
                    z + h + 0.19,
                    z + h + 0.25,
                    origin=a,
                    yaw=yaw,
                    mesh="sf_ogee",
                )
                f.bar(
                    key + "/drip",
                    f.mat["sill"],
                    l - 0.017,
                    r + 0.017,
                    -0.158,
                    0.01,
                    z - 0.043,
                    z - 0.008,
                    origin=a,
                    yaw=yaw,
                    mesh="sf_bead",
                )
    f.panel(tag + "/panel/base", a, yaw, 0, length, bottom, z, material)
    f.panel(tag + "/panel/head", a, yaw, 0, length, z + h, top, material)
    cursor = 0
    for j, u in enumerate(sorted(stations) + [length + half]):
        f.panel(f"{tag}/panel/pier/{j}", a, yaw, cursor, u - half, z, z + h, material)
        cursor = u + half


def walls(f, profile):
    floors = f.site["floors"]
    require(len(profile["upper"]) == len(floors) - 1, "Expected one upper row per floor")
    for level, floor in enumerate(floors):
        points = floor["footprint"]
        bottom = floor["bottom"] if level else f.site["footing"]
        top = floor["top"]
        if level:
            require(abs(bottom - floors[level - 1]["top"]) < 0.001, "Disjoint floor levels")
        require(math.dist(points[0], (0, 0)) < 0.001, "Expected front-left start")
        end = next(
            (i for i, pt in enumerate(points) if math.dist(pt, (f.width, 0)) < 0.001),
            None,
        )
        require(end and (not level or end == 1), "Unexpected front wall")
        if level:
            spec = profile["upper"][level - 1]
            limit = (
                f.design["cornice"]["top"] - f.design["cornice"]["height"]
                if (level == len(floors) - 1)
                else top
            )
            # A sloping roof's fascia can stand higher than the storey plate.
            require(
                bottom
                + spec["sill"]
                + spec["height"]
                + (
                    0.26
                    if spec.get("lintel")
                    else 0.07
                    if spec.get("pattern") == "six_over_one"
                    else 0.1 * spec["height"] / 1.65 + 0.012
                )
                <= limit,
                "Cornice over upper opening",
            )
            window_row(
                f,
                f"floor/{level}/front",
                level,
                "front",
                points[0],
                points[1],
                bottom,
                top,
                spec,
            )
        # Ground street edge(s) belong to the shop even if it has a mapped inset.
        pending = {s: list(v) for s, v in profile.get("side", {}).items()} if level == 1 else {}
        for j, (a, b) in enumerate(edges(points)):
            if j < end:
                continue
            name = side(a, b)
            tag = f"floor/{level}/{name}/{j}"
            centers = [
                c
                for c in pending.get(name, [])
                if min(a[1], b[1]) < (c["center"] if isinstance(c, dict) else c) < max(a[1], b[1])
            ]
            if centers:
                for c in centers:
                    pending[name].remove(c)
                require(name in f.site["passages"], "Unsupported opening in a party wall")
                # Split at the midpoint of adjacent jamb stations. Each opening
                # can have its own sill, even in a reverse-running side wall.
                overrides = [c if isinstance(c, dict) else {"center": c} for c in centers]
                overrides.sort(key=lambda c: c["center"], reverse=b[1] < a[1])
                cuts = [a]
                for first, second in pairwise(overrides):
                    y = (first["center"] + second["center"]) / 2
                    cuts.append((a[0] + (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]), y))
                cuts.append(b)
                for k, opt in enumerate(overrides):
                    local = dict(spec, width=min(spec["width"], 0.97), shutters=False, lintel=False)
                    local.update(opt, centers=[opt["center"]])
                    window_row(
                        f, f"{tag}/bay/{k}", level, name, cuts[k], cuts[k + 1], bottom, top, local
                    )
            else:
                f.panel(
                    tag + "/panel",
                    a,
                    direction(a, b),
                    0,
                    math.dist(a, b),
                    bottom,
                    top,
                    f.mat[name],
                )
        require(not any(pending.values()), "Missing passage wall for side window")
        if profile.get("side_trim") and level == len(floors) - 1:
            # A fascia and downpipe only along the visible, unobstructed flank.
            for start, end, name in ((points[-1], points[0], "left"), (points[1], points[2], "right")):
                require(name in f.site["passages"], "Trim in a party wall")
                w, yaw = math.dist(start, end), direction(start, end)
                tag = f"side/{name}"
                f.bar(
                    tag + "/fascia",
                    f.mat["cornice"],
                    0,
                    w,
                    -0.10,
                    0.02,
                    top - 0.089,
                    top,
                    origin=start,
                    yaw=yaw,
                )
                f.bar(
                    tag + "/gutter",
                    f.mat["cornice"],
                    0,
                    w,
                    -0.19,
                    -0.08,
                    top - 0.05,
                    top + 0.036,
                    origin=start,
                    yaw=yaw,
                    mesh="sf_bead" if f.rich else "molding",
                )
                x = 0.24 if name == "right" else w - 0.31
                f.bar(
                    tag + "/drain",
                    f.mat["trim"],
                    x,
                    x + 0.07,
                    -0.084,
                    0.004,
                    f.site["footing"],
                    top - 0.089,
                    origin=start,
                    yaw=yaw,
                )


def metalwork(f, n, boundary, spec):
    """Cap the street and party edges of the highest shed. Leave the rear outlet free.

    Clip each standing seam against the projected roof outline before setting
    its end heights. Ribs with the same drop share a mesh, even on skew plans.
    """
    pitch = spec.get("seam_pitch", 0)
    parapet = spec.get("parapet", 0)
    require(not pitch or 0.25 <= pitch <= 0.95, "Standing seam spacing")
    require(not parapet or 0.055 <= parapet <= 0.42, "Low parapet height")

    def run(tag, a, b, width, height, cap):
        rise = round(b[2] - a[2], 6)
        part = form_parts.folded_run(rise, height, width, cap)
        mesh = "sf_fold_" + sha256(repr(part).encode()).hexdigest()[:12]
        f.parts[mesh] = part
        f.put(
            f"roof/{n}/{tag}",
            mesh,
            a,
            (math.dist(a[:2], b[:2]), 1, 1),
            direction(a, b),
            {"iron": f.mat["roof"]},
        )

    if parapet:
        for j, (a, b) in enumerate(boundary):
            if side(a, b) == "rear":
                continue
            if side(a, b) in ("left", "right"):
                # Butt the side cappings into the street run.
                p, q = (a, b) if a[1] < b[1] else (b, a)
                if p[1] == 0:
                    cut = tuple(x + (y - x) * 0.132 / q[1] for x, y in zip(p, q))
                    a, b = (cut, q) if a == p else (q, cut)
            run(f"coping/{j}", a, b, 0.13, parapet, True)
    if not pitch or not f.rich:
        return
    count = max(2, round(f.width / pitch))
    for i in range(1, count):
        x = f.width * i / count
        crossings = []
        for a, b in boundary:
            if min(a[0], b[0]) <= x < max(a[0], b[0]):
                u = (x - a[0]) / (b[0] - a[0])
                crossings.append(tuple(p + u * (q - p) for p, q in zip(a, b)))
        crossings.sort(key=lambda p: p[1])
        require(len(crossings) % 2 == 0, "Incomplete seam section")
        for j, (a, b) in enumerate(zip(crossings[::2], crossings[1::2])):
            length = b[1] - a[1]
            if length < 0.28:
                continue
            edge = 0.148 if parapet else 0.025
            p = tuple(v + edge * (w - v) / length for v, w in zip(a, b))
            q = tuple(w - 0.025 * (w - v) / length for v, w in zip(a, b))
            run(f"seam/{i}/{j}", p, q, 0.028, 0.036, False)


def roofs(f, profile):
    """Use the measured perimeter, including skew and steps. Skin each roof once.

    A perimeter strip above its receiving wall is rectangular up to the lower
    end, plus a scalable triangle. No facing strip at an interior shared ridge
    or where the roof terminates into a higher wall.
    """
    front = []
    spec = f.design["roof"] = dict(profile.get("roof", {}))
    for n, roof in enumerate(f.site["roofs"]):
        floor = f.site["floors"][roof["floor"]]
        top = floor["top"]
        part, boundary = [], {}
        for polygon in roof["faces"]:
            vertices = list(map(tuple, polygon))
            area = sum(a[0] * b[1] - b[0] * a[1] for a, b in edges(vertices))
            require(abs(area) > 1e-8, "Zero roof area")
            if area < 0:
                vertices.reverse()
            part.append(form_parts.roof_face(vertices, f.mat["roof"]))
            for p, q in edges(vertices):
                if (q, p) in boundary:
                    del boundary[q, p]
                else:
                    require((p, q) not in boundary, "Repeated roof edge")
                    boundary[p, q] = True
        digest = sha256(repr(part).encode()).hexdigest()[:12]
        mesh = "sf_roof_" + digest
        f.parts[mesh] = part
        f.put(f"roof/{n}/skin", mesh, (0, 0, 0), paint={"iron": f.mat["roof"]}, solid=True)
        if spec and roof["floor"] == len(f.site["floors"]) - 1:
            require(roof["kind"] == "shed", "Capped seams need a single shed plane")
            metalwork(f, n, boundary, spec)
        for j, (p, q) in enumerate(boundary):
            a, b = p[:2], q[:2]
            mid = tuple((x + y) / 2 for x, y in zip(a, b))
            if not any(
                math.dist(c, mid) + math.dist(d, mid) - math.dist(c, d) < 1e-6
                for c, d in edges(floor["footprint"])
            ):
                continue
            low, high = sorted((p[2], q[2]))
            require(low >= top - 1e-5, f"Roof behind wall at {a}")
            if max(abs(a[1]), abs(b[1])) < 0.001:
                front.extend([low, high])
            width, yaw, mat = math.dist(a, b), direction(a, b), f.mat[side(a, b)]
            tag = f"roof/{n}/edge/{j}"
            if low > top + 1e-6:
                f.panel(tag + "/panel", a, yaw, 0, width, top, low, mat)
            if high - low > 1e-6:
                f.panel(
                    tag + "/rake",
                    a,
                    yaw,
                    0,
                    width,
                    low,
                    high,
                    mat,
                    "sf_rise" if q[2] > p[2] else "sf_fall",
                )
    require(front and max(front) - min(front) <= 0.05, "Missing or slanted street eave")
    return min(front)


def crown(f, profile):
    top, w = roofs(f, profile), f.width
    c = {"depth": 0.31, "height": 0.39, "brackets": 0}
    c.update(profile.get("cornice", {}))
    f.design["cornice"] = dict(c, top=top)
    d, h, count = c["depth"], c["height"], c["brackets"]
    require(
        0.16 <= d <= 0.9 and 0.20 <= h <= 1.05 and type(count) is int and 0 <= count <= w / 0.32,
        "Cornice dimensions",
    )
    z, mat = top - h, f.mat["cornice"]
    f.bar("crown/frieze", mat, 0, w, -d * 0.29, 0.012, z + h * 0.095, z + h * 0.72)
    f.bar("crown/bed", mat, 0, w, -d * 0.46, 0.016, z, z + h * 0.095)
    f.bar("crown/cap", mat, 0, w, -d, 0, z + h * 0.72, top - 0.014 if f.rich else top)
    if f.rich:
        f.bar(
            "crown/cyma",
            mat,
            0,
            w,
            -d * 0.96,
            -d * 0.29,
            z + h * 0.52,
            z + h * 0.72,
            mesh="sf_ogee",
        )
        f.bar(
            "crown/bead",
            mat,
            0,
            w,
            -d * 0.53,
            -d * 0.29,
            z + h * 0.095,
            z + h * 0.149,
            mesh="sf_bead",
        )
        f.bar(
            "crown/drip",
            mat,
            0,
            w,
            -d * 1.055,
            -d,
            top - 0.053,
            top - 0.014,
            mesh="sf_ogee",
        )
        f.bar("crown/flashing", "zinc", 0, w, -d * 1.064, 0, top - 0.014, top + 0.006)
    if count:
        for j in range(count):
            u = w / 2 if count == 1 else 0.19 + (w - 0.38) * j / (count - 1)
            f.bar(
                f"crown/bracket/{j}",
                mat,
                u - 0.095,
                u + 0.095,
                -d * 0.9,
                -d * 0.29,
                z + h * 0.149,
                z + h * 0.725,
                mesh="sf_bracket" if f.rich else "molding",
            )


def build(site, profile, detail="economy"):
    """Return JSON-ready geometry. Neither input nor earlier fits are modified."""
    f = Assembly(site, profile, detail)
    require(site["deck"] == 0 and site["footing"] < 0, "Expected deck-relative site")
    crown(f, profile)
    walls(f, profile)
    form_shop.shop(f, profile)
    used = {p["mesh"] for p in f.items.values()}
    return {
        "placements": list(f.items.values()),
        "design": f.design,
        "meshes": {k: g for k, g in f.parts.items() if k in used},
    }
