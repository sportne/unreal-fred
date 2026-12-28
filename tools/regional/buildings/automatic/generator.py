"""Turn an M8 survey and optional single observation into an urban Light house.

All distances are in the surveyed frame. The returned record holds editable
kit controls. The survey, imagery observations and estimates stay separate.
No address lookup or reference-fitted descriptions are used at build time.
"""

import sys
from copy import deepcopy
from hashlib import sha256
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from automatic import generate_entry as entry
from automatic import generate_plan as plan
from automatic import roofs
from storefronts.form import Assembly, require
from urban import massing, streetside, urban_roofs
from urban.urban_sites import grade

WALLS = {
    "white": "white",
    "cream": "cream",
    "yellow": "sand",
    "blue": "blue",
    "green": "sage",
    "gray": "mist",
    "tan": "taupe",
    "red": "burgundy",
    "brick": "brick",
    "dark_brick": "old_brick",
    "painted_brick": "limewash",
}
ROOFS = {
    "gray": "slate",
    "dark": "ink",
    "red": "barn_red",
    "green": "moss",
    "brown": "umber",
    "metal": "zinc",
}
FIELDS = ("floors", "roof", "roof_color", "walls", "bays", "porch", "entry", "shutters")


def _finish(site, reading, fit, decisions):
    # Independent draws keep an observed wall color from changing the bays.
    seed = sha256(("house-v1/" + site["id"]).encode()).digest()
    decisions["palette_seed"] = seed[:6].hex()
    siding = ("white", "white", "cream", "white", "mist", "sage", "taupe", "brick")
    wall = WALLS.get(reading.get("walls"), siding[seed[0] % len(siding)])
    masonry = wall in ("brick", "old_brick", "limewash")
    leaf = ("ink", "pine", "oxblood", "harbor_blue", "teal", "cherry")[seed[1] % 6]
    trim = "trim" if seed[2] % 4 == 0 else "warm_white"
    low = fit["pitch_deg"] < 13
    roof = ROOFS.get(reading.get("roof_color"), "lead" if low else "slate")
    if fit["roof_form"] == "flat" and not reading.get("roof_color"):
        roof = "membrane"
    elif roof == "slate" and low:
        roof = "lead"
    shutter = ("ink", "pine", "navy", "ink")[seed[3] % 4]
    sash = "ink" if not masonry and seed[4] % 7 == 0 else trim
    shutters = reading.get("shutters")
    if shutters is None:
        shutters = seed[5] % 5 < (3 if masonry else 1)
    decisions.update(shutters=shutters, masonry=masonry)
    return dict(
        **dict.fromkeys(massing.FACES, wall),
        roof=roof,
        leaf=leaf,
        cornice=trim,
        shutter=shutter,
        sash=sash,
        trim=trim,
        sill="cast" if masonry else trim,
    )


def _volumes(site, boxes, fit):
    base = site.get("foundation")
    if base is None:
        base = min(grade(site, x, y) for x, y in site["envelope"]) - 0.28
    volumes = []
    for i, box in enumerate(boxes):
        levels, top = fit["floors"], fit["eave_m"]
        if i:
            z = plan.samples(site, box)[:, 2]
            if len(z) >= 4:
                median = float(plan.np.median(z))
                if median < top - 1.1:
                    levels = max(1, min(levels, round(median / 3.1)))
                    top = round(max(2.72 * levels, min(median, top)), 3)
        volumes.append(
            {
                "id": f"wing{i}" if i else "house",
                "box": box,
                "z": base,
                "top": top,
                "levels": levels,
                "walls": {},
            }
        )
    return volumes


