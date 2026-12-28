"""Fit a main roof in street-local metres and close rectangular kit wings.

Heights start at the surveyed sill. The wall plate is below the outer roof
surface by roof_planes.SEAT. A ridge on X runs parallel to the street.
"""

import math
from collections import defaultdict
from copy import copy, deepcopy
from itertools import combinations
from statistics import median

from residential import roof_planes as planes
from storefronts import form_parts
from storefronts.form import require
from urban import urban_roofs

OVERHANG = 0.23
BREAK_RUN = 0.38  # Fraction of the run from the eave to the ridge.
BREAK_RISE = 0.72  # Fraction of the rise from the roof skin to the ridge.


def _bounds(box):
    x, y, r, b = box
    require(all(map(math.isfinite, box)) and r > x and b > y, "Empty roof box")
    return [(x, y), (r, y), (r, b), (x, b)]


def _hip(ring, spec):
    # Use the outer fascia as the plane datum so a flush edge meets the wall
    # exactly, even if only one of the two opposite sides has an overhang.
    (x, y), _, (r, b), _ = ring
    spec["axis"] = "x" if r - x >= b - y else "y"
    (group,) = planes._hip({"core": (x, y, r, b), "overhang": 0, "rise": spec["rise"]})
    return group


def _gambrel(ring, spec):
    # The residential kit works across Y. Swap the coordinates AND the
    # plane derivatives for a gambrel whose gable faces the street.
    swap = spec.setdefault("axis", "x") == "y"
    section = [(v, u) for u, v in ring] if swap else ring
    a, b = section[0][1], section[2][1]
    spec.setdefault("ridge", (a + b) / 2)
    spec.setdefault("break_run", BREAK_RUN * (b - a) / 2)
    spec.setdefault(
        "break_rise", planes.SEAT + BREAK_RISE * (spec["rise"] - planes.SEAT)
    )
    (group,) = planes._slopes(section, spec)
    return [(h, dy, dx) for h, dx, dy in group] if swap else group


def _add(f, tag, box, eave, spec, kind):
    walls = _bounds(box)
    require(spec["kind"] == kind, "Wrong roof assembler")
    require(spec.get("axis", "x") in ("x", "y"), "Roof axis")
    require(math.isfinite(eave) and math.isfinite(spec["rise"]), "Roof height")
    allowed = {"kind", "axis", "rise", "flush", "overhang", "finishes"}
    if kind == "gambrel":
        allowed.update(("ridge", "break_run", "break_rise"))
    require(
        set(spec) <= allowed,
        f"Unsupported {kind} roof options {sorted(set(spec) - allowed)}",
    )
    spec = dict(deepcopy(spec), tag=tag, box=list(box), eave=eave)
    flush = set(spec.get("flush", []))
    require(flush <= set(urban_roofs.SIDES), "Unknown flush side")
    ring = planes.outline(walls, spec.setdefault("overhang", OVERHANG), flush)
    group = (_hip if kind == "hip" else _gambrel)(ring, spec)
    cells = list(planes.overlay([(ring, (planes.SEAT, 0, 0))], group))
    f = copy(f)
    f.mat = {**f.mat, **spec.get("finishes", {})}
    urban_roofs._rim(f, tag, eave, spec, flush, walls, ring, [group], cells)
    roof = f.mat["roof"]
    faces = [
        form_parts.roof_face([(*p, eave + planes.value(slope, p)) for p in poly], roof)
        for poly, slope in cells
    ]
    urban_roofs._mesh(f, tag + "/skin", faces, {"iron": roof}, True)
    spec["peak"] = spec["top"] = eave + spec["rise"]
    f.design.setdefault("roofs", []).append(spec)


def add_hip(f, tag, box, eave, spec):
    """Drop all four ends to the eaves with a common pitch."""
    _add(f, tag, box, eave, spec, "hip")


def add_gambrel(f, tag, box, eave, spec):
    """Close the broken pitches and gable end walls on either ridge axis."""
    _add(f, tag, box, eave, spec, "gambrel")


def _samples(site, box):
    """One median return per half-metre cell limits dense scan-line bias."""
    l, a, r, b = box
    grid = defaultdict(list)
    for x, y, z in site.get("roof_points", ()):
        if l <= x <= r and a <= y <= b and math.isfinite(z) and z > 1.5:
            grid[math.floor(2 * x), math.floor(2 * y)].append((x, y, z))
    return [tuple(map(median, zip(*grid[k]))) for k in sorted(grid)]


