"""Variable residential bays on the street, around a return or under an inset porch."""

import math

from residential import joinery
from storefronts import form
from storefronts.form import require


def _clear(site, loc, yaw, width):
    """Keep side openings clear over their whole width, including angled party walls."""
    for other in site["neighbors"]:
        ring = [
            form.transform((*p, 0), (0, 0, 0), -yaw)
            for p in [(x - loc[0], y - loc[1]) for x, y in other["footprint"]]
        ]
        limit = width / 2 + 0.075
        for (a, b, _), (x, y, _) in form.edges(ring):
            lo, hi = 0, 1
            for u, v, m, n in ((a, x, -limit, limit), (b, y, -2.2, 0.025)):
                delta = v - u
                if abs(delta) < 1e-8:
                    if not m <= u <= n:
                        hi = -1
                else:
                    begin, end = sorted(((m - u) / delta, (n - u) / delta))
                    lo, hi = max(lo, begin), min(hi, end)
            require(hi < lo, f"Insufficient clearance at {loc} beside {other['id']}")


def _opening(f, cfg, edge, k, a, b, pattern, level, pos, kind, front):
    yaw = form.direction(a, b)
    key = f"wall/{edge}/{level}/{k}"
    z = pattern["bottom"]
    mat = f.mat["trim"]
    base = pattern.get("sill", 0) + z
    members = []
    if kind in ("door", "balcony", "side_door"):
        door = dict(cfg["door"])
        if kind != "door":
            door = {
                "top": 2.20,
                "width": 1.10 if kind == "side_door" else 1.26,
                "panes": 2,
                "color": "trim",
            }
        w, bottom, top = door["width"], z, z + door["top"]
        members.append((w, bottom, top, door))
        heads = door.get("head", False)
    else:
        require(kind in ("window", "paired", "triplet"), f"Unknown grouping {kind}")
        w = pattern["width"]
        top = base + pattern["height"]
        heads = pattern.get("heads", False)
        wing = pattern.get("wing", w)
        if kind == "triplet":
            members.append((wing, base, top - 0.18, None))
        members.append((w, base, top, None))
        if kind != "window":
            members.append((wing, base, top - (0.18 if kind == "triplet" else 0), None))
    spacing = pattern.get("pair_space", 0.145)
    size = sum(m[0] for m in members) + (len(members) - 1) * spacing
    start = pos - size / 2
    end = pos + size / 2
    if not front:
        _clear(f.site, form.transform((pos, 0, z), (*a, 0), yaw), yaw, size)
    cuts = []

    def line(name, l, r, d, s, t, finish=mat):
        f.bar(key + "/" + name, finish, l, r, -d, 0.006, s, t, origin=a, yaw=yaw)

    for j, (width, sill, head, leaf) in enumerate(members):
        l, r = start, start + width
        u = (l + r) / 2
        point = form.transform((u, 0, sill), (*a, 0), yaw)
        tag = key + f"/{j}"
        if leaf:
            obj = joinery.entry(f, tag, point, yaw, leaf)
        else:
            obj = joinery.sash(
                f,
                tag,
                point,
                yaw,
                width,
                head - sill,
                pattern["pattern"],
                len(members) > 1,
            )
        frame = {
            "id": obj["id"],
            "kind": kind,
            "loc": point,
            "width": width,
            "height": head - sill,
            "level": level,
            "yaw": obj["yaw"],
            "side": form.side(a, b),
        }
        f.design["doors" if leaf else "windows"].append(frame)
        cuts.append((l, r, sill, head))
        jamb = min(0.069, spacing / 2 - 0.003)
        # Full returns belong to the leaf or sash. Only the weather casing projects.
        if leaf or len(members) > 1 or not f.rich:
            line(f"{j}/left", l - jamb, l, 0.029, sill, head)
            line(f"{j}/right", r, r + jamb, 0.029, sill, head)
            line(f"{j}/head", l - jamb, r + jamb, 0.034, head, head + 0.073)
        if f.rich and not heads:
            # Keep both small members independent beneath a raised centre sash.
            line(
                f"{j}/drip",
                l - jamb - 0.004,
                r + jamb + 0.004,
                0.061,
                head + 0.057,
                head + 0.097,
            )
        start = r + spacing
    if heads:
        left = pos - size / 2 - 0.14
        line("lintel", left, end + 0.14, 0.087, top + 0.068, top + 0.229)
        if f.rich:
            line("cap", left - 0.028, end + 0.168, 0.113, top + 0.229, top + 0.263)
            line("bed", left + 0.033, end + 0.107, 0.098, top + 0.057, top + 0.085)
    return cuts


