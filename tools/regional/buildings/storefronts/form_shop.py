"""Square display cases and one glazed vestibule, optionally beside a separate door.

The recess depth is always measured from the straight street line to the back
wall. Only the leaf, sash and glazing sit farther in, inside their own frames.
"""

import math

if __package__:
    from .sites import grade
else:
    from sites import grade


def require(valid, message):
    if not valid:
        raise ValueError(message)


def layout(f, profile):
    e = {"leaves": 1, "door_height": 2.24, "transom": True}
    e.update(profile.get("entry", {}))
    mapped = f.site["entry"]
    if mapped:
        l, r, d = mapped
        dims = {"center": (l + r) / 2, "width": r - l, "depth": d}
        for name, value in dims.items():
            require(
                name not in e or abs(e[name] - value) < 0.001,
                "Conflicting mapped " + name,
            )
        e.update(dims)
        expected = [(l, 0), (l, d), (r, d), (r, 0)]
        require(
            all(
                math.dist(a, b) < 0.001 for a, b in zip(f.site["footprint"][1:5], expected, strict=True)
            ),
            "Entry and mapped notch disagree",
        )
    else:
        e.setdefault("center", f.width / 2)
        e.setdefault("width", 2.15)
        e.setdefault("depth", 1.32)
        l, r = (e["center"] + k * e["width"] / 2 for k in (-1, 1))
        require(
            math.dist(f.site["footprint"][1], (f.width, 0)) < 0.001,
            "Mapped street return requires an entry",
        )
    require(
        0.55 <= e["depth"] <= 2.4 and type(e["leaves"]) is int and e["leaves"] in (1, 2),
        "Unsupported vestibule",
    )
    e.setdefault("leaf_width", 0.97 if e["leaves"] == 1 else 0.82)
    require(0.72 <= e["leaf_width"] <= 1.20, "Invalid leaf width")
    e.update(left=l, right=r, mapped=bool(mapped))
    display = {"base": 0.48, "head": 2.9, "panes": 1, "transom": True}
    display.update(profile.get("display", {}))
    base, head = display["base"], display["head"]
    require(
        0.30 <= base <= 1.20
        and 1.99 <= e["door_height"] <= head - 0.22
        and head <= f.site["floors"][0]["top"] - 0.06,
        "Vertical shop clearances",
    )
    require(type(display["panes"]) is int and 1 <= display["panes"] <= 5, "Pane count")
    require(all(type(q["transom"]) is bool for q in (e, display)), "Transom must be boolean")
    display.setdefault("rail", e["door_height"] + 0.096)
    display.setdefault("transom_pitch", 0.61)
    display.setdefault("span_entry", False)
    display.setdefault("brick_base", False)
    display.setdefault("brick_pier", display["brick_base"])
    display.setdefault("backing", 0)
    require(0.14 <= display["transom_pitch"] <= 1.3, "Transom pitch")
    require(not display["span_entry"] or display["transom"], "Entry band without a transom")
    e["head"] = display["rail"] - 0.035 if display["span_entry"] else head
    require(
        e["head"] >= e["door_height"] + (0.215 if e["transom"] else 0.12),
        "Transom or rear head too low",
    )
    require(
        not display["transom"] or base + 0.80 < display["rail"] < head - 0.16,
        "Transom height",
    )
    pier, band = profile.get("pier", 0.27), profile.get("fascia_height", 0.48)
    require(0.16 <= pier <= 0.85 and 0.24 <= band, "Pier or fascia size")
    upper = [q["sill"] for q in f.design["windows"] if q["side"] == "front"]
    require(head + band + 0.14 <= min(upper), "Fascia over first upper window")
    f.design.update(
        entry=e,
        display=display,
        service=profile.get("service"),
        steps=[],
        pier=pier,
        fascia_height=band,
    )