def _runs(box, points, form, axis, ridge=None):
    """Normalised height above the fascia for a unit rise."""
    x, y, r, b = box
    dx = (r - x) / 2 + OVERHANG
    dy = (b - y) / 2 + OVERHANG
    run = min(dx, dy) if form == "hip" else dx if axis == "y" else dy
    values = []
    for u, v, _ in points:
        a = min(u - x, r - u) + OVERHANG
        c = min(v - y, b - v) + OVERHANG
        if ridge is not None:
            s, l, h = (u, x, r) if axis == "y" else (v, y, b)
            t = min(
                (s - l + OVERHANG) / (ridge - l + OVERHANG),
                (h - s + OVERHANG) / (h - ridge + OVERHANG),
            )
        else:
            t = (min(a, c) if form == "hip" else a if axis == "y" else c) / run
        if form == "gambrel":
            t = min(
                t * BREAK_RISE / BREAK_RUN,
                1 - (1 - t) * (1 - BREAK_RISE) / (1 - BREAK_RUN),
            )
        values.append(t)
    return run, values


def _section(t, z):
    """Estimate edge and rise, reducing the influence of dormers and extensions.

    Start from separated band medians. Refine the same two parameters against
    all returns within a metre of the section, downweighting larger residuals.
    """
    bins = defaultdict(list)
    for u, h in zip(t, z):
        bins[int(10 * u)].append((u, h))
    bands = [tuple(map(median, zip(*bins[i]))) for i in sorted(bins)]
    slopes = [
        (k - h) / (v - u) for (u, h), (v, k) in combinations(bands, 2) if v - u > 0.24
    ]
    if not slopes:
        return None
    rise = median(slopes)
    edge = median(h - rise * u for u, h in zip(t, z))
    for _ in range(3):
        weights = [max(0, 1 - (h - edge - u * rise) ** 2) ** 2 for u, h in zip(t, z)]
        n = sum(weights)
        if n < 5:
            return None
        center = sum(w * u for u, w in zip(t, weights)) / n
        var = sum(w * (u - center) ** 2 for u, w in zip(t, weights))
        if var < n * 0.008:
            return None
        rise = sum(w * (u - center) * h for u, h, w in zip(t, z, weights)) / var
        edge = sum(w * h for w, h in zip(weights, z)) / n - rise * center
    # A large inferred shift can extrapolate a slope through the occupied
    # floor. Re-estimate the peak at the minimum possible kit plate.
    if edge < 2.72 + planes.SEAT:
        edge = 2.72 + planes.SEAT
        slopes = [(h - edge) / u for u, h in zip(t, z) if u >= 0.45]
        if not slopes:
            return None
        rise = median(slopes)
    return edge - planes.SEAT, edge + rise


def _error(t, z, plate, peak, flat):
    edge = plate if flat else plate + planes.SEAT
    return [abs(h - edge - u * (peak - edge)) for u, h in zip(t, z)]


def _ridges(box, points, form, axis):
    """Always try the centre. Require independent samples on both slopes
    before shifting a gable. Keep the ridge inside the central half."""
    yield None
    if form not in ("front_gable", "side_gable"):
        return
    i = 0 if axis == "y" else 1
    span = box[i + 2] - box[i]
    for shift in (-0.25, -0.2, -0.1, 0.1, 0.2, 0.25):
        ridge = box[i] + span * (0.5 + shift)
        left = sum(p[i] < ridge for p in points)
        if min(left, len(points) - left) >= max(8, len(points) * 0.12):
            yield ridge


def _candidates(box, points, primary):
    """Compare fits over identical support. Prefer a simpler roof on close ties."""
    z = [h for _, _, h in points]
    if len(z) < 12:
        return {}
    mid = median(z)
    fits = {
        ("flat", primary): (
            sum(min(abs(h - mid), 1) for h in z) / len(z),
            mid,
            mid,
            None,
        )
    }
    for form, axis in (
        ("front_gable", "y"),
        ("side_gable", "x"),
        ("hip", primary),
        ("gambrel", "x"),
        ("gambrel", "y"),
    ):
        for ridge in _ridges(box, points, form, axis):
            run, t = _runs(box, points, form, axis, ridge)
            fit = _section(t, z)
            if fit is None:
                continue
            plate, peak = fit
            slope = (peak - plate - planes.SEAT) / run
            if not 0.09 < slope < 1.5:
                continue
            errors = _error(t, z, plate, peak, False)
            penalty = {"hip": 0.05, "gambrel": 0.11}.get(form, 0.035)
            if ridge is not None:
                penalty += 0.04
            score = sum(min(err, 1) for err in errors) / len(z) + penalty
            if (form, axis) not in fits or score < fits[form, axis][0]:
                fits[form, axis] = score, plate, peak, ridge
    return fits


