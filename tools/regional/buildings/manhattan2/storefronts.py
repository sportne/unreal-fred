"""Evidence-gated R9 shopfronts. Offline estimates in metres, +Y into the store.

Use within sites.local_tiles. A family describes a construction, never an
address. Only a matching frontage observation can start a fit. Weights express
design preferences for ambiguous observations, not citywide frequencies.
"""

import json
import math
import re
from copy import deepcopy
from functools import cache
from hashlib import sha256
from pathlib import Path

import shops
from facade_parts import _at, _clearance, _local, _paint, _panels
from finishes import COL, TILE
from inspect_fit import axes, inspect_fit, stock
from inventory import require

exp = shops.exp
BOOK = Path(__file__).with_name("storefront_examples.json")
ERRORS = (
    ValueError,
    TypeError,
    KeyError,
    IndexError,
    StopIteration,
    exp.sh.errors.GEOSException,
)


@cache
def _families():
    return json.loads(BOOK.read_bytes())["families"]


def examples():
    """Return a copy for fixture replay. Use cues['family'] to pin a variant."""
    return deepcopy(_families())


def _evidence(obs, cues, site):
    require(obs.get("id", site) == site, "wrong observation")
    require(
        obs.get("identified") and obs.get("confidence") in ("high", "moderate"),
        "uncertain building",
    )
    kind = str(obs.get("front_type") or "").lower()
    note = str(obs.get("note") or "").lower()
    cover = str(obs.get("entry_cover") or "").lower()
    require(obs.get("front_visible") in ("partial", "yes", True), "hidden front")
    require(
        re.search(r"\b(shop|storefront|commercial openings|retail)\b", kind)
        and not re.search(r"\b(no|not|unknown|noncommercial|workshop)\b", kind)
        and not re.search(r"\bno (clear |visible )?(shop|display|storefront)", note)
        and obs.get("display") is not False,
        "no supported shopfront",
    )
    require(not obs.get("porch"), "porch conflicts with storefront")
    broad = bool(re.search(r"\b(broad|wide|large|display|glazing)\b", note))
    require("possible" not in kind or broad, "unconfirmed display")
    ambiguous = any(
        term in cover for term in (" or ", "versus", "uncertain", "possible", "?")
    )
    absent = re.search(
        r"\b(no|without) (visible |clear )?awnings?\b", cover + " " + note
    )
    awning = not absent and cues.get("awning", "awning" in cover and not ambiguous)
    blind = re.search(r"\bblind (?:bay|arch)\b", note)
    if blind:
        # The two closed-bay references only support a left-hand blank.
        require(
            re.search(
                r"\bleft(?:-hand)? blind (?:bay|arch)\b|"
                r"\bblind (?:bay|arch) (?:on the |on |at the |at )?left\b",
                note,
            ),
            "blind bay position needs review",
        )
    # A bay estimate is a soft count of ground openings, separate from the
    # original 'bays' cue which counts upper windows. Ignore years and addresses.
    count = re.match(
        r"^\s*(\d{1,2})(?:\s*[-–]\s*(\d{1,2}))?\b", str(obs.get("bay_estimate") or "")
    )
    bounds = None
    if count:
        lo, hi = int(count[1]), int(count[2] or count[1])
        if 0 < lo <= hi <= 16:
            bounds = (lo, hi)
    return {
        "broad": broad,
        "spaced": "spaced" in note or "commercial openings" in kind,
        "blind": bool(blind),
        "awning": bool(awning),
        "uncertain_cover": ambiguous,
        "estimate": bounds,
        "possible": "possible" in kind,
    }


def _order(key, seed, width, station, levels, cue, evidence):
    """Order plausible fits without replacement. IDs only salt independent draws."""
    named = cue.get("family")
    if named:
        require(named in _families(), "unknown shop family")
        weights = {named: 1}
    elif evidence["blind"]:
        weights = {"music" if evidence["awning"] else "arcade": 1}
    elif evidence["spaced"]:
        weights = {"colonnade": 1}
    elif width > 11.5 and (evidence["broad"] or evidence["estimate"]):
        weights = {"range": 3, "paired": 2}
    elif evidence["awning"]:
        weights = {"hood": 6, "sidelights": 2, "transom": 1}
    elif evidence["possible"]:
        weights = {"sidelights": 4, "transom": 1}
    else:
        weights = {
            "sidelights": 2,
            "transom": 2,
            "gallery": 2,
            "lowcase": 2,
            "portal": 2,
            "stepped": 1,
        }
        if abs(station - 0.5) > 0.13:
            weights.update(boutique=5, island=2)
        if levels == 1:
            weights.update(range=3, paired=1)
    ordered = []
    for name, weight in weights.items():
        ex = _families()[name]
        if "entry" in cue and cue["entry"] != ex["style"]["entry"]:
            continue
        # Prefer comparable lengths and offsets. Never move the entrance to
        # improve that match. A larger key means a later fallback, not a score.
        target = ex["host"]
        scale = max(width / target["width"], target["width"] / width)
        offset = abs(station - target["station"])
        weight = weight / (scale * (1 + 3 * offset))
        data = f"{key}|{seed}|{name}".encode()
        x = (int.from_bytes(sha256(data).digest()[:6], "big") + 0.5) / 2**48
        ordered.append((-math.log(x) / weight, name, round(weight, 5)))
    require(ordered, "unsupported entrance for this frontage")
    return {k: w for _, k, w in sorted(ordered)}