def landing(f, key, left, right, front, back):
    slab = f.bar(key, "stone", left, right, front, back, f.site["footing"], 0, solid=True)
    f.design["landings"].append(
        {
            "id": slab["id"],
            "left": left,
            "right": right,
            "front": front,
            "back": back,
            "z": 0,
        }
    )
    if "grade_mm" in f.site:
        samples = [left, (left + right) / 2, right]
        require(
            max(grade(f.site, x, y) for x in samples for y in (front, back)) < 0,
            "Grade reaches landing",
        )
        rise = max(-grade(f.site, x, front) for x in samples)
        if rise > 0.18:
            y, z = front - 0.32, -rise / 2
            require(
                max(z - grade(f.site, x, y) for x in samples) <= 0.18 and -z <= 0.18,
                "Landing needs a longer stair",
            )
            step = f.bar(
                key + "/step", "stone", left, right, y, front, f.site["footing"], z, solid=True
            )
            f.design["steps"].append(
                {"id": step["id"], "left": left, "right": right, "front": y, "back": front, "z": z}
            )


def case(f, name, start, end):
    """Keep the base, sill, glazing, rails and fanlights continuous around both turns."""
    spec = f.design["display"]
    w = math.dist(start, end)
    yaw = math.degrees(math.atan2(end[1] - start[1], end[0] - start[0]))
    require(w > 0.34, "Short display return")
    key = "shop/case/" + name
    f.design["cases"].append({"id": f.site["id"] + "/" + key, "start": start, "end": end})
    base, head, color = spec["base"], spec["head"], f.mat["trim"]
    turn = name.startswith("return")
    transom = spec["transom"] and not (turn and spec["span_entry"])
    if turn and spec["span_entry"]:
        head = f.design["entry"]["head"]
    glass_top = spec["rail"] - 0.035 if transom else head - 0.082
    n = 1 if turn else spec["panes"]
    require(w / n >= 0.30, "Narrow display panes")

    def part(tag, material, x0, x1, y0, y1, z0, z1, mesh="molding", solid=False):
        return f.bar(
            key + "/" + tag,
            material,
            x0,
            x1,
            y0,
            y1,
            z0,
            z1,
            origin=start,
            yaw=yaw,
            mesh=mesh,
            solid=solid,
        )

    if not spec["brick_base"]:
        part("foot", "stone", 0, w, 0.01, 0.15, f.site["footing"], 0, solid=True)
        part("base", f.mat["base"], 0, w, 0.013, 0.15, 0, base - 0.07, solid=True)
    part("sill", color, 0, w, -0.048, 0.155, base - 0.07, base, solid=True)
    part("head", color, 0, w, -0.017, 0.15, head - 0.082, head, solid=True)
    # The lower part of a light can have a pale privacy screen. The glass
    # is opaque in the kit, so use the projected colour of the backing there.
    backing = spec["backing"]
    require(0 <= backing < glass_top - base - 0.25, "Backing would hide the display")
    if backing:
        part("backing", f.mat["backing"], 0, w, 0.097, 0.12, base, base + backing, solid=True)
        if f.rich:
            for i, z in enumerate((base + 0.065, base + backing - 0.048)):
                part(f"backing/rail/{i}", color, 0, w, 0.082, 0.098, z, z + 0.027, "sf_bead")
            for i, x in enumerate((0.035, w - 0.055)):
                part(
                    f"backing/edge/{i}",
                    color,
                    x,
                    x + 0.02,
                    0.083,
                    0.097,
                    base + 0.092,
                    base + backing - 0.048,
                )
    part("glass", f.mat["glazing"], 0, w, 0.097, 0.12, base + backing, glass_top, solid=True)
    for j in range(1, n):
        x = j * w / n
        part(
            f"mullion/{j}",
            color,
            x - 0.019,
            x + 0.019,
            0.029,
            0.097,
            base + 0.023 if f.rich else base,
            glass_top,
        )
    if transom:
        part("rail", color, 0, w, -0.014, 0.15, glass_top, glass_top + 0.07)
        part(
            "transom",
            "reflect",
            0,
            w,
            0.097,
            0.12,
            glass_top + 0.07,
            head - 0.082,
            solid=True,
        )
        k = max(1, round(w / spec["transom_pitch"]))
        for j in range(1, k):
            x = j * w / k
            part(
                f"light/{j}",
                color,
                x - 0.016,
                x + 0.016,
                0.033,
                0.097,
                glass_top + 0.07,
                head - 0.082,
            )
    if f.rich:
        # A small frame casts a real shadow into the bevelled inset field.
        k = 0 if spec["brick_base"] else max(1, round(w / 1.14))
        for j in range(k):
            l, r = w * j / k + 0.047, w * (j + 1) / k - 0.047
            for side, x in enumerate((l, r - 0.027)):
                part(
                    f"apron/{j}/stile/{side}",
                    color,
                    x,
                    x + 0.027,
                    -0.008,
                    0.013,
                    0.06,
                    base - 0.123,
                )
            for side, z in enumerate((0.06, base - 0.15)):
                part(
                    f"apron/{j}/rail/{side}",
                    color,
                    l + 0.027,
                    r - 0.027,
                    -0.008,
                    0.013,
                    z,
                    z + 0.027,
                    "sf_bead",
                )
        if not spec["brick_base"]:
            part("toe", color, 0, w, -0.014, 0.013, 0, 0.047)
        part("drip", color, 0, w, -0.061, -0.048, base - 0.044, base - 0.01, "sf_bead")
        part("stop", color, 0, w, 0.042, 0.097, base, base + 0.023)
        part("cove", color, 0, w, -0.033, -0.017, head - 0.082, head - 0.037, "sf_ogee")