def _clamp(x, low, high):
    return max(low, min(high, x))


def fit_roof(site, reading=None, box=None):
    """Fit the main volume only. Unknown image fields leave estimates in place.

    A positive floor count describes full-height wall levels, excluding lofts.
    A supported reading controls the silhouette. Report measured disagreement
    and any fallback in evidence so a draft can be held for review.
    """
    if box is None:
        xs, ys = zip(*site["envelope"])
        box = min(xs), min(ys), max(xs), max(ys)
    _bounds(box)
    x, y, r, b = box
    primary = "x" if r - x >= b - y else "y"
    reading = reading or {}
    observed = reading.get("roof")
    levels = reading.get("floors")
    require(
        observed
        in (None, "unknown", "hip", "flat", "front_gable", "side_gable", "gambrel"),
        "Unknown roof observation",
    )
    require(
        levels is None or (type(levels) is int and levels > 0), "Invalid floor count"
    )
    points = _samples(site, box)
    z = sorted(h for _, _, h in points)
    fits = _candidates(box, points, primary)
    flags = []
    if fits:
        best = min(fits, key=fits.get)
        inferred = best[0]
        typical = fits[best][1]
    else:
        flags.append("sparse_returns")
        inferred = "front_gable" if primary == "y" else "side_gable"
        typical = site.get("eave") or (site.get("height") or 7.5) - 1.5
    count = max(1, round(typical / 3.25))
    if not fits:
        count = site.get("floor_count") or count
    form = observed if observed and observed != "unknown" else inferred
    if fits and form != inferred:
        flags.append("roof_disagreement")
    options = [k for k in fits if k[0] == form]
    axis = (
        min(options, key=fits.get)[1]
        if options
        else {"front_gable": "y", "side_gable": "x"}.get(form, primary)
    )
    ridge_at = fits[form, axis][3] if options else None
    run, t = _runs(box, points, form, axis, ridge_at)
    flat = form == "flat"
    floors = levels or count
    if options:
        _, plate, peak, _ = fits[form, axis]
        if not levels:
            floors = max(1, round(plate / 3.25))
    elif flat:
        plate = peak = site.get("height") or site.get("eave") or 3.0 * floors
    else:
        flags.append("estimated_pitch")
        plate = site.get("eave") or 3.0 * floors
        peak = z[round(0.94 * (len(z) - 1))] if len(z) >= 12 else site.get("height")
        if not peak or peak < plate + 0.45:
            pitch = {"gambrel": 0.86, "hip": 0.38}.get(form, 0.54)
            peak = plate + planes.SEAT + run * pitch
    if fits and count != floors:
        flags.append("floor_disagreement")
    # Keep enough full-height wall for the shared entrance and window kit.
    upper = 4.2 if floors == 1 and flat else 3.75 * floors
    eave = _clamp(plate, 2.72 * floors, upper)
    if abs(eave - plate) > 0.35:
        flags.append("plate_adjusted")
    low = max(0.32, run * (0.48 if form == "gambrel" else 0.1))
    rise = 0 if flat else _clamp(peak - eave - planes.SEAT, low, min(5.5, 1.3 * run))
    ridge = eave if flat else eave + planes.SEAT + rise
    errors = _error(t, [h for _, _, h in points], eave, ridge, flat)
    if errors and median(errors) > 0.55:
        flags.append("poor_height_fit")
    result = {
        "floors": floors,
        "eave_m": round(eave, 3),
        "ridge_m": round(ridge, 3),
        "roof_form": form,
        "axis": axis,
        "pitch_deg": round(math.degrees(math.atan(rise / run)), 1),
        "evidence": {
            "cells": len(points),
            "inferred_roof": inferred,
            "inferred_floors": count,
            "roof_observed": form == observed,
            "floors_observed": levels is not None,
            "median_error_m": round(median(errors), 3) if errors else None,
            "flags": flags,
        },
    }
    if ridge_at is not None:
        result["ridge_at_m"] = round(ridge_at, 3)
    return result
