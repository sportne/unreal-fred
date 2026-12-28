"""Street-side shop assemblies for the offline R11 design trial.

The caller establishes use and supplies an intact screened draft. Nothing here
identifies a tenant. All dimensions are estimates in metres. Local +X is right
as seen from the sidewalk, +Y runs into the store, Z starts at the deck.
"""

import math
import sys
from copy import deepcopy
from itertools import pairwise
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "r11"))
import experiment as exp

# isort: split
from facade_parts import TILE, _at, _clearance, _local, _paint, _panels, _strip
from finishes import COL
from inspect_fit import axes, inspect_fit, intersects, stock
from inventory import require


class Front:
    """Emit standard kit placements. Never place a face across a display."""

    def __init__(self, wall, root, finish):
        self.wall, self.root, self.finish = wall, root, finish
        self.rows = []

    def put(self, tag, mesh, loc, scale, paint=None, yaw=0):
        require(min(scale) > 0, "negative or zero span " + tag)
        row = dict(id=f"{self.root}/shop/{tag}", site=self.wall["site"], mesh=mesh,
                   loc=_at(self.wall, *loc), scale=list(scale), overrides=paint or {},
                   solid=False, yaw=(self.wall["yaw"] + yaw) % 360)
        self.rows.append(row)
        return row

    def panel(self, tag, l, r, z, t, y=0):
        p = self.put(tag, "wall_unit", (l, y, z), (r - l, 1, t - z))
        p.update(_paint(p, self.finish), solid=True)

    def bar(self, tag, mat, l, r, y, back, z, t):
        self.put(tag, "molding", (l, y, z), (r - l, back - y, t - z), {"trim": mat})


def _fit(record, rows, f, u, cues):
    """Find one uninterrupted frontage including the existing approach."""
    wall, plan = f.wall, record["plan"]
    width = wall["scale"][0]
    clear = _clearance(plan, rows, exp.shape(record["neighbors"]))
    require(plan["front"] not in plan.get("suppress", ()), "suppressed frontage")
    require(clear(wall, u - 0.65, u + 0.65), "blocked approach")

    def extent(limit):
        x = limit
        while abs(x - u) > 0.65:
            if clear(wall, min(x, u), max(x, u)):
                return x
            x += math.copysign(0.15, u - x)
        return u + math.copysign(0.65, limit - u)

    # The five measured shop widths span 6.8–8.3 m. Bound a single unit
    # around the door on compound fronts, keeping the other openings intact.
    wide = width > 12 or max(width - u, u) > 7.3
    reach = 4.35 if wide else width
    a, b = extent(max(0.30, u - reach)), extent(min(width - 0.30, u + reach))
    partial = wide or a > 0.31 or b < width - 0.31
    if partial:
        for p in rows:
            if p["id"].startswith(f.root + "/opening/") and p["id"].endswith("_l0"):
                x = _local(wall, p)[0]
                if x <= a:
                    a = max(a, x + 0.99)
                if x >= b:
                    b = min(b, x - 0.99)
    require(b - a > 2.38, "no room for display and door")
    small, large = sorted((u - a, b - u))
    require(small >= 0.649 and large >= 1.30, "narrow display")
    # Geometry-based defaults, independent of parcel identifier or place name.
    kind = ("flush" if small < 1.08 else "square" if small < 2.12 else
            "stepped" if small > 2.95 and cues.get("base", 0) > 0.9 else "splayed")
    kind = cues.get("entry", kind)
    default = {"flush": (0, 0), "square": (0.77, 0), "stepped": (1.54, 0.73),
               "island": (1.16, 0.17), "splayed": (1.16, 0.51)}
    require(kind in default, "unknown entrance")
    d, s = default[kind]
    depth, splay = cues.get("depth", d), cues.get("splay", s)
    require((depth == 0 if kind == "flush" else 0.42 <= depth <= 1.9), "entrance depth")
    require(0 <= splay <= 1.30 and (not splay or s), "invalid turn width")
    half = min(cues.get("door_width", 1.42) / 2, small, large - 0.60)
    require(0.649 <= half <= 1.25, "unsupported door surround")
    l, r = u - half, u + half
    # If one flank barely fits, let its end pier meet the door jamb.
    if l - a < 0.38:
        a = l
    if b - r < 0.38:
        b = r
    splay = max(0, min(splay, l - a - 0.34, b - r - 0.34))
    require(kind != "stepped" or (splay >= 0.30 and depth >= 0.97), "tight stepped entry")
    cuts = [(l, r)]
    if kind == "island":
        cuts = sorted([(l, r), (width - r, width - l)])
        require(cuts[0][0] - a > splay + 0.32 and b - cuts[1][1] > splay + 0.32
                and cuts[1][0] - cuts[0][1] > 2 * splay + 0.55, "no room for island")
    # Check the full recess against actual base rectangles. A skewed or shallow
    # return can sever the back even with an unobstructed approach from outside.
    body = exp.sh.union_all([_strip(p, 0, p["scale"][0], 0, p["scale"][1])
                             for p in rows if "/base/" in p["id"]]).buffer(0.0001)
    for x, end in cuts:
        require(body.covers(_strip(wall, x - splay - 0.16, end + splay + 0.16,
                                   0.001, depth + 0.24)), "recess crosses body")
    return dict(entry=kind, depth=depth, splay=splay, left=a, right=b, door=[l, r],
                cuts=cuts, partial=partial)


