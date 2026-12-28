"""Optional dormers, front gable refinement and attic lights, in local metres.

Only the grouping comes from the observer. Positions, sizes, sash divisions
and the shallow shed caps are estimates. Use generator.assemble on the result.
"""

from collections import defaultdict
from copy import deepcopy
from itertools import combinations
from math import copysign, floor
from statistics import median

from automatic import roofs
from residential import roof_planes
from storefronts.form import require
from urban import urban_roofs


def _layout(roof, cue, level):
    shape, box = roof["shape"].copy(), roof["box"]
    require(
        shape.get("kind") == "gable" and shape.get("axis") == "x",
        "Need a transverse gable facing the street",
    )
    require(
        not any(
            shape.get(k) for k in ("dormers", "cupola", "plant_deck", "bay", "wing")
        )
        and "rear_start" not in shape,
        "Preserve existing dormers and intersecting roofs",
    )
    x, y, right, _ = box
    span = right - x
    # Use the actual urban planes, including a flush front or shifted ridge.
    _, _, groups, _, _ = urban_roofs._slopes(box, shape, set(shape.get("flush", [])))
    run = shape["ridge"] - y
    inset = round(min(0.9, max(0.30, 0.11 * run)), 3)
    reach = run - inset
    require(reach > 1, "Too little roof behind the dormer")
    base = roof_planes.height(groups, ((x + right) / 2, y + inset))
    sill = round(base + 0.18, 3)
    pitch = 0.10
    # urban_roofs._shed adds 16 cm above the head and a full roof seat.
    # The cap must meet the main pitch before the ridge, including its lip.
    limit = shape["rise"] - pitch * reach - roof_planes.SEAT - 0.16 - sill - 0.12
    height = round(min(1.58 if cue == "wide" else 1.46, limit), 3)
    require(height >= 0.86, "Insufficient rise for the window and cap")
    count = 3 if cue == "wide" else 1
    gap = 0.21
    if count == 3:
        width = min(1.22, 0.84 * height, (0.48 * span - 2 * gap - 0.42) / 3)
        require(width >= 0.72, "Too narrow for a bank of three sashes")
    else:
        width = min(0.92, 0.66 * height)
    width = round(width, 3)
    half = (count * width + (count - 1) * gap) / 2 + 0.21
    centers = (0.25, 0.75) if cue == "pair" else (0.5,)
    require(centers[0] * span - half > 0.53, "Too close to a rake or another dormer")
    return [
        {
            "side": "front",
            "center": round(x + fraction * span, 4),
            "count": count,
            "gap": gap,
            "inset": inset,
            "pitch": pitch,
            "sill": sill,
            "width": width,
            "height": height,
            "level": level,
            "pattern": "two_over_two",
        }
        for fraction in centers
    ]


def add(record, cue):
    """Copy a description. Leave the original roof intact on a failed fit."""
    result = deepcopy(record)
    if cue is None:
        return result
    require(cue in ("single", "pair", "wide"), "Unknown dormer grouping")
    decisions = result.setdefault("decisions", {})
    roof = result.get("roofs", {}).get("house")
    try:
        require(roof, "No main roof")
        layout = _layout(roof, cue, decisions.get("floors", 1))
    except ValueError as exc:
        decisions.setdefault("fallbacks", []).append(f"Dormers ({cue}) omitted. {exc}")
        return result
    roof["shape"]["dormers"] = layout
    decisions["dormers"] = {
        "cue": cue,
        "estimated": ["shed cap", "size", "position", "sash layout"],
    }
    return result


def _line(points):
    """Robust pitch of one flank, weighting each half-metre strip once."""
    bins = defaultdict(list)
    for x, _, z in points:
        bins[floor(2 * x)].append((x, z))
    if len(points) < 8 or len(bins) < 4:
        return None
    bands = [tuple(map(median, zip(*bins[i]))) for i in sorted(bins)]
    m = median(
        (v - z) / (u - x) for (x, z), (u, v) in combinations(bands, 2) if u - x > 0.5
    )
    b = median(z - m * x for x, z in bands)
    if median(abs(z - m * x - b) for x, z in bands) <= 0.30:
        return m, b