def _front(record, result):
    rows = result["placements"]
    require(rows and not result.get("issues"), "held input")
    require(not result["entry"].get("porch"), "existing porch")
    require(
        all(
            p["site"] == record["plan"]["id"] and "/shop/" not in p["id"] for p in rows
        ),
        "mixed ownership or already detailed",
    )
    (door,) = (p for p in rows if p["mesh"] == "fitted_door")
    root = door["id"].split("/opening/")[0]
    panels = [p for p in rows if p["id"].startswith(root + "/panel/")]
    wall = next(p for p in panels if p["id"] == root + "/panel/0/0")
    openings = [p for p in rows if p["id"].startswith(root + "/opening/")]
    require(
        all(p is door or p["mesh"] == "r9_sash" for p in openings),
        "previously fitted inserts",
    )
    require(
        any(p is not door and p["id"].endswith("_l0") for p in openings),
        "blind ground front",
    )
    u, y, z = _local(wall, door)
    require(
        abs(z - 0.066) < 0.001 and abs(y) < 0.001 and list(door["scale"]) == [1, 1, 1],
        "nonstandard door",
    )
    top = max(_local(wall, p)[2] + p["scale"][2] for p in panels)
    upper = [p for p in openings if not p["id"].endswith("_l0")]
    limit = min(
        [top - (0.22 if top > 3 else 0.025)]
        + [_local(wall, p)[2] - 0.15 for p in upper]
    )
    return wall, root, door, u, openings, top, limit


def _post(f, spec, tag, x, width, paint):
    # A post starting at the deck can look suspended on the high side of a
    # stoop. Carry the same mesh down to the host footing, including its toe.
    bottom = spec["footing"]
    f.put(
        tag,
        "r9_post",
        (x, -0.056, bottom),
        (width, 1, (spec["head"] - bottom) / 2.4),
        paint,
    )


def _band(f, spec):
    """One projecting sign course or two aligned fields above a compound row."""
    a, b = spec["left"], spec["right"]
    h, limit = spec["head"], spec["band_top"]
    trim, fascia = spec["trim"], spec["fascia"]
    left, right = a - 0.16, b + 0.16
    seam = spec.get("division")
    if seam:
        f.bar("band/left", spec["left_fascia"], left, seam, -0.103, 0.012, h, limit)
        f.bar("band/right", fascia, seam, right, -0.104, 0.012, h, limit)
        f.bar("band/seam", trim, seam - 0.069, seam + 0.069, -0.138, 0.01, h, limit)
    else:
        f.bar("band", fascia, left, right, -0.104, 0.012, h, limit)
    f.bar("bed", trim, left, right, -0.148, -0.09, h, h + 0.054)
    f.bar("lip", "iron", left, right, -0.195, 0.015, limit - 0.045, limit)
    if limit - h > 0.36:
        f.bar("cap", trim, left, right, -0.163, -0.091, limit - 0.118, limit - 0.045)
    for i, x in enumerate((a - 0.08, b + 0.08)):
        _post(f, spec, f"pier/{i}", x, 1.01, {"trim": fascia, "stone": trim})
    if not spec["awning"]:
        return
    # Stock bracket feet dip 355 mm below the origin, substantially further
    # than the valance. Fit the whole envelope above the aperture, including
    # every middle bracket of a long awning. Keep the back fixed to the fascia.
    lo, hi = stock()["r9_awning"].min((0, 1)), stock()["r9_awning"].max((0, 1))
    sz = min(1.0, (limit - h - 0.115) / float(hi[2] - lo[2]))
    require(sz >= 0.55, "too little headroom for awning")
    mount = h + 0.035 - float(lo[2]) * sz
    sy = (spec["projection"] - 0.1) / -float(lo[1])
    n = max(1, round((b - a) / 3.08))
    for j in range(n):
        pitch = (b - a) / n
        f.put(
            f"awning/{j}",
            "r9_awning",
            (a + pitch * j, -0.1, mount),
            (pitch / 2.5, sy, sz),
            {"door": spec["fabric"], "trim": trim},
        )


