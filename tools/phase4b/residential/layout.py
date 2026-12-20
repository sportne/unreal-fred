"""Lay out reviewed, rectangular house volumes. No city or artist data is read."""

import itertools
import math

SIZE = {"window": (1.12, 1.65), "door": (1, 2.2)}
ONE = (1, 1, 1)
SIDES = ("front", "right", "back", "left")


def transform(p, origin, yaw, scale=ONE):
    x, y, z = [a * b for a, b in zip(p, scale, strict=True)]
    a = math.radians(yaw)
    c, s = math.cos(a), math.sin(a)
    return [
        round(v, 6)
        for v in (origin[0] + c * x - s * y, origin[1] + s * x + c * y, origin[2] + z)
    ]


def wall_uv(loc, yaw, scale, tile):
    """One horizontal axis per wall, one common elevation for uninterrupted courses."""
    a = math.radians(yaw)
    u = loc[0] * math.cos(a) + loc[1] * math.sin(a)
    return [scale[0] / tile[0], scale[2] / tile[1], u / tile[0], loc[2] / tile[1]]


def layout(site, tiles):
    items = {}

    def put(tag, key, point, scale=ONE, angle=0, overrides=None):
        pid = "/".join((site["id"], v["id"], side, tag))
        if pid in items or not all(math.isfinite(s) and s > 0 for s in scale):
            raise ValueError(f"Duplicate placement or invalid scale: {pid}")
        p = items[pid] = {
            "id": pid,
            "site": site["id"],
            "mesh": key,
            "loc": transform(point, origin, yaw),
            "yaw": (yaw + angle) % 360,
            "scale": scale,
            "overrides": overrides or {},
        }
        if key in ("wall_unit", "gable"):
            p["overrides"] = {"cream": "d_" + material}
            p["wall_uv"] = wall_uv(p["loc"], yaw, scale, tiles[material])

    for v in site["volumes"]:
        x, y, w, d, z, h, r, roof = [
            v[k] for k in ("x", "y", "w", "d", "z", "h", "rise", "roof")
        ]
        if (
            roof not in ("gable_x", "gable_y", "flat")
            or min(w, d, h) <= 0
            or (roof != "flat" and r <= 0)
        ):
            raise ValueError("Expected a positive gabled volume")
        openings = v["openings"]
        if ({o["side"] for o in openings} | set(v.get("sides", {}))) - set(SIDES):
            raise ValueError("Unknown wall")
        top = z + h
        walls = [(x, y, w), (x + w, y, d), (x + w, y + d, w), (x, y + d, d)]
        for i, (X, Y, length) in enumerate(walls):
            side = SIDES[i]
            yaw = 90 * i
            origin = (X, Y, 0)
            material = v.get("sides", {}).get(side, v["material"])
            if material == "slate" or material not in tiles:
                raise ValueError("Unknown wall finish " + material)
            cuts = []
            levels = {z, top}
            for o in openings:
                if o["side"] != side:
                    continue
                tag, u, b, width, height, k = [
                    o[j] for j in ("id", "u", "z", "w", "h", "type")
                ]
                # Recipe u increases with x on either end and y on either flank.
                if i >= 2:
                    u = length - u
                left, right, t = u - width / 2, u + width / 2, b + height
                if not (0 < left < right < length and z <= b < t < top):
                    raise ValueError("Opening outside wall " + tag)
                levels.update((b, t))
                cuts.append((left, right, b, t))
                W, H = SIZE[k]
                put(
                    "opening/" + tag,
                    "fitted_" + k,
                    (u, 0, b),
                    (width / W, 1, height / H),
                    overrides=o.get("paint"),
                )
                if o.get("shutters"):
                    for label, pos in [
                        ("left", left - 0.528),
                        ("right", right + 0.108),
                    ]:
                        if label not in o["shutters"]:
                            continue
                        put(
                            "shutter/" + tag + "/" + label,
                            "shutter",
                            (pos, 0, b),
                            (1, 1, height / H),
                            overrides={"pine": "dark"},
                        )
                if o.get("hood"):
                    put("hood/" + tag, "hood", (u, 0, t + 0.218))
                if k == "door" and b > 0.066 * height / H:
                    put(
                        "step/" + tag,
                        "molding",
                        (left - 0.14, -0.385, 0),
                        (width + 0.28, 0.4, b - 0.066 * height / H),
                        overrides={"trim": "stone"},
                    )
            # Slice at every sill and head. Emit only the gaps on each strip.
            marks = sorted(levels)
            for row, (a, b) in enumerate(itertools.pairwise(marks)):
                start = 0
                spans = sorted(
                    (l, r) for l, r, bottom, t in cuts if bottom <= a and t >= b
                )
                for j, (left, right) in enumerate(spans + [(length, length)]):
                    if left < start:
                        raise ValueError("Overlapping openings on " + side)
                    if left > start:
                        put(
                            f"panel/{row}/{j}",
                            "wall_unit",
                            (start, 0, a),
                            (left - start, 1, b - a),
                        )
                    start = right
            put("corner", "molding", (-0.052, -0.052, z), (0.172, 0.172, h))
            put("fascia", "molding", (0, -0.066, top - 0.22), (length, 0.074, 0.22))
            if roof == ("gable_y" if i % 2 == 0 else "gable_x"):
                put("peak", "gable", (0, 0, top), (length, 1, r))
                if v.get("vent"):
                    put("vent", "vent", (length / 2, 0, top + 0.09))

        if "porch" in v:
            side = "porch"
            origin, yaw = (x, y, 0), 0
            porch = v["porch"]
            left, depth, width, posts = [
                porch[k] for k in ("left", "depth", "width", "posts")
            ]
            put("shed", "porch_roof", (left, -depth, 2.53), (width, depth + 0.03, 1))
            for j, u in enumerate(posts):
                if not 0.06 <= u <= width - 0.06:
                    raise ValueError("Post outside canopy")
                put(
                    f"post/{j}",
                    "molding",
                    (left + u - 0.06, -depth + 0.075, 0),
                    (0.12, 0.12, 2.42),
                )
                put(
                    f"plinth/{j}",
                    "molding",
                    (left + u - 0.09, -depth + 0.045, 0),
                    (0.18, 0.18, 0.18),
                )
        side = "roof"
        origin, yaw = (x, y, 0), 0
        if roof == "flat":
            put(
                "cap",
                "molding",
                (-0.02, -0.02, top - 0.06),
                (w + 0.04, d + 0.04, 0.125),
                overrides={"trim": "iron"},
            )
            continue
        if roof == "gable_y":
            origin, yaw = (x + w, y, 0), 90
            w, d = d, w
        lip = 0.278
        run = d / 2
        slope = r / run
        sy = (run + lip) / 5
        sz = (r + lip * slope) / 2.5
        for flip in (0, 1):
            X, Y = (w + lip, d + lip) if flip else (-lip, -lip)
            put(
                f"plane/{flip}",
                "roof_slate",
                (X, Y, top - lip * slope),
                ((w + 2 * lip) / 10, sy, sz),
                flip * 180,
            )
            for j, offset in enumerate([0.015, w + 2 * lip - 0.11]):
                put(
                    f"barge/{flip}/{j}",
                    "barge",
                    (X + offset * (1 - 2 * flip), Y, top - lip * slope),
                    (1, sy, sz),
                    flip * 180,
                )
        put(
            "ridge",
            "molding",
            (-lip - 0.022, run - 0.08, top + r + 0.03 * sz),
            (w + 2 * lip + 0.044, 0.16, 0.133 * sz),
            overrides={"trim": "iron"},
        )
        if "chimney" in v:
            put("chimney", "chimney", v["chimney"])
    if not any(p["mesh"] == "fitted_door" for p in items.values()):
        raise ValueError("Review the missing entrance")
    return list(items.values())