def _runs(fit):
    """Walk left to right. Consecutive vertices also describe the exact returns."""
    a, b, d, s = (fit[k] for k in ("left", "right", "depth", "splay"))
    pieces = [[(a, 0)]]
    for l, r in fit["cuts"]:
        pieces[-1].append((l - s, 0))
        if fit["entry"] == "stepped":
            pieces[-1].extend([(l - s, 0.70 * d), (l, 0.70 * d)])
        pieces[-1].append((l, d))
        if [l, r] != fit["door"]:
            # The second pocket of a twin frontage is a fixed display. Never
            # create a second entrance without a verified landing and route.
            pieces[-1].append((r, d))
        else:
            pieces.append([(r, d)])
        if fit["entry"] == "stepped":
            pieces[-1].extend([(r, 0.70 * d), (r + s, 0.70 * d)])
        pieces[-1].append((r + s, 0))
    pieces[-1].append((b, 0))
    return [(p, q) for line in pieces for p, q in pairwise(line) if math.dist(p, q) > 0.001]


def _stock_case(f, i, x, w, spec):
    """Break up wide one-storey runs with full R9 transomed window inserts."""
    trim, skirt, h, z = (spec[k] for k in ("trim", "skirt", "head", "base"))
    count = math.ceil(w / 3.40)
    pitch = w / count
    for j in range(count):
        tag = f"case/{i}/{j}/"
        a, b = x + j * pitch, x + (j + 1) * pitch
        l, r, t = a + 0.18, b - 0.18, h - 0.123
        f.panel(tag + "base", a, b, 0, z)
        f.panel(tag + "head", a, b, t, h)
        f.panel(tag + "left", a, l, z, t)
        f.panel(tag + "right", r, b, z, t)
        f.put(tag + "display", "r9_display", ((l + r) / 2, 0, z),
              ((r - l) / 2.40, 1, (t - z) / 2.18), {"iron": trim, "stone": trim})
        f.bar(tag + "plinth", skirt, a, b, -0.029, 0.013, 0, z - 0.062)
        f.bar(tag + "rim", trim, a + 0.068, b - 0.068, -0.044, -0.017, 0.053, z - 0.109)
        f.bar(tag + "field", skirt, a + 0.10, b - 0.10, -0.054, -0.026, 0.08, z - 0.14)