def _counts(lengths, spec):
    """Allocate actual light openings. A solid vestibule does not count as glass."""
    if spec["layout"] == "blind":
        return [0, 1]
    if spec["layout"] == "single":
        return [int(w >= 1.36) for w in lengths]
    require(1.8 <= spec["pitch"] <= 5, "invalid bay pitch")
    counts = [max(1, round(w / spec["pitch"])) if w >= 1.52 else 0 for w in lengths]
    if spec["estimate"]:
        lo, hi = spec["estimate"]
        while sum(counts) < lo:
            i = max((0, 1), key=lambda j: lengths[j] / (counts[j] + 1))
            if lengths[i] / (counts[i] + 1) < 1.81:
                break
            counts[i] += 1
        while sum(counts) > hi and max(counts) > 1:
            i = min(
                (j for j in (0, 1) if counts[j] > 1),
                key=lambda j: lengths[j] / counts[j],
            )
            if lengths[i] / (counts[i] - 1) > 4.7:
                break
            counts[i] -= 1
    return counts


def _bays(f, spec):
    """Cut a complete lower wall in each flank and place recessed R9 inserts."""
    l, r = spec["door"]
    # Leave room between pilasters for both glazed returns at the entrance.
    l, r = l - spec["splay"], r + spec["splay"]
    a, b, z, h = (spec[k] for k in ("left", "right", "base", "head"))
    spans = [(a, l), (r, b)]
    counts = _counts([y - x for x, y in spans], spec)
    layout, trim = spec["layout"], spec["trim"]
    lights, seams = [], []
    require(1 <= sum(counts) <= 16, "unsupported display run")
    for side, ((x, y), n) in enumerate(zip(spans, counts)):
        if y - x < 0.001:
            continue
        if not n:
            f.panel(f"blank/{side}", x, y, 0, h)
            if layout == "blind" and y - x > 1:
                # Deliberately closed panel with a masonry surround, never glass.
                f.bar(
                    "blind/face",
                    spec["skirt"],
                    x + 0.28,
                    y - 0.28,
                    -0.015,
                    0.018,
                    0.2,
                    h - 0.24,
                )
                f.bar(
                    "blind/head",
                    trim,
                    x + 0.21,
                    y - 0.21,
                    -0.122,
                    0.01,
                    h - 0.25,
                    h - 0.13,
                )
            continue
        pitch = (y - x) / n
        w = min(spec["light"], pitch - 0.43)
        require(w >= 0.9, "narrow display")
        sash = (layout == "spaced" and not spec["transom"]) or (
            layout == "blind" and not spec["awning"]
        )
        mesh = "r9_sash" if sash else "r9_display"
        width, height = (1.12, 1.65) if sash else (2.4, 2.18)
        t = h - (0.29 if sash else 0.14)
        trim_slots = {"trim": trim} if sash else {"iron": trim, "stone": trim}
        openings = []
        for j in range(n):
            center = x + pitch * (j + 0.5)
            tag = f"bay/{side}/{j}"
            openings.append(
                f.put(
                    tag,
                    mesh,
                    (center, 0, z),
                    (w / width, 1, (t - z) / height),
                    trim_slots,
                )
            )
            lights.append((center - w / 2, center + w / 2))
            if j:
                seams.append(center - pitch / 2)
            if spec.get("apron") or layout in ("split", "row"):
                # A separate low field under the projecting stone sill.
                f.bar(
                    tag + "/apron",
                    spec["skirt"],
                    center - w / 2,
                    center + w / 2,
                    -0.048,
                    0.01,
                    0.055,
                    z - 0.105,
                )
            if sash:
                f.bar(
                    tag + "/head",
                    spec["skirt"],
                    center - w / 2 - 0.13,
                    center + w / 2 + 0.13,
                    -0.105,
                    0.015,
                    t + 0.11,
                    t + 0.23,
                )
        wall = dict(f.wall, loc=_at(f.wall, x), scale=[y - x, 1, h])
        for p in _panels(f"{f.root}/shop/lower/{side}", wall, openings, h):
            p["id"] = p["id"].replace("/panel/", "/strip/")
            f.rows.append(_paint(p, f.finish))
    if spec["splay"]:
        for i, run in enumerate(shops._runs(spec)):
            if run[0][1] != run[1][1]:
                shops._case(f, i, run, spec)
    elif spec["depth"]:
        # Inward left return, outward right return. Use tiled wall panels and
        # keep the door's jamb and its full approach clear.
        for i, (x, y, yaw) in enumerate(((l, 0, 90), (r, spec["depth"], -90))):
            p = f.put(
                f"return/{i}", "wall_unit", (x, y, 0), (spec["depth"], 1, h), yaw=yaw
            )
            p.update(_paint(p, f.finish), solid=True)
            if layout not in ("split", "spaced", "blind"):
                f.bar(f"recess/{i}", trim, x - 0.051, x + 0.051, -0.08, 0.012, 0, h)
    if layout == "split":
        require(seams, "no room for two fields")
        spec["division"] = min(
            seams, key=lambda x: abs(x - (a + spec["split"] * (b - a)))
        )
    if layout in ("split", "spaced", "blind"):
        for j, x in enumerate(seams + [l - 0.074, r + 0.074]):
            _post(
                f,
                spec,
                f"pilaster/{j}",
                x,
                1.42 if layout == "spaced" else 1,
                {"trim": trim, "stone": spec["skirt"]},
            )
    spec.update(lights=lights, segments=[((x, 0), (y, 0)) for x, y in lights])