def _roof(volume, others, blocked, fit):
    x, _y, r, _t = volume["box"]
    main = volume["id"] == "house"
    form = fit["roof_form"] if main else "flat"
    trim = []
    for side, (plane, a, b, *_) in massing.faces(volume):
        strip = plan.strip(side, plane, a - 0.24, b + 0.24, 0.25)
        if blocked.intersects(strip) or any(
            strip.intersection(plan.sh.box(*v["box"])).area > 0.001 for v in others
        ):
            trim.append(side)
    if form == "flat":
        shape = {
            "kind": "flat",
            "flush": trim,
            "parapet": 0.18 if main else 0,
            "cornice": {
                "sides": ["front"] if main else [],
                "height": 0.23,
                "depth": 0.21,
            },
        }
        if not main:
            shape["finishes"] = {"roof": "lead"}
    else:
        gable = form in ("front_gable", "side_gable")
        rise = round(fit["ridge_m"] - fit["eave_m"], 3)
        shape = {
            "kind": "gable" if gable else form,
            "axis": fit["axis"],
            "rise": rise,
            "overhang": 0.23,
            "flush": trim,
        }
        if gable and fit.get("ridge_at_m") is not None:
            shape["ridge"] = fit["ridge_at_m"]
        if form == "front_gable" and "front" not in trim:
            c = shape.get("ridge", (x + r) / 2)
            shape["returns"] = 0.42
            # One inset attic opening in a tall end. Check the shoulders of
            # the full casing against the shorter slope of an offset ridge.
            if rise >= 1.78 and min(c - x, r - c) > (1.21 if rise > 2.6 else 1.76):
                shape["loft"] = [
                    {
                        "side": "front",
                        "centers": [c],
                        "width": 0.67,
                        "height": 0.83,
                        "sill": 0.28,
                        "pattern": "six",
                        "level": volume["levels"],
                    }
                ]
    return {"box": volume["box"], "eave": volume["top"], "shape": shape}


def _shared_roof(profile, blocked, fit):
    """Keep the roof continuous over a narrow recess between paired wings."""
    main, *others = profile["volumes"]
    l, y, r, back = main["box"]
    front = sorted([v for v in others if v["box"][1] < y], key=lambda v: v["box"][0])
    if len(front) != 2 or any(v["top"] != main["top"] for v in front):
        return
    (x, a, left, b), (right, c, end, d) = [v["box"] for v in front]
    if not (
        l == x
        and end == r
        and b == d == y
        and a == c
        and 0 < right - left < 0.51 * (r - l)
        and y - a < 2.5
    ):
        return
    if blocked.intersects(plan.sh.box(left, a, right, y)):
        return
    h = main["top"]
    profile["courses"]["soffit"] = {
        "finish": profile["finishes"]["trim"],
        "boxes": [[left, a, h - 0.09, right, y, h]],
    }
    spec = dict(main, box=[x, a, r, back])
    profile["roofs"]["house"] = _roof(
        spec, [v for v in others if v not in front], blocked, fit
    )
    for wing in front:
        del profile["roofs"][wing["id"]]


def _courses(profile, blocked):
    """End siding on a cast foundation and carry a short frieze below the eave."""
    if profile["decisions"]["masonry"]:
        return
    volumes = profile["volumes"]
    base, frieze, corners = [], [], []
    z = min(-0.068, profile["decisions"]["entry_shift_m"] - 0.054)
    for i, v in enumerate(volumes):
        for side in massing.FACES:
            for a, b, plane in plan.exposed(volumes, i, blocked, side, 0.06):
                if b - a < 0.23:
                    continue

                def panel(
                    out, left, right, bottom, top, thickness, side=side, plane=plane
                ):
                    if right - left < 0.03 or top <= bottom:
                        return
                    normal = thickness if side in ("rear", "right") else -thickness
                    lo, hi = sorted((plane, plane + normal))
                    if side in ("front", "rear"):
                        out.append([left, lo, bottom, right, hi, top])
                    else:
                        out.append([lo, left, bottom, hi, right, top])

                panel(base, a, b, v["z"], z, 0.022)
                if side == "front" and b - a > 1.5:
                    # Keep the face outside the foundation and shutters.
                    top = v["top"]
                    panel(frieze, a, b, top - 0.112, top, 0.034)
                    if not profile["decisions"]["shutters"]:
                        panel(corners, a, a + 0.097, z, top - 0.112, 0.025)
                        panel(corners, b - 0.097, b, z, top - 0.112, 0.025)
    profile["courses"]["foundation"] = {"finish": "cast", "boxes": base}
    profile["courses"]["trim"] = {
        "finish": profile["finishes"]["trim"],
        "boxes": frieze + corners,
    }