def _case(f, i, run, spec):
    """Profiled cabinet, inset glass and continuous wood or metal returns."""
    (x, y), (end, back) = run
    w = math.dist(*run)
    if spec["stock_bays"] and y == back == 0 and w >= 1.02:
        _stock_case(f, i, x, w, spec)
        return
    dx, dy = (end - x) / w, (back - y) / w
    yaw = math.degrees(math.atan2(dy, dx))
    trim, skirt, h, z = (spec[k] for k in ("trim", "skirt", "head", "base"))

    def bar(tag, mat, l, r, a, b, bottom, top):
        pos = x + dx * l - dy * a, y + dy * l + dx * a, bottom
        f.put(f"case/{i}/{tag}", "molding", pos, (r - l, b - a, top - bottom),
              {"trim": mat}, yaw)

    # Glass, unlike a painted wall, begins behind both rails and the jambs.
    # Corner posts close the joint even between two right-angle returns.
    if skirt == "brick":
        # Never stretch a unit-cube UV island into a whole masonry course.
        bar("plinth", "stone", 0, w, 0.002, 0.153, 0, z - 0.06)
        panel = f.put(f"case/{i}/brick", "wall_unit", (x, y, 0), (w, 1, z - 0.06), yaw=yaw)
        panel.update(_paint(panel, "brick"))
    else:
        bar("plinth", skirt, 0, w, -0.012, 0.153, 0, z - 0.06)
    bar("sill", trim, 0, w, -0.066, 0.16, z - 0.06, z)
    bar("head", trim, 0, w, -0.028, 0.16, h - 0.08, h)
    for side, u in (("left", 0), ("right", w - 0.043)):
        bar("return/" + side, trim, u, u + 0.043, -0.01, 0.154, z, h - 0.08)
    transom = spec["transom"] and h - z > 1.60
    t = max(2.12, h - 0.52) if transom else h - 0.08
    bar("glass", "glass" if transom else "reflect", 0, w, 0.094, 0.122, z, t)
    if transom:
        bar("fanlight", "reflect", 0, w, 0.094, 0.122, t, h - 0.08)
        bar("rail", trim, 0, w, -0.025, 0.139, t - 0.034, t + 0.034)
        n = max(1, round(w / 0.66))
        for j in range(1, n):
            c = j * w / n
            bar(f"light/{j}", trim, c - 0.015, c + 0.015, 0.037, 0.11, t, h - 0.08)
    grid = spec["grid"] and w > 0.9
    n = max(1, round(w / (0.64 if grid else 1.70)))
    for j in range(1, n):
        c = j * w / n
        bar(f"mullion/{j}", trim, c - 0.021, c + 0.021, 0.018, 0.115, z, t)
    if grid:
        for j in (1, 2):
            c = z + (t - z) * j / 3
            bar(f"cross/{j}", trim, 0, w, 0.029, 0.12, c - 0.014, c + 0.014)
    if w > 0.69 and skirt != "brick":
        count = max(1, round(w / 1.62))
        for j in range(count):
            p, q = j * w / count + 0.087, (j + 1) * w / count - 0.087
            bar(f"rim/{j}", trim, p, q, -0.031, -0.006, 0.054, z - 0.106)
            bar(f"field/{j}", skirt, p + 0.033, q - 0.033, -0.044, -0.025, 0.087, z - 0.14)