def display_run(f, left, right):
    e = f.design["entry"]
    l, r, d = e["left"], e["right"], e["depth"]
    h = f.design["display"]["head"]
    require(l - left > 0.91 and right - r > 0.91, "Entry collides with shop piers")
    if f.design["display"]["brick_base"]:
        # Carry every course around the corner, including the width of the post.
        for name, pt, yaw, w in (
            ("left", (left, 0), 0, l - left),
            ("right", (r, 0), 0, right - r),
            ("return_left", (l, 0), 90, d),
            ("return_right", (r, d), -90, d),
        ):
            f.panel(
                "shop/case/" + name + "/base",
                pt,
                yaw,
                0,
                w,
                f.site["footing"],
                f.design["display"]["base"] - 0.07,
                f.mat["front"],
            )
    for name, a, b in (
        ("left", (left + 0.071, 0), (l - 0.15, 0)),
        ("return_left", (l, 0.15), (l, d - 0.065)),
        ("return_right", (r, d - 0.065), (r, 0.15)),
        ("right", (r + 0.15, 0), (right - 0.071, 0)),
    ):
        case(f, name, a, b)
    # Each corner occupies the full glazing depth in both directions.
    for name, x0, x1, y0, y1 in (
        ("left", left, left + 0.071, 0, 0.15),
        ("right", right - 0.071, right, 0, 0.15),
        ("outer_left", l - 0.15, l, 0, 0.15),
        ("outer_right", r, r + 0.15, 0, 0.15),
        ("inner_left", l - 0.15, l, d - 0.065, d),
        ("inner_right", r, r + 0.15, d - 0.065, d),
    ):
        tag = "shop/post/" + name
        top = e["head"] if name.startswith("inner") else h
        bottom = f.site["footing"]
        if f.design["display"]["brick_base"]:
            bottom = f.design["display"]["base"] - 0.07
        f.bar(tag, f.mat["trim"], x0, x1, y0, y1, bottom, top, solid=True)
        if f.rich and name.startswith("outer"):
            toe = max(0, bottom)
            f.bar(tag + "/nose", f.mat["trim"], x0, x1, -0.021, 0, toe + 0.073, top - 0.073)
            for i, z in enumerate((toe, top - 0.073)):
                f.bar(
                    f"{tag}/band/{i}",
                    f.mat["trim"],
                    x0,
                    x1,
                    -0.041,
                    0,
                    z,
                    z + 0.073,
                )