def _wall(f, cfg, edge, a, b, spec, front=False):
    yaw, span, name = form.direction(a, b), math.dist(a, b), form.side(a, b)
    finish = f.mat[name]
    levels = cfg["levels"]
    base = f"wall/{edge}"
    for n, layer in enumerate(levels):
        low = layer["bottom"] if n else -0.03
        high = cfg["eave"] if n == len(levels) - 1 else levels[n + 1]["bottom"]
        require(high - low > 2.42, "Floor is too short")
        info = {**layer, **spec}
        if front:
            row = [
                (kind, (x - a[0]) * span / (b[0] - a[0]))
                for kind, x in layer["row"]
                if a[0] <= x < b[0]
            ]
        else:
            row = [
                ("window", u * span) for u in spec.get("rows", [[] for _ in levels])[n]
            ]
            if not n and "door" in spec:
                row.append(("side_door", spec["door"] * span))
        cuts = []
        for i, (kind, pos) in enumerate(row):
            cuts.extend(_opening(f, cfg, edge, i, a, b, info, n, pos, kind, front))
        start = 0
        for j, (l, r, s, t) in enumerate(sorted(cuts)):
            tag = f"{base}/{n}/surface/{j}"
            require(
                l >= start + 0.071 and r <= span - 0.07 and low <= s < t < high - 0.096,
                f"Misfit at {tag}",
            )
            f.panel(tag + "/pier", a, yaw, start, l, low, high, finish)
            if s > low:
                f.panel(tag + "/base", a, yaw, l, r, low, s, finish)
            f.panel(tag + "/head", a, yaw, l, r, t, high, finish)
            start = r
        f.panel(f"{base}/{n}/end", a, yaw, start, span, low, high, finish)
    eave = cfg["eave"]
    if finish not in ("limewash", "brick"):
        for i, u in enumerate((0, span - 0.108)):
            f.bar(
                f"{base}/quoin/{i}",
                f.mat["trim"],
                u,
                u + 0.108,
                -0.033,
                0.014,
                -0.03,
                eave,
                origin=a,
                yaw=yaw,
            )
    if front or finish not in ("limewash", "brick"):
        # At the notch, run each front course to the outside of its own return.
        joins_inset = edge == 0 and cfg["porch"].get("inset_left")
        f.bar(
            base + "/frieze",
            f.mat["cornice"],
            -0.051 if joins_inset else 0,
            span,
            -0.051,
            0.009,
            eave - 0.165,
            eave,
            origin=a,
            yaw=yaw,
        )
        if f.rich:
            f.bar(
                base + "/bead",
                f.mat["trim"],
                -0.076 if joins_inset else 0,
                span,
                -0.076,
                0.004,
                eave - 0.18,
                eave - 0.155,
                origin=a,
                yaw=yaw,
            )
            f.bar(
                base + "/crown",
                f.mat["trim"],
                -0.107 if joins_inset else 0,
                span,
                -0.107,
                0.01,
                eave - 0.071,
                eave,
                origin=a,
                yaw=yaw,
            )


def _balcony(f, cfg):
    b = cfg["balcony"]
    l, r, d, z, h = [b[k] for k in ("left", "right", "depth", "deck", "rail")]
    run = cfg["porch"]
    require(z > run["beam"] + 0.22 + run["rise"], "Porch roof above balcony")
    trim = f.mat["trim"]
    f.bar("balcony/deck", "greige", l, r, -d, 0, z - 0.099, z)
    f.bar("balcony/skirt", trim, l, r, -d - 0.02, -d + 0.06, z - 0.287, z - 0.062)
    f.bar("balcony/side", trim, l, l + 0.087, -d, 0, z - 0.64, z - 0.09)
    for i, (a, yaw, size) in enumerate([((l, -d), 0, r - l), ((l, 0), -90, d)]):

        def bar(tag, mat, x0, x1, w, z0, z1, i=i, a=a, yaw=yaw):
            f.bar(
                f"balcony/{i}/{tag}",
                mat,
                x0,
                x1,
                -w / 2,
                w / 2,
                z + z0,
                z + z1,
                origin=a,
                yaw=yaw,
            )

        for m, s in enumerate((0, (r - l) / 2, size) if i == 0 else (0,)):
            bar(f"newel/{m}", trim, s - 0.072, s + 0.072, 0.144, 0, h + 0.048)
        bar("rail", trim, 0.04, size - 0.04, 0.106, h - 0.083, h)
        bar("base", trim, 0.05, size - 0.05, 0.092, 0.067, 0.147)
        count = round(size / 0.156)
        for j in range(1, count):
            if i == 0 and abs(j / count - 0.5) < 0.018:
                continue
            s = size * j / count
            bar(f"spindle/{j}", trim, s - 0.021, s + 0.021, 0.043, 0.147, h - 0.083)
        if f.rich:
            bar("bead", trim, 0, size, 0.122, h, h + 0.025)


def add(f, cfg):
    f.design["doors"] = []
    del f.design["cases"]
    ring = f.site["envelope"]
    sides = {s["edge"]: s for s in cfg.get("sides", [])}
    require(
        len(sides) == len(cfg.get("sides", []))
        and all(0 <= i < len(ring) for i in sides)
        and all(
            len(s.get("rows", cfg["levels"])) == len(cfg["levels"])
            for s in sides.values()
        ),
        "Check side wall indices and rows per floor",
    )
    cover = cfg["porch"]
    inset = cover.get("inset_left")
    for i, (a, b) in enumerate(form.edges(ring)):
        if inset and not i:
            u = cover["inset_end"]
            _wall(f, cfg, "inset", [0, inset], [u, inset], {}, True)
            _wall(f, cfg, "return", [u, inset], [u, 0], {})
            a = [u, 0]
        if inset and i == len(ring) - 1:
            b = [0, inset]
        front = form.side(a, b) == "front" and max(a[1], b[1]) <= 0.03
        require(not front or i not in sides, "Street bays belong to the main elevation")
        _wall(f, cfg, i, a, b, sides.get(i, {}), front)
    if "balcony" in cfg:
        _balcony(f, cfg)
    require(
        sum(d["kind"] == "door" for d in f.design["doors"]) == 1,
        "Missing front entrance",
    )
