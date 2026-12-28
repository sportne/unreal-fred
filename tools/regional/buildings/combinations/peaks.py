"""Observed street gables, small hip dormers and stacks in the Light kit.

Only presence, grouping and optional color are observed. Dimensions and
placement are estimates in the existing wall frame. Keep the first pass
and its declined cues intact so the two fits can be compared.
"""

from copy import copy, deepcopy
from itertools import product
from statistics import median

from automatic import generator, roofs
from residential import house_roofs, roof_planes as planes
from storefronts import form_parts
from storefronts.form import require
from urban import urban_roofs


def _host(record):
    roof = record["roofs"].get("house")
    main = next((v for v in record["volumes"] if v["id"] == "house"), None)
    require(
        roof and main and main["box"] == roof["box"] and main["top"] == roof["eave"],
        "Need a matching wall and main roof",
    )
    spec = roof["shape"]
    require(
        spec["kind"] in ("gable", "hip")
        and not any(
            key in spec
            for key in (
                "bay", "wing", "rear_start", "dormers", "cupola", "plant_deck",
                "chimneys", "seam_pitch",
            )
        )
        and "wing_roof" not in record
        and "front_peak" not in record["attachments"]
        and all(v["id"] != "chimney" for v in record["volumes"]),
        "Preserve the existing roof junctions and details",
    )
    return roof


def _surface(roof):
    """Use the actual outer rim, including offset ridges and flush edges."""
    box, spec = roof["box"], roof["shape"].copy()
    flush = set(spec.get("flush", []))
    if spec["kind"] == "gable":
        points, ring, groups, _, cells = urban_roofs._slopes(box, spec, flush)
    else:
        points = roofs._bounds(box)
        ring = planes.outline(points, spec.get("overhang", roofs.OVERHANG), flush)
        groups = [roofs._hip(ring, spec)]
        cells = list(planes.overlay([(ring, (planes.SEAT, 0, 0))], groups[0]))
    return spec, points, ring, groups, cells


def _peak(record, hints):
    roof = _host(record)
    spec = roof["shape"]
    require(
        spec["kind"] == "gable" and spec["axis"] == "x"
        and "front" not in spec.get("flush", [])
        and not spec.get("loft") and not spec.get("oculus"),
        "Need a clear front eave on a side gable",
    )
    l, _, r, _ = roof["box"]
    width = round(min(4.8, (r - l) * 0.54), 3)
    rise = round(min(spec["rise"] - 0.08, planes.SEAT + 0.48 * width), 3)
    require(
        width >= 2.3 and rise - planes.SEAT >= 0.24 * width,
        "Too little width or rise for a cross gable",
    )
    color = hints.get("peak_color")
    require(not color or color in generator.WALLS, "Unknown peak finish")
    return {
        "center": (l + r) / 2, "width": width, "rise": rise,
        "finish": generator.WALLS[color] if color else record["finishes"]["front"],
    }


def _pair(record):
    peak = record.get("peaks", {}).get("front_peak")
    require(peak, "No fitted cross gable for the pair")
    # Leave a 20 cm pier. Both full casings must clear the sloping soffit.
    width, sill = 0.51, 0.22
    reach = width + 0.10 + 0.083
    clear = (peak["rise"] - planes.SEAT) * (1 - 2 * reach / peak["width"])
    height = round(min(0.71, clear - sill - 0.15), 3)
    require(height >= 0.50, "Too little headroom for two cased attic lights")
    return {
        "side": "front",
        "centers": [peak["center"] + s * (width / 2 + 0.10) for s in (-1, 1)],
        "width": width, "height": height, "sill": sill,
        "pattern": "glass", "panes": 2, "rows": 2, "level": record["decisions"]["floors"],
    }


def _dormer(record, color):
    roof = _host(record)
    require(roof["shape"]["kind"] == "hip", "Need an unobstructed front hip")
    require(not color or color in generator.ROOFS, "Unknown dormer finish")
    _, _, ring, groups, _ = _surface(roof)
    l, y, r, _ = roof["box"]
    (a, f), _, (b, rear), _ = ring
    center = (l + r) / 2
    # A dark cheek reads as part of the opening at street level. Keep this
    # variant compact and low on the hip, with a light edge to the cap.
    compact = color == "dark"
    width = round(min(0.70 if compact else 0.92, (r - l) * 0.115), 3)
    half = width / 2 + 0.21
    require(width >= 0.62, "Too little room for a single dormer")
    # At both cheeks the cap must disappear before the front pitch folds
    # onto either side hip. The ridge at the center alone overstates the run.
    run = min(center - a - half, b - center - half, (rear - f) / 2)
    inset = 0.32 if compact else round(max(0.35, min(0.68, 0.15 * run)), 3)
    reach = f + run - (y + inset)
    pitch = 0.08
    slope = next(dy for _, _, dy in groups[0] if dy > 0)
    base = planes.height(groups, (center, y + inset))
    clearance = 0.14 if compact else 0.18
    room = (slope - pitch) * reach - clearance - 0.16 - planes.SEAT - 0.10
    height = round(min(0.68 if compact else 1.21, room), 3)
    require(height >= (0.64 if compact else 0.76),
            "Dormer cap cannot meet the pitch before the hip")
    sill = round(base + clearance, 3)
    for v in record["volumes"]:
        x, _, right, back = v["box"]
        if back <= y and x < center + half and right > center - half:
            cap = record["roofs"].get(v["id"], {}).get("shape", {})
            high = v["top"] + cap.get("rise", cap.get("parapet", 0))
            require(high < roof["eave"] + sill, "Dormer faces an upper wing")
    row = {
        "side": "front", "center": center, "width": width, "height": height,
        "sill": sill, "pitch": pitch, "inset": inset,
        "level": record["decisions"]["floors"], "pattern": "two_over_two",
    }
    if compact:
        row.update(finish="lead", fascia=record["finishes"]["cornice"])
    elif color:
        row["finish"] = generator.ROOFS[color]
    return row