def entry(f):
    e = f.design["entry"]
    l, r, d, u = e["left"], e["right"], e["depth"], e["center"]
    w, leaves = e["leaf_width"], e["leaves"]
    spec, head = f.design["display"], e["head"]
    color = f.mat["trim"]
    x0, x1 = u - w * leaves / 2, u + w * leaves / 2
    sill, t = 0.022, 0.022 + e["door_height"]
    require(x0 - l >= 0.113, "Door wider than entry jambs")
    landing(f, "shop/landing", l, r, 0, d + 0.173)
    if spec["span_entry"]:
        # The strip crosses the mouth of the pocket, above the clear soffit.
        # A separate option governs the overlight on the rear door plane.
        tip = spec["head"]
        f.bar("shop/band/rail", color, l, r, -0.014, 0.15, head, head + 0.07)
        f.bar("shop/band/head", color, l, r, -0.017, 0.15, tip - 0.082, tip)
        f.bar("shop/band/transom", "reflect", l, r, 0.097, 0.12, head + 0.07, tip - 0.082, solid=True)
        count = max(1, round((r - l) / spec["transom_pitch"]))
        for j in range(1, count):
            x = l + (r - l) * j / count
            f.bar(
                f"shop/band/light/{j}",
                color,
                x - 0.016,
                x + 0.016,
                0.033,
                0.097,
                head + 0.07,
                tip - 0.082,
            )
    f.bar(
        "shop/soffit",
        color,
        l,
        r,
        0.15 if spec["span_entry"] else 0.012,
        d + 0.17,
        head,
        head + 0.059,
        solid=True,
    )

    def part(tag, mat, a, b, y0, y1, z0, z1, solid=False):
        f.bar("shop/entry/" + tag, mat, a, b, d + y0, d + y1, z0, z1, solid=solid)

    part("threshold", "zinc", x0, x1, -0.112, 0.17, 0, sill, True)
    part("head", color, l, r, 0, 0.17, t, t + 0.089, True)
    for name, a, b in (("left", l, x0), ("right", x1, r)):
        if b - a < 0.26:
            part("stile/" + name, color, a, b, 0, 0.17, 0, t, True)
        else:
            part("jamb/" + name, color, a, a + 0.075, 0, 0.17, 0, t, True)
            part("post/" + name, color, b - 0.075, b, 0, 0.17, 0, t, True)
            part(
                "kick/" + name,
                f.mat["leaf"] if spec["brick_base"] else f.mat["base"],
                a + 0.075,
                b - 0.075,
                0.02,
                0.16,
                0,
                0.225,
                True,
            )
            part("rail/" + name, color, a + 0.075, b - 0.075, -0.008, 0.17, 0.225, 0.279)
            part(
                "sidelight/" + name,
                f.mat["glazing"],
                a + 0.075,
                b - 0.075,
                0.119,
                0.138,
                0.279,
                t,
                True,
            )
    if e["transom"]:
        part("lintel", color, l, r, 0, 0.17, head - 0.06, head)
        for i, x in enumerate((l, r - 0.06)):
            part(f"light/jamb/{i}", color, x, x + 0.06, 0, 0.17, t + 0.089, head - 0.06)
        part(
            "transom",
            "reflect",
            l + 0.06,
            r - 0.06,
            0.114,
            0.136,
            t + 0.089,
            head - 0.06,
            True,
        )
        for j, x in enumerate((x0 - 0.0375, x1 + 0.0375)):
            if x0 - l > 0.17:
                part(
                    f"light/mullion/{j}",
                    color,
                    x - 0.021,
                    x + 0.021,
                    0.042,
                    0.114,
                    t + 0.089,
                    head - 0.06,
                )
    else:
        part("panel", f.mat["fascia"], l, r, 0, 0.16, t + 0.089, head, True)
    for i in range(leaves):
        x = x0 + i * w
        f.put(
            f"shop/entry/leaf/{i}",
            "sf_leaf",
            (x, d + 0.095, sill),
            (w, 1, e["door_height"]),
            paint={"door": f.mat["leaf"], "glass": f.mat["glazing"]},
            solid=True,
        )
        handle = x + (0.952 if i == 0 else 0.048) * w
        if f.rich:
            f.put(f"shop/entry/pull/{i}", "sf_pull", (handle, d + 0.095, 0.90))
            part(
                f"kickplate/{i}",
                "brass",
                x + 0.023,
                x + w - 0.023,
                0.09,
                0.095,
                0.041,
                0.138,
            )
            for j, z in enumerate((0.067, 0.181)):
                z = sill + z * e["door_height"]
                part(
                    f"leaf_bead/{i}/{j}",
                    f.mat["leaf"],
                    x + w * 0.107,
                    x + w * 0.893,
                    0.092,
                    0.109,
                    z,
                    z + 0.028,
                )
        else:
            part(
                f"pull/{i}",
                "brass",
                handle - 0.016,
                handle + 0.016,
                0.039,
                0.095,
                0.90,
                1.15,
            )