def _row(profile, b, level, centers, width, light, shutters=False):
    volume = profile["volumes"][b.room]
    floor = volume["top"] / volume["levels"]
    base = floor * level
    front = b.side == "front"
    sill = 0.68 if front else 0.82
    head = min(2.23 if not level else 2.31, floor - 0.33)
    height = round(head - sill - (0.13 if not front else 0), 3)
    bottom = round(base + sill, 3)
    pattern = "one_over_one" if light else "two_over_two"
    if front and not light and profile["decisions"]["masonry"]:
        pattern = "six_over_six" if not level else "six_over_one"
    rows = volume["walls"].setdefault(b.side, [])
    tag = f"sash_{len(rows)}"
    rows.append(
        {
            "use": "sash",
            "id": tag,
            "at": centers,
            "z": bottom,
            "set": {
                "width": width,
                "height": height,
                "pattern": pattern,
                "lintel": front and profile["decisions"]["masonry"],
            },
        }
    )
    if not shutters:
        return
    half = (max(centers) - min(centers) + width) / 2 + 0.123
    w = min(0.40, b.clearance - half - 0.04)
    if w < 0.216:
        return
    for i, x in enumerate((b.center - half - w, b.center + half)):
        name = f"shutter_{volume['id']}_{tag}_{i}"
        profile["attachments"][name] = {
            "kind": "board_shutter",
            "at": [x, b.plane],
            "width": round(w, 4),
            "height": height,
            "z": bottom,
            "count": 4,
            "finish": profile["finishes"]["shutter"],
        }


def _windows(site, profile, bays, doors, blocked):
    decisions = profile["decisions"]
    volumes = profile["volumes"]
    for b in bays:
        for level in range(volumes[b.room]["levels"]):
            if not level and b in doors:
                continue
            pair = not level and b.clearance >= 1.415 and len(bays) <= 4
            centers = (
                [round(b.center + v, 4) for v in (-0.486, 0.486)]
                if pair
                else [b.center]
            )
            width = 0.77 if pair else round(min(1.02, max(0.76, b.span * 0.429)), 3)
            _row(
                profile,
                b,
                level,
                centers,
                width,
                pair or decisions["porch"] == "full",
                decisions["shutters"],
            )
    for i, v in enumerate(volumes):
        for side in ("right", "left", "rear"):
            if side not in site.get("eligible_sides", massing.FACES):
                continue
            for a, b, plane in plan.exposed(volumes, i, blocked, side, 1.23):
                if b - a < 2.18:
                    continue
                count = min(
                    5, max(1, round((b - a) / (3.2 if side == "rear" else 4.1)))
                )
                for j in range(count):
                    bay = entry.Bay(
                        i,
                        side,
                        a + j * (b - a) / count,
                        a + (j + 1) * (b - a) / count,
                        plane,
                    )
                    if any(
                        i == d.room
                        and d.side == side
                        and abs(d.center - bay.center) < 1.38
                        for d in doors
                    ):
                        continue
                    for level in range(v["levels"]):
                        if (
                            grade(site, *bay.point)
                            > 0.59 + v["top"] * level / v["levels"]
                        ):
                            continue
                        _row(profile, bay, level, [bay.center], 0.805, True)