def _build(record, result, front, family, cues, evidence):
    wall, root, door, u, openings, top, limit = front
    rows = result["placements"]
    finish = cues.get("wall") or wall["overrides"]["cream"].removeprefix("d_")
    require(finish in TILE and finish != "slate", "invalid wall finish")
    f = shops.Front(wall, root, finish)
    opts = {**family["style"], **cues}
    layout = family["layout"]
    spec = shops._fit(record, rows, f, u, opts)
    if layout in ("row", "split", "spaced"):
        clear = _clearance(record["plan"], rows, exp.shape(record["neighbors"]))
        a, b = 0.3, wall["scale"][0] - 0.3
        if clear(wall, a, b):
            spec.update(left=a, right=b, partial=False)
        elif spec["partial"]:
            require(not evidence["estimate"], "obstructed bay range")
    awning = evidence["awning"]
    h = min(limit - (0.52 if awning else 0.17), opts["head"])
    require(h >= 2.43 and 0.32 <= opts["base"] <= 1.19, "insufficient shop height")
    require(
        all(
            opts[k] in COL.keys() - {"glass", "reflect"}
            for k in ("trim", "skirt", "leaf", "fascia")
        ),
        "invalid trim finish",
    )
    spec.update(
        {
            k: opts[k]
            for k in (
                "base",
                "trim",
                "skirt",
                "leaf",
                "fascia",
                "light",
                "pitch",
                "split",
                "apron",
            )
            if k in opts
        }
    )
    spec.update(
        head=h,
        band_top=min(limit, h + (0.83 if awning else opts.get("band", 0.61))),
        layout=layout,
        top=top,
        wall=finish,
        door_u=u,
        awning=awning,
        footing=result["entry"]["footing"] - wall["loc"][2],
        left_fascia=cues.get("fascia", opts["skirt"]),
        projection=opts.get("projection", 0.928),
        fabric=opts.get("fabric", opts["skirt"]),
        transom=opts.get("transom", False),
        grid=opts.get("grid", False),
        stock_bays=False,
        estimate=evidence["estimate"],
        crown="plain",
    )
    require(
        spec["fabric"] in COL.keys() - {"glass", "reflect"}
        and 0.63 <= spec["projection"] <= 1.35,
        "invalid awning",
    )
    keep = [
        p
        for p in rows
        if not p["id"].startswith((root + "/panel/", root + "/opening/"))
        and p["id"] != door["site"] + "/entry/hood"
    ]
    # Reuse the original openings, their IDs and the roof assembly intact.
    # The partial mode also leaves any flanking windows beyond the cut alone.
    shops._upper(f, dict(spec, partial=True), openings, top, False)
    if layout == "case":
        runs = shops._runs(spec)
        for i, run in enumerate(runs):
            shops._case(f, i, run, spec)
        for i, (x, y) in enumerate(dict.fromkeys(v for run in runs for v in run)):
            f.bar(
                f"corner/{i}",
                spec["trim"],
                x - 0.049,
                x + 0.049,
                y - 0.049,
                y + 0.049,
                0,
                h,
            )
        spec["segments"] = runs
    else:
        _bays(f, spec)
    _band(f, spec)
    shops._pocket(f, keep, door, spec)
    if layout != "case":
        # The sidelight and overlight start 50–60 mm behind the wall plane.
        # At each end, close the last centimetres back to the glass even on
        # a flush entrance. A head-on aperture test cannot see this gap.
        l, r = spec["door"]
        d = spec["depth"]
        for tag, x in (("left", l), ("right", r)):
            f.bar(
                "back/" + tag,
                spec["trim"],
                x - 0.028,
                x + 0.028,
                d - 0.007,
                d + 0.136,
                0,
                h,
            )
    return keep + f.rows, spec