def _pocket(f, rows, door, spec):
    l, r = spec["door"]
    d, trim, h = spec["depth"], spec["trim"], spec["head"]
    u = (l + r) / 2
    a, b = u - 0.50, u + 0.50
    z = _local(f.wall, door)[2] + (0.003 if d else 0)
    t = z + 2.2
    # Four separate wall strips support the fitted door's own stock returns.
    # The aperture stays clear from the pavement through the new rear plane.
    f.panel("threshold", a, b, 0, z, d)
    f.panel("lintel", a, b, t, t + 0.14, d)
    for tag, x, y in (("left", a - 0.13, a), ("right", b, b + 0.13)):
        f.panel("jamb/" + tag, x, y, 0, t + 0.14, d)
        f.bar("reveal/" + tag, trim, x, y, d - 0.011, d + 0.143, 0, t + 0.14)
    for tag, x, y in (("left", l, a - 0.12), ("right", b + 0.12, r)):
        if y - x > 0.10:
            f.bar("sidelight/" + tag, "reflect", x, y, d + 0.05, d + 0.12, 0, t + 0.14)
            f.bar("kick/" + tag, trim, x, y, d - 0.01, d + 0.078, 0, 0.18)
        else:
            f.bar("stile/" + tag, trim, x, y, d - 0.015, d + 0.12, 0, t + 0.14)
    if h - t < 0.29:
        f.bar("frieze", trim, l, r, d - 0.025, d + 0.14, t + 0.14, h)
    else:
        f.bar("overlight", "reflect", l, r, d + 0.06, d + 0.11, t + 0.14, h)
        for tag, q in (("lower", t + 0.14), ("upper", h - 0.041)):
            f.bar("rail/" + tag, trim, l, r, d - 0.024, d + 0.137, q, q + 0.041)
    if h > t + 0.35:
        for j, x in enumerate((a, b)):
            f.bar(f"light/{j}", trim, x - 0.019, x + 0.019, d + 0.014, d + 0.081, t + 0.14, h)
    f.rows.append(dict(door, loc=_at(f.wall, u, d, z),
                       overrides={"door": spec["leaf"], "terra": spec["leaf"], "trim": trim}))
    if d:
        (landing,) = (p for p in rows if p["id"] == door["site"] + "/landing")
        start, y, bottom = _local(f.wall, landing)
        w, length, height = landing["scale"]
        require(abs(y + length) < 0.001 and start < a and start + w > b,
                "unmatched landing")
        # Extend only inwards. A 3 mm finish above the body base prevents
        # coplanar surfaces, leaving the outer tread alignment unchanged.
        floor = f.put("landing", "molding", (start, 0.001, bottom),
                      (w, d - 0.001, height + 0.003), {"trim": "stone"})
        floor["solid"] = True
        lx = min(x for x, _ in spec["cuts"]) - spec["splay"]
        rx = max(x for _, x in spec["cuts"]) + spec["splay"]
        f.bar("soffit", "trim", lx - 0.1, rx + 0.1, -0.032, d + 0.15, h, h + 0.07)