def _describe(site, reading, decisions):
    plan.attached_cover(site, reading, decisions)
    blocked = plan.obstacles(site, decisions.get("porch_id"))
    boxes = plan.rooms(site, reading, blocked, decisions)
    fit = roofs.fit_roof(site, reading, boxes[0])
    decisions.update(floors=fit["floors"], roof=fit["roof_form"], roof_fit=fit)
    finishes = _finish(site, reading, fit, decisions)
    volumes = _volumes(site, boxes, fit)
    profile = {
        "family": "urban",
        "decisions": decisions,
        "evidence": {
            "id": site["id"],
            "ref": site["ref"],
            "address": site.get("address"),
            "source": site.get("source", {}),
            "observed": reading,
        },
        "surround": {
            "ground": site.get("surround", {}).get("ground", "grass"),
            "focus": "entry",
            "left": "corner",
            "right": "corner",
            "roof": "front",
        },
        "finishes": finishes,
        "volumes": volumes,
        "patterns": {
            "entry": {
                "kind": "door",
                "width": 1.02,
                "height": 2.16,
                "depth": 0.145,
                "paneled": True,
                "casing": True,
            },
            "sash": {"kind": "sash", "depth": 0.104, "casing": True},
        },
        "roofs": {},
        "attachments": {},
        "courses": {},
    }
    for v in volumes:
        profile["roofs"][v["id"]] = _roof(
            v, [u for u in volumes if u is not v], blocked, fit
        )
    _shared_roof(profile, blocked, fit)
    decisions["porch_requested"] = decisions["porch"]
    bays = entry.bays(site, volumes, blocked, reading, decisions.get("porch_strip"))
    if "front" not in site.get("eligible_sides", massing.FACES) and not decisions.get(
        "porch_id"
    ):
        bays = []
    decisions["bays"] = len(bays)
    if not bays:
        require(
            not reading.get("porch") or reading["porch"] == "none",
            "Observed cover is blocked by a separate mapped structure",
        )
        decisions["fallbacks"].append("No exposed front bay; review yard entrance")
    if reading.get("bays") and len(bays) != reading["bays"]:
        decisions["fallbacks"].append("Adjusted bay count to the usable front width")
    doors, fitted = entry.entry(site, profile, blocked, bays, reading, decisions)
    if (
        decisions["porch"] == "none"
        and fit["eave_m"] / fit["floors"] - fitted["z"] >= 2.83
    ):
        profile["patterns"]["entry"].update(transom=0.29, height=2.4, panes=3)
    _windows(site, profile, bays, doors, blocked)
    _courses(profile, blocked)
    return profile


def assemble(site, record):
    """Build Light only. Assemblers may expand defaults on their private copy."""
    require(
        site["id"] == record["evidence"]["id"]
        and site["ref"] == record["evidence"]["ref"],
        "Description and survey differ",
    )
    site = dict(site, surround=record["surround"])
    adopted = record["decisions"].get("porch_id")
    if adopted:
        parts = [p for p in site["neighbors"] if p["id"] == adopted]
        site.update(
            neighbors=[p for p in site["neighbors"] if p["id"] != adopted],
            auxiliary=[*site.get("auxiliary", []), *parts],
        )
    cfg = deepcopy(record)
    f = Assembly(site, cfg, "economy")
    massing.add(f, cfg["volumes"], cfg["patterns"])
    for name, roof in cfg["roofs"].items():
        spec = roof["shape"]
        add = {"hip": roofs.add_hip, "gambrel": roofs.add_gambrel}.get(
            spec["kind"], urban_roofs.add
        )
        add(f, "roof/" + name, roof["box"], roof["eave"], spec)
    streetside.add(f, cfg)
    require(f.design["landings"], "No ground approach")
    meshes = {p["mesh"] for p in f.items.values()}
    return {
        "site": site,
        "record": record,
        "evidence": record["evidence"],
        "decisions": record["decisions"],
        "definitions": {k: f.parts[k] for k in sorted(meshes & f.parts.keys())},
        "design": f.design,
        "economy": list(f.items.values()),
    }


def generate(site, cues=None):
    """Return an editable Light model or an explicit hold on the original survey."""
    reading = {
        k: v
        for k, v in (cues or {}).items()
        if k in FIELDS and v not in (None, "unknown")
    }
    decisions = {
        "observed": sorted(reading),
        "inferred": sorted(set(FIELDS) - set(reading)),
        "fallbacks": [],
    }
    try:
        if site.get("hold"):
            raise ValueError(site["hold"])
        record = _describe(site, reading, decisions)
        return assemble(site, record)
    except ValueError as exc:
        return {
            "site": site,
            "hold": str(exc),
            "definitions": {},
            "decisions": decisions,
        }
