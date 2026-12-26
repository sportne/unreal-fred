"""Map stable ENZ site records to editable, local D-kit assemblies."""

import hashlib

from finishes import TILE
from layout import ONE, layout, transform, wall_uv


def assemble(s):
    site, w, d = s["id"], s["w"], s["d"]
    seed = int.from_bytes(hashlib.sha256(site.encode()).digest()[:8], "big")
    shop = s["kind"] == "shop"
    wing = s.get("wing")
    gaps = s.get("neighbors", {})
    z = s["loc"][2]
    low, high = min(-0.18, s["ground_min"] - z - 0.20), max(0, s["ground_max"] - z)
    clear = s["clear"]
    roof = s["roof"]
    if roof not in ("flat", "hip", "gable_x", "gable_y"):
        raise ValueError((site, roof))
    rise = 0 if roof == "flat" else s["rise"]
    H = max(2.85, s["top"] - z)
    rise = max(0, min(H - 2.85, rise))
    if rise < 0.35:
        roof, rise = "flat", 0
    # The original gable plane includes its own thickness above the eave.
    top = H - rise
    if roof.startswith("gable"):
        rise /= 1.05
    finish = (
        ("brick", "brick", "cream", "brick", "taupe")
        if shop
        else ("brick", "sage", "white", "navy", "cream", "taupe", "brick", "white")
    )
    finish = finish[seed % len(finish)]
    # The long approach sample is available at the entrance, 1.6 m out.
    # Avoid a raised landing where that sample already differs substantially.
    delta = s["grade_delta"]
    porch = (
        not shop
        and clear >= 2.05
        and top >= 3.43
        and seed % 5 != 0
        and abs(delta) <= 0.12
    )
    deck = 0.325 + delta if porch else (0.085 if shop else 0.145)
    levels = max(1, min(5, round((top - deck) / 3.2), int((top - deck) / 2.79)))
    storey = (top - deck) / levels
    objs = {}

    def add(tag, mesh, loc, scale=ONE, yaw=0, paint=None, solid=False):
        pid = site + "/" + tag
        if pid in objs or min(scale) <= 0:
            raise ValueError((pid, scale))
        objs[pid] = {
            "id": pid,
            "site": site,
            "mesh": mesh,
            "loc": loc,
            "scale": scale,
            "yaw": yaw,
            "overrides": paint or {},
            "solid": solid,
        }

    def box(tag, loc, scale, mat="trim", solid=False):
        add(
            tag,
            "molding",
            loc,
            scale,
            paint={"trim": mat} if mat != "trim" else {},
            solid=solid,
        )

    def body(name, x, y, width, depth, eave, material, forms):
        return {
            "id": name,
            "x": x,
            "y": y,
            "w": width,
            "d": depth,
            "z": deck,
            "h": eave - deck,
            "material": material,
            "openings": [],
            "roof": forms,
            "rise": rise if forms != "flat" else 0,
        }

    main = body("body", 0, 0, w, d, top, finish, roof if roof != "hip" else "flat")
    volumes = [main]
    if wing:
        a, b, c = wing["x"], wing["w"], wing["d"]
        if a < -0.001 or a + b > w + 0.001 or min(c, b) < 0.4:
            raise ValueError((site, wing))
        wing_top = min(top - 0.38, 3.80 + deck)
        fall = min(0.72, 0.13 * c, max(0.16, wing_top - 2.60))
        wing_height = wing_top - fall
        volumes.append(body("wing", a, d, b, c, wing_height, finish, "flat"))
        add(
            "wing/slope",
            "r9_shed",
            (a, d, wing_height + 0.12 * fall / 0.72),
            (b / 5, c / 4, fall / 0.72),
            solid=True,
        )
    door_u = None
    replacement = {}
    for v in volumes:
        rear = v is not main
        width, depth, x, y = v["w"], v["d"], v["x"], v["y"]
        name = v["id"]
        box(
            name + "/foundation", (x, y, low), (width, depth, deck - low), "stone", True
        )
        for side, L in zip(
            ("front", "right", "back", "left"), (width, depth, width, depth)
        ):
            if (rear and side == "front") or (
                side != "front" and gaps.get(side, 5) < 1.0
            ):
                continue
            front = not rear and side == "front"
            target = (3.38 if shop else 2.83) if front else 4.0
            count = max(1, min(18, round(L / target)))
            if front:
                count = max(2, count)
            if L / count < 1.60:
                if front:
                    count = 1
                else:
                    continue
            step = L / count
            door_bay = 0 if s["kind"] == "row" else count // 2
            if not shop and count % 2 == 0 and seed % 2:
                door_bay = 0
            for j in range(count):
                u = (j + 0.5) * step
                if not rear and wing and side == "back" and a - 1.0 <= u <= a + b + 1.0:
                    continue
                for level in range(1 if rear else levels):
                    isdoor = front and level == 0 and j == door_bay
                    display = front and level == 0 and shop and not isdoor
                    sill = (
                        deck + 0.066
                        if isdoor
                        else deck + level * storey + (0.39 if display else 0.75)
                    )
                    if not isdoor and level == 0:
                        sill = max(sill, (min(high, 0.22) if front else high) + 0.22)
                    lintel = min(deck + (level + 1) * storey, v["h"] + deck) - 0.38
                    h = (
                        2.20
                        if isdoor
                        else min(lintel - sill, 2.18 if display else 1.65)
                    )
                    if h < 0.86:
                        continue
                    key = f"b{j}_l{level}"
                    size = (
                        1.00
                        if isdoor
                        else min(
                            step - 0.68,
                            3.15 if display else (1.04, 1.12, 1.24)[seed % 3],
                        )
                    )
                    p = {
                        "id": key,
                        "side": side,
                        "type": "door" if isdoor else "window",
                        "w": size,
                        "h": h,
                        "u": u,
                        "z": sill,
                    }
                    v["openings"].append(p)
                    tag = f"{name}/{side}/opening/{key}"
                    if isdoor:
                        door_u = u
                        if shop or seed % 4 == 1:
                            p["paint"] = {"door": "iron"}
                    elif display:
                        replacement[tag] = ("r9_display", (size / 2.4, 1, h / 2.18))
                        if clear >= 0.84 and sill + h + 0.53 < lintel + 0.38:
                            add(
                                "awning/" + key,
                                "r9_awning",
                                (u - size / 2 - 0.125, 0, sill + h + 0.19),
                                ((size + 0.25) / 2.5, 1, 1),
                                paint={"door": "iron"} if seed % 2 else {},
                            )
                    elif not front or seed % 2:
                        replacement[tag] = ("r9_sash", (size / 1.12, 1, h / 1.65))
                    if (
                        front
                        and not shop
                        and not isdoor
                        and step - size > 1.25
                        and seed % 3 != 0
                    ):
                        for label, pos in (
                            ("L", u - size / 2 - 0.51),
                            ("R", u + size / 2 + 0.12),
                        ):
                            add(
                                f"shutter/{key}/{label}",
                                "r9_shutter",
                                (pos, 0, sill),
                                (1, 1, h / 1.65),
                            )
    for p in layout({"id": site, "volumes": volumes}, TILE):
        key = p["id"].removeprefix(site + "/")
        if (
            "/step/" in key
            or key == "wing/roof/cap"
            or (roof == "hip" and key == "body/roof/cap")
        ):
            continue
        if key.startswith("wing/front/") or key == "wing/right/corner":
            # Main rear wall owns the closed joint. Keep both exposed rear corners.
            continue
        if key in replacement:
            p["mesh"], p["scale"] = replacement[key]
        p["solid"] = p["mesh"] not in ("molding", "barge") or key.endswith("/roof/cap")
        if p["id"] in objs:
            raise ValueError(key)
        objs[p["id"]] = p
    if roof == "hip":
        long, short = max(w, d), min(w, d)
        loc, yaw = ((-0.18, -0.18, top), 0) if w >= d else ((w + 0.18, -0.18, top), 90)
        add(
            "body/hip",
            "r9_hip",
            loc,
            ((long + 0.36) / 12, (short + 0.36) / 8, rise / 2.45),
            yaw,
            solid=True,
        )
    if roof == "flat":
        height = 0.39 if shop or s["kind"] == "row" else 0.22
        box("parapet", (0, -0.025, top - 0.01), (w, 0.25, height), "stone")
        box(
            "coping",
            (-0.04, -0.055, top + height - 0.01),
            (w + 0.08, 0.31, 0.065),
            "iron",
        )
        if shop or s["kind"] == "row":
            n = max(1, round(w / 3))
            for j in range(n):
                add(
                    f"cornice/{j}",
                    "r9_cornice",
                    (j * w / n, 0, top - 0.115),
                    (w / n / 3, 1, 1),
                )
    if roof.startswith("gable") and rise >= 1.05:
        loc, yaw = (
            ((w / 2, 0, top + 0.13), 0)
            if roof == "gable_y"
            else ((w, d / 2, top + 0.13), 90)
        )
        add("attic/vent", "r9_vent", loc, yaw=yaw)
    if abs(door_u - s["door_u"]) > 0.005:
        raise ValueError("Resample this entrance grade: " + site)
    if porch:
        full = seed % 3 != 1 and w <= 14
        left = 0.14 if full else max(0.06, door_u - 1.23)
        right = w - 0.14 if full else min(w - 0.06, door_u + 1.23)
        width = right - left
        depth = 1.48 if full else 1.12
        box("landing", (left, -depth, low), (width, depth, deck - low), "stone", True)
        box(
            "tread",
            (door_u - 0.765, -depth - 0.31, low),
            (1.53, 0.31, deck - 0.1625 - low),
            "stone",
            True,
        )
        add(
            "porch/roof",
            "r9_porch_roof",
            (left - 0.065, -depth - 0.055, deck + 2.665),
            (width + 0.13, depth + 0.06, 1),
            solid=True,
        )
        n = max(1, round(width / 2.8))
        for j in range(n + 1):
            pos = left + 0.145 + (width - 0.29) * j / n
            if abs(pos - door_u) < 0.80:
                continue
            add(
                f"porch/post/{j}",
                "r9_post",
                (pos, -depth + 0.13, deck),
                (1, 1, 2.47 / 2.40),
                solid=True,
            )
    elif clear > 0.42:
        box(
            "stoop",
            (door_u - 0.68, -0.39, low),
            (1.36, 0.39, deck - low),
            "stone",
            True,
        )
        if clear > 1.1 and not shop and top > 3.10 and (seed // 5) % 2:
            add("entry/hood", "r9_hood", (door_u, 0, deck + 2.43))
    return list(objs.values()), {
        "roof": roof,
        "rise": rise,
        "finish": finish,
        "levels": levels,
        "deck": deck,
        "door_u": door_u,
        "porch": porch,
        "seed": seed,
        "wing": bool(wing),
    }


def world(s, p):
    """Unedited density equivalents follow the same library in a disposable transfer."""
    p = p.copy()
    p["loc"] = transform(p["loc"], s["loc"], s["yaw"])
    p["yaw"] = (p["yaw"] + s["yaw"]) % 360
    if "wall_uv" in p:
        p["wall_uv"] = wall_uv(
            p["loc"], p["yaw"], p["scale"], TILE[p["overrides"]["cream"][2:]]
        )
    return p