def _upper(f, spec, openings, top, cornice):
    """One rhythm for all upper floors. Preserve existing sill levels."""
    w = f.wall["scale"][0]
    head, crown = spec["head"], spec["crown"]
    a, b = spec["left"], spec["right"]
    upper = [p for p in openings if not p["id"].endswith("_l0")]
    for tag, l, r in (("left", 0, a), ("right", b, w)):
        retained = [p for p in openings if p["id"].endswith("_l0")
                    and l < _local(f.wall, p)[0] < r]
        if not retained:
            f.panel("pier/" + tag, l, r, 0, head)
            continue
        side = dict(f.wall, loc=_at(f.wall, l), scale=[r - l, 1, head])
        f.rows.extend(retained)
        # The flank is a lower strip of the same elevation, not a second
        # eave. Keep its panels under the shared wall/…/panel namespace.
        for p in _panels(f.root, side, retained, head):
            p["id"] = p["id"].replace("/panel/", f"/panel/flank-{tag}/")
            f.rows.append(_paint(p, f.finish))
    high = dict(f.wall, loc=_at(f.wall, 0, 0, head))
    if spec["partial"]:
        f.rows.extend(upper)
        f.rows.extend(_paint(p, f.finish) for p in _panels(f.root, high, upper, top - head))
        return
    lights = []
    trim = spec["upper_trim"]
    for level in sorted({p["id"].rsplit("_l", 1)[-1] for p in upper}):
        row = [p for p in upper if p["id"].endswith("_l" + level)]
        first = row[0]
        z = _local(f.wall, first)[2]
        n = spec["bays"] or len(row)
        pitch = (b - a + 0.36) / n
        require(1.31 < pitch < 8, "upper bay spacing")
        width = min(1.09, pitch - 0.42)
        for i in range(n):
            x = a - 0.18 + (i + 0.50) * pitch
            # The tall Caroline lights terminate below a narrow stepped relief.
            height = min(2.39, top - z - 0.73) if crown == "deco" else first["scale"][2] * 1.65
            index = f"{i}_l{level}"
            lights.append(dict(first, id=f"{f.root}/opening/shop{index}",
                               overrides={"trim": trim},
                               loc=_at(f.wall, x, 0, z), scale=[width / 1.12, 1, height / 1.65]))
            if crown == "lintel" and top - z - height > 0.56:
                for j, (off, projection) in enumerate(((0.095, 0.088), (0.19, 0.166))):
                    v = z + height + off
                    r = width / 2 + projection
                    f.bar(f"brow/{index}/{j}", trim, x - r, x + r,
                          -projection, 0.009, v, v + (0.10 if not j else 0.05))
            group = {"left": i < n // 2, "right": i >= n - n // 2,
                     "center": abs(i - (n - 1) / 2) <= 0.51}
            if crown == "deco" and group[spec["accent"]]:
                v = z + height + 0.13
                for j in range(-2, 3):
                    c = x + 0.194 * j
                    f.bar(f"flute/{index}/{j}", "navy", c - 0.066, c + 0.066,
                          -0.116, 0.01, v + abs(j) * 0.049, top - 0.085)
    f.rows.extend(lights)
    f.rows.extend(_paint(p, f.finish) for p in _panels(f.root, high, lights, top - head))
    if not cornice:
        return
    if crown == "deco":
        f.bar("coping/lip", "iron", 0, w, -0.18, 0.022, top - 0.059, top + 0.016)
        f.bar("coping/face", "navy", 0, w, -0.125, 0.016, top - 0.24, top - 0.059)
    elif crown == "dentil":
        count = max(1, round(w / 3.1))
        for j in range(count):
            f.put(f"cornice/{j}", "r9_cornice", (j * w / count, 0, top - 0.291),
                  (w / count / 3, 1.44, 1), {"stone": "trim"})
    else:
        f.bar("crown/bed", trim, 0, w, -0.133, 0.018, top - 0.228, top - 0.10)
        f.bar("crown/cap", trim, 0, w, -0.208, 0.018, top - 0.10, top - 0.036)
        f.bar("crown/lip", "zinc", 0, w, -0.24, 0.018, top - 0.036, top + 0.009)


def _band(f, spec, limit):
    h, a, b, trim, mat = (spec[k] for k in ("head", "left", "right", "trim", "fascia"))
    left, right = a - 0.18, b + 0.18
    # Terminate the band inside the party edges. Separate the face, bed and
    # drip by projection. Leave this estimated fascia free of invented text.
    f.bar("band", mat, left, right, -0.104, 0.014, h, limit)
    f.bar("bed", trim, left, right, -0.15, -0.085, h, h + 0.058)
    if limit - h > 0.16:
        f.bar("cap", trim, left, right, -0.18, -0.07, limit - 0.089, limit - 0.025)
    f.bar("lip", "iron", left, right, -0.21, 0.01, limit - 0.025, limit)
    if spec["crown"] == "deco":
        f.bar("string", "zinc", left, right, -0.117, -0.09, limit - 0.178, limit - 0.148)
    if spec["entry"] == "island" and limit - h > 0.40:
        for j in range(2):
            f.put(f"dentils/{j}", "r9_cornice", (a + j * (b - a) / 2, -0.07, limit - 0.24),
                  ((b - a) / 6, 1, 0.69), {"stone": mat, "trim": trim, "iron": trim})
    for i, (x, y) in enumerate(((left, a), (b, right))):
        f.bar(f"post/{i}", spec["skirt"] if spec["crown"] == "deco" else mat,
              x, y, -0.105, 0.013, 0, h)
        f.bar(f"post/{i}/foot", trim, x - 0.022, y + 0.022, -0.137, 0.023, 0, 0.21)
        f.bar(f"post/{i}/cap", trim, x - 0.035, y + 0.035, -0.161, 0.024, h - 0.14, h)
    if spec["awning"]:
        n = max(1, round((b - a) / 3.4))
        for j in range(n):
            width = (b - a) / n
            f.put(f"awning/{j}", "r9_awning", (a + width * j, -0.101, h - 0.03),
                  (width / 2.5, 1, 1), {"door": spec["skirt"]})