def _stack(site, record):
    roof = _host(record)
    spec, _, _, groups, _ = _surface(roof)
    require(
        spec["kind"] == "hip" or spec["axis"] == "y",
        "Need a hip or a street-facing gable",
    )
    l, f, r, b = roof["box"]
    crest = roof["eave"] + spec["rise"]
    x = spec.get("ridge", (l + r) / 2) + 0.18 * (r - l)
    y = f + 0.48 * (b - f)
    method = "Estimated right of the roof center"
    # A compact patch above the crest can locate an observed stack. Ignore
    # lone high returns and scattered candidates on opposite roof slopes.
    high = [
        (u, v) for u, v, z in roofs._samples(site, roof["box"])
        if crest + 0.18 < z < crest + 1.7
    ]
    if len(high) >= 2 and all(max(t) - min(t) < 1.2 for t in zip(*high)):
        x, y = map(median, zip(*high))
        method = "Estimated from a compact patch above the crest"
    x, y = round(x, 3), round(y, 3)
    require(
        l + 0.48 < x < r - 0.48 and f + 0.52 < y < b - 0.52,
        "Stack leaves the roof",
    )
    row = record.get("peaks", {}).get("dormers")
    if row:
        require(
            abs(row["center"] - x) > row["width"] / 2 + 0.21 + 0.48,
            "Stack crowds the hip dormer",
        )
    heights = [
        planes.height(groups, point)
        for point in product((x - 0.30, x, x + 0.30), (y - 0.34, y, y + 0.34))
    ]
    require(min(heights) > 0.25, "Stack base would enter the wall below")
    return {"estimate": method, "shaft": [x, y, 0.60, 0.68, round(crest + 0.72, 3)]}


def adjust(site, record, hints):
    """Apply only previously unsupported combinations. Keep earlier successes."""
    result = deepcopy(record)
    if "hold" in result:
        return result
    require(site["id"] == record["evidence"]["id"], "Survey and description differ")
    decisions = result["decisions"]
    for name, cue, build in (
        ("front_peak", "center", lambda: _peak(result, hints)),
        ("attic_pair", True, lambda: _pair(result)),
        ("dormers", "single", lambda: _dormer(result, hints.get("dormer_color"))),
        ("chimney", "offset", lambda: _stack(site, result)),
    ):
        if hints.get(name) != cue or name in decisions:
            continue
        if decisions.get("accents", {}).get(name, {}).get("applied"):
            continue
        outcomes = decisions.setdefault("combinations", {})
        if name in outcomes:
            continue
        try:
            control = build()
        except ValueError as exc:
            outcomes[name] = {"cue": cue, "applied": False, "reason": str(exc)}
        else:
            result.setdefault("peaks", {})[name] = control
            outcomes[name] = {"cue": cue, "applied": True}
    return result


def roof(f, cfg, name):
    """Intersect the new pitches before closing the rim and cutting the lights."""
    controls = cfg.get("peaks", {})
    peak, dormer = controls.get("front_peak"), controls.get("dormers")
    if name != "house" or not (peak or dormer):
        return False
    main = _host(cfg)
    box, eave = main["box"], main["eave"]
    spec, points, ring, groups, cells = _surface(main)
    tag = "roof/" + name
    f = copy(f)
    f.mat = {**f.mat, **spec.get("finishes", {})}
    if peak:
        x, half, rise = peak["center"], peak["width"] / 2, peak["rise"]
        require(
            box[0] < x - half < x + half < box[2] and planes.SEAT < rise < spec["rise"],
            "Cross gable outside the main roof",
        )
        # End both valleys on the front slope. Include the far pitch in
        # the height query so the cross ridge cannot reappear at the rear.
        cross = [urban_roofs._line(0, x + sign * half, x, rise) for sign in (-1, 1)]
        groups.append([*cross, groups[0][1]])
        cells = list(planes.overlay(cells, cross, [((-spec["ridge"], 0, 1), (0, 0, 0))]))
        f.mat["front"] = peak["finish"]
        spec["front_peak"] = peak
        if "attic_pair" in controls:
            spec["loft"] = [controls["attic_pair"]]
    urban_roofs._rim(f, tag, eave, spec, set(spec.get("flush", [])), points, ring, groups, cells)
    if dormer:
        (l, y), _, (r, b), _ = ring
        limit = y + min(r - l, b - y) / 2
        spec["dormers"] = [dormer]
        if "finish" in dormer:
            f.mat["dormer"] = dormer["finish"]
            f.mat["cornice"] = dormer.get("fascia", dormer["finish"])
        cells = urban_roofs._shed(
            f, tag + "/dormer/0", box, eave, dict(spec, ridge=limit), cells, dormer
        )
    finish = f.mat["roof"]
    skin = [
        form_parts.roof_face([(*p, eave + planes.value(slope, p)) for p in poly], finish)
        for poly, slope in cells
    ]
    urban_roofs._mesh(f, tag + "/skin", skin, {"iron": finish}, True)
    spec.update(box=box, eave=eave, tag=tag, top=eave + spec["rise"], peak=eave + spec["rise"])
    f.design.setdefault("roofs", []).append(spec)
    return True


def add(f, cfg):
    """Use the residential stack's nine contact probes in the same roof frame."""
    stack = cfg.get("peaks", {}).get("chimney")
    if stack:
        main = _host(cfg)
        *_, cells = _surface(main)
        house_roofs._stack(f, 0, stack["shaft"], main["eave"], cells)