def _balance_ridge(site, roof):
    """Moderate only extreme offsets contradicted by two similar pitches.

    The first pass fits equal eave heights. Fit each outer slope independently
    before trusting a large shift, since a high return on one flank can
    otherwise pull the model ridge well past the measured crest.
    """
    box, shape = roof["box"], roof["shape"]
    x, _, r, _ = box
    center, span = (x + r) / 2, r - x
    current = shape.get("ridge", center)
    if abs(current - center) <= 0.15 * span or shape["rise"] < 1.78:
        return
    points = roofs._samples(site, box)
    left = [p for p in points if p[0] < min(current, center)]
    right = [p for p in points if p[0] > max(current, center)]
    a, b = _line(left), _line(right)
    if not a or not b or b[0] >= -0.15 or not 0.8 <= a[0] / -b[0] <= 1.25:
        return
    crest = (b[1] - a[1]) / (a[0] - b[0])
    if not 0 <= (crest - center) / (current - center) <= 0.75:
        return
    revised = round(center + copysign(0.15 * span, current - center), 3)

    def error(ridge):
        _, _, groups, _, _ = urban_roofs._slopes(
            box, dict(shape, ridge=ridge), set(shape.get("flush", []))
        )
        return median(
            abs(z - roof["eave"] - roof_planes.height(groups, (u, v)))
            for u, v, z in points
        )

    before, after = error(current), error(revised)
    if after <= before + 0.10:
        return {
            "original_ridge_m": current,
            "ridge_m": revised,
            "flank_cells": [len(left), len(right)],
            "estimated_crest_m": round(crest, 3),
            "median_error_m": [round(before, 3), round(after, 3)],
        }


def balance(record, attic_pair=False, *, site=None):
    """Adjust a plain front gable on scan evidence. Pair lights only on request."""
    result = deepcopy(record)
    covers = result.get("roofs", {})
    roof = covers.get("house", {})
    shape = roof.get("shape", {})
    loft = shape.get("loft", [])

    def skip(reason):
        if attic_pair:
            result.setdefault("decisions", {}).setdefault("fallbacks", []).append(
                "Attic pair omitted. " + reason
            )
        return result

    if (
        shape.get("kind") != "gable"
        or shape.get("axis") != "y"
        or any(
            k in shape
            for k in (
                "bay",
                "wing",
                "rear_start",
                "dormers",
                "oculus",
                "cupola",
                "plant_deck",
            )
        )
        or any(v["shape"]["kind"] != "flat" for k, v in covers.items() if k != "house")
    ):
        return skip("Need an unobstructed front gable")
    x, _, r, _ = roof["box"]
    ridge = shape.get("ridge", (x + r) / 2)
    if not x < ridge < r:
        return skip("Ridge outside the main gable")
    if loft and (
        len(loft) != 1 or loft[0]["side"] != "front" or loft[0]["centers"] != [ridge]
    ):
        return skip("Preserve existing loft layout")
    if site is not None:
        require(site["id"] == result["evidence"]["id"], "Survey and record differ")
        fit = _balance_ridge(site, roof)
        if fit:
            ridge = shape["ridge"] = fit["ridge_m"]
            if loft:
                loft[0]["centers"] = [ridge]
            result["decisions"]["gable_balance"] = fit
    if attic_pair:
        # Keep both casing corners below the short rake, with a 24 cm pier.
        w, h, sill = 0.72, 1.06, 0.34
        reach = w + 0.12 + 0.083
        clear = (shape["rise"] - roof_planes.SEAT) * (
            1 - reach / min(ridge - x, r - ridge)
        )
        if clear < sill + h + 0.15:
            return skip("Insufficient headroom at the casing")
        row = (
            deepcopy(loft[0])
            if loft
            else {
                "side": "front",
                "pattern": "six",
                "level": result["decisions"]["floors"],
            }
        )
        centers = [round(ridge + sign * (w + 0.24) / 2, 4) for sign in (-1, 1)]
        shape["loft"] = [dict(row, centers=centers, width=w, height=h, sill=sill)]
        result["decisions"]["attic_pair"] = {
            "estimated": ["size", "position", "sash layout"]
        }
    return result