def _check(rows, result, site):
    ground = exp.grade
    if site.get("flat_fixture") and not site.get("xyz"):
        ground = lambda pts: [site["plan"]["ground"]] * len(pts)
    checks = inspect_fit(rows, exp.shape(site["neighbors"]), ground)
    require(not checks["issues"], ", ".join(checks["issues"]))
    shops._warnings(result["checks"], checks)
    checks["display_sill_min_above_grade_m"] = shops._display_checks(rows, ground)
    bases = []
    for p in rows:
        if p["mesh"] == "r9_post" and "/shop/" in p["id"]:
            vertices = stock()[p["mesh"]] * p["scale"] @ axes(p) + p["loc"]
            bases.extend(
                exp.np.unique(vertices[vertices[:, :, 2] == p["loc"][2]], axis=0)
            )
    if bases:
        points = exp.np.array(bases)
        levels = ground(points[:, :2].tolist())
        require(
            len(levels) == len(points) and exp.np.isfinite(levels).all(),
            "missing post grade",
        )
        gap = float(max(points[:, 2] - levels))
        require(gap <= 0.005, "unsupported post")
        checks["max_post_base_above_grade_m"] = round(gap, 4)
    return checks


def _options(family, front, evidence, cues):
    """Size a complementary entrance to the free span. Retain the base as a fallback."""
    extra = family.get("variation")
    width, u = front[0]["scale"][0], front[3]
    if (
        extra
        and evidence[extra["cue"]]
        and min(u, width - u) >= extra["min_side"]
        and not cues.get("entry")
        and not cues.get("family")
        and not (extra["style"].get("entry") == "stepped" and evidence["awning"])
    ):
        yield dict(
            family,
            label=extra["label"],
            style={**family["style"], **extra["style"]},
            sources=family["sources"] + extra["sources"],
        )
    yield family


def apply(record, result, cues, obs, seed=0):
    """Generate a checked copy. Every hold returns the input placements intact."""
    original = result.get("placements", [])
    rejected = {}
    try:
        site = dict(record, plan=result.get("plan", record["plan"]))
        key = site["plan"]["id"]
        evidence = _evidence(obs or {}, cues, key)
        front = _front(site, result)
        width = front[0]["scale"][0]
        order = _order(
            key,
            seed,
            width,
            front[3] / width,
            result["entry"]["levels"],
            cues,
            evidence,
        )
        options = (
            (name, fit)
            for name in order
            for fit in _options(_families()[name], front, evidence, cues)
        )
        for name, family in options:
            try:
                rows, spec = _build(site, result, front, family, cues, evidence)
                checks = _check(rows, result, site)
            except ERRORS as exc:
                failed = name if family is _families()[name] else name + "/variation"
                rejected[failed] = str(exc) or "missing fit component"
                continue
            notes = [
                "Estimated layout and colours, one screened approach retained.",
                "Opening widths and entrance depth require a street check.",
            ]
            if evidence["uncertain_cover"] and not spec["awning"]:
                notes.append("Fascia or canopy uncertain. Used a fascia alone.")
            if spec["partial"]:
                notes.append("Only fitted the clear run around the door.")
            if spec.get("division"):
                notes.append(
                    "Two fascia sections suggest shops. Tenant boundary inferred."
                )
            if spec["layout"] == "blind":
                notes.append("Left span closed. No second entrance inferred.")
            return deepcopy(rows), {
                "applied": True,
                "family": family["label"],
                "family_id": name,
                "sources": family["sources"][:],
                "notes": notes,
                "seed": seed,
                "weights": order,
                "declined": rejected,
                "design": spec,
                "displays": len(spec["segments"]),
                "checks": checks,
                "inferred": True,
            }
        raise ValueError(next(iter(rejected.values())))
    except ERRORS as exc:
        reason = str(exc) or "missing front panel"
        return deepcopy(original), {
            "applied": False,
            "reason": reason,
            "family": None,
            "sources": [],
            "notes": [reason],
            "declined": rejected or {"shop": reason},
        }