def _build(record, result, rows, cues):
    require(rows and not result.get("issues"), "held input")
    require(not result["entry"].get("porch"), "existing porch")
    require(all(p["site"] == record["plan"]["id"] and "/shop/" not in p["id"] for p in rows),
            "mixed ownership or already detailed")
    (door,) = [p for p in rows if p["mesh"] == "fitted_door"]
    root = door["id"].split("/opening/")[0]
    panels = [p for p in rows if p["id"].startswith(root + "/panel/")]
    wall = next(p for p in panels if p["id"] == root + "/panel/0/0")
    openings = [p for p in rows if p["id"].startswith(root + "/opening/")]
    upper = [p for p in openings if not p["id"].endswith("_l0")]
    require(all(p["mesh"] == "r9_sash" for p in upper), "non-standard upper lights")
    u, _, z = _local(wall, door)
    require(abs(z - 0.066) < 0.001 and tuple(door["scale"]) == (1, 1, 1),
            "non-standard door")
    finish = cues.get("wall") or wall["overrides"]["cream"].removeprefix("d_")
    require(finish in TILE and finish != "slate", "unsupported wall finish")
    f = Front(wall, root, finish)
    spec = _fit(record, rows, f, u, cues)
    top = max(_local(wall, p)[2] + p["scale"][2] for p in panels)
    compact = not upper and top < 3.03
    above = min((_local(wall, p)[2] - 0.13 for p in upper),
                default=top - (0.007 if compact else 0.30))
    h = min(above - (0.112 if compact else 0.20),
            max(2.52, cues.get("head", min(3.30, above - 0.58))))
    require(h > 2.42, "low shop head")
    limit = min(above, h + (1.43 if cues.get("crown") == "deco" else 0.79))
    trim = cues.get("trim") or ("trim" if finish in ("navy", "burgundy") else "iron")
    skirt = cues.get("skirt") or ("pine" if finish in ("brick", "cream", "navy") else "navy")
    spec.update(head=h, base=cues.get("base", 0.54), trim=trim, skirt=skirt,
                wall=finish, leaf=cues.get("leaf", trim), fascia=cues.get("fascia", skirt),
                crown=cues.get("crown", "dentil" if upper else "plain"),
                upper_trim=cues.get("upper_trim", "trim"), accent=cues.get("accent", "center"),
                bays=cues.get("bays"), grid=cues.get("grid", False),
                transom=cues.get("transom", h >= 2.62 or not upper),
                awning=cues.get("awning", False))
    spec["stock_bays"] = not upper and spec["transom"] and not spec["grid"]
    require(0.32 <= spec["base"] <= 1.24, "unsupported display base")
    require(all(spec[k] in COL.keys() - {"glass", "reflect"} for k in
                ("trim", "skirt", "leaf", "fascia", "upper_trim")), "unknown or glazed trim")
    require(spec["bays"] is None or type(spec["bays"]) is int and 1 <= spec["bays"] <= 32,
            "unsupported upper count")
    require(spec["crown"] != "deco" or result["entry"]["levels"] == 2, "single deco row only")
    if spec["awning"]:
        require(h > 2.59 and limit > h + 0.35, "insufficient awning headroom")
    cornice = root + "/cornice"
    keep = [p for p in rows if p not in panels + openings and
            p["id"] != door["site"] + "/entry/hood" and (p["id"] != cornice or spec["partial"])]
    _upper(f, spec, openings, top, not compact and any(p["id"] == cornice for p in rows))
    _band(f, spec, limit)
    runs = _runs(spec)
    for i, run in enumerate(runs):
        _case(f, i, run, spec)
    for i, (x, y) in enumerate(dict.fromkeys(v for run in runs for v in run)):
        f.bar(f"corner/{i}", trim, x - 0.049, x + 0.049, y - 0.049, y + 0.049, 0, h)
    _pocket(f, keep, door, spec)
    spec.update(segments=runs, door_u=u, top=top)
    return keep + f.rows, spec