def service(f, left, right):
    """Separate keyed access, kept outside the shop vestibule and its landing."""
    s = f.design["service"]
    if s is None:
        return left, right
    u, w, h = s["center"], s["width"], s["height"]
    head, trim = f.design["display"]["head"], f.mat["trim"]
    a, b = u - w / 2, u + w / 2
    require(0.82 <= w <= 1.38 and 2 <= h < head - 0.34, "Service opening")
    if u < f.design["entry"]["center"]:
        require(a >= left - 0.005, "Service door in left pier")
        l, r = left, b + left
        left = r
    else:
        require(b <= right + 0.005, "Service door in right pier")
        l, r = a - left, right
        right = l
    for i, (x, y) in enumerate(((l, a), (b, r))):
        if y - x > 0.001:
            f.bar(
                f"shop/service/jamb/{i}",
                trim,
                x,
                y,
                0,
                0.18,
                f.site["footing"],
                head,
                solid=True,
            )
    landing(f, "shop/service/landing", a - 0.12 * w, b + 0.12 * w, -0.56, 0.18)
    sill = 0.066 * h / 2.2
    f.put(
        "shop/service/door",
        "fitted_door",
        (u, 0, sill),
        (w, 1, h / 2.2),
        paint={"door": f.mat["service"], "terra": f.mat["service"], "trim": trim},
        solid=True,
    )
    t = sill + h + 0.14 * h / 2.2
    if s.get("transom", True):
        f.bar("shop/service/top", trim, a, b, 0, 0.18, head - 0.06, head)
        for i, x in enumerate((a, b - 0.052)):
            f.bar(f"shop/service/stile/{i}", trim, x, x + 0.052, 0, 0.18, t, head - 0.06)
        f.bar(
            "shop/service/transom",
            "reflect",
            a + 0.052,
            b - 0.052,
            0.11,
            0.14,
            t,
            head - 0.06,
            solid=True,
        )
    else:
        f.bar("shop/service/panel", f.mat["fascia"], a, b, 0, 0.18, t, head, solid=True)
    return left, right


def shop(f, profile):
    layout(f, profile)
    pier, head = f.design["pier"], f.design["display"]["head"]
    w, trim = f.width, f.mat["trim"]
    left, right = service(f, pier, w - pier)
    display_run(f, left, right)
    entry(f)
    band = head + f.design["fascia_height"]
    # Close the entire street wall at the soffit, above the shop and its pocket.
    f.panel("shop/wall", (0, 0), 0, 0, w, head, f.site["floors"][0]["top"], f.mat["front"])
    for i, x in enumerate((0, w - pier)):
        tag = f"shop/pier/{i}"
        if f.design["display"]["brick_pier"]:
            f.panel(tag, (0, 0), 0, x, x + pier, f.site["footing"], head, f.mat["front"])
            continue
        f.bar(
            tag,
            f.mat["fascia"],
            x,
            x + pier,
            -0.047,
            0.17,
            f.site["footing"],
            head,
            solid=True,
        )
        f.bar(tag + "/foot", trim, x, x + pier, -0.091, -0.047, f.site["footing"], 0.24)
        if f.rich:
            f.bar(
                tag + "/cap",
                trim,
                x,
                x + pier,
                -0.134,
                -0.047,
                head - 0.124,
                head,
                mesh="sf_ogee",
            )
            f.bar(
                tag + "/base",
                trim,
                x,
                x + pier,
                -0.101,
                -0.047,
                0.24,
                0.301,
                mesh="sf_bead",
            )
            for j, s in enumerate((x + 0.027, x + pier - 0.049)):
                f.bar(
                    f"{tag}/fillet/{j}",
                    trim,
                    s,
                    s + 0.022,
                    -0.062,
                    -0.047,
                    0.301,
                    head - 0.124,
                )
    f.bar("shop/fascia", f.mat["fascia"], 0, w, -0.106, 0.012, head, band)
    f.bar("shop/fascia/cap", trim, 0, w, -0.175, -0.106, band - 0.075, band)
    f.bar("shop/fascia/bed", trim, 0, w, -0.137, -0.106, head, head + 0.054)
    if f.rich:
        f.bar(
            "shop/fascia/cyma",
            trim,
            0,
            w,
            -0.171,
            -0.106,
            band - 0.144,
            band - 0.075,
            mesh="sf_ogee",
        )
        f.bar("shop/fascia/flashing", "zinc", 0, w, -0.191, 0.01, band, band + 0.018)
        f.bar(
            "shop/fascia/bead",
            trim,
            0,
            w,
            -0.123,
            -0.106,
            head + 0.054,
            head + 0.084,
            mesh="sf_bead",
        )