def _display_checks(rows, ground):
    """Check the actual moulded cases, beyond R11's stock window inspector."""
    np = exp.np
    faces = [stock()[p["mesh"]] * p["scale"] @ axes(p) + p["loc"] for p in rows]
    tris = np.concatenate(faces)
    owners = np.repeat(np.arange(len(rows)), list(map(len, faces)))
    samples, sills = [], []
    for p in rows:
        if "/shop/case/" not in p["id"] or not p["id"].endswith(("/glass", "/fanlight")):
            continue
        # Project the usable aperture into its own frame, excluding the
        # returned end stiles and the intersections at mitred corners.
        root = p["id"].rsplit("/", 1)[0]
        w, _, height = p["scale"]
        frame = axes(p)
        margin = min(0.16, w * 0.44)
        lo = np.array([margin, -0.16, 0.035])
        hi = np.array([w - margin, -0.001, height - 0.035])
        blocked = intersects((tris - p["loc"]) @ frame.T, lo, hi)
        for i in np.unique(owners[blocked]):
            # Only the matching cabinet's own muntins may cross its glazing.
            other = rows[i]
            member = other["id"].removeprefix(root + "/").split("/")[0]
            require(other["id"].startswith(root + "/") and member in
                    ("mullion", "cross", "light", "rail"), "blocked display " + p["id"])
        if p["id"].endswith("/glass"):
            # Both edges of the projecting sill, including all end corners.
            for x in np.linspace(0, w, math.ceil(w / 0.36) + 1):
                for y in (-0.16, 0.066):
                    samples.append((_at(p, float(x), y)[:2]))
                    sills.append(p["loc"][2] - 0.06)
    if not samples:
        return None
    z = ground(samples)
    require(len(z) == len(samples) and np.isfinite(z).all(), "missing display grade")
    clear = float(np.min(np.array(sills) - z))
    require(clear >= 0.07, "low display sill")
    return round(clear, 4)


def _warnings(before, after):
    """Compare contacts, not just names of warning categories."""
    def hits(report):
        return {(k, v) for k, ids in report.get("distant_hits", {}).items() for v in ids}

    require(not hits(after) - hits(before), "new distant obstruction")
    require(not set(after["facing_neighbors"]) - set(before.get("facing_neighbors", ())),
            "new facing neighbor")
    old_gaps = {tuple(p) for p in before.get("eave_gap_samples", ())}
    require(not any(tuple(p) not in old_gaps for p in after["eave_gap_samples"]),
            "new roof separation")


def apply(record, result, cues=None):
    """Return new placements and an audit record. Declines preserve the stock draft."""
    stock = result.get("placements", [])
    try:
        site = dict(record, plan=result.get("plan", record["plan"]))
        rows, spec = _build(site, result, deepcopy(stock), cues or {})
        ground = exp.grade
        if site.get("flat_fixture") and not site.get("xyz"):
            ground = lambda pts: [site["plan"]["ground"]] * len(pts)
        checks = inspect_fit(rows, exp.shape(site["neighbors"]), ground)
        require(not checks["issues"], ", ".join(checks["issues"]))
        _warnings(result["checks"], checks)
        checks["display_sill_min_above_grade_m"] = _display_checks(rows, ground)
        return rows, dict(applied=True, declined={}, design=spec, checks=checks,
                          displays=len(spec["segments"]), inferred=True)
    except (ValueError, TypeError, KeyError, IndexError, StopIteration, exp.sh.errors.GEOSException) as e:
        reason = str(e) or "missing front panel"
        return deepcopy(stock), dict(applied=False, reason=reason, declined={"shop": reason})
