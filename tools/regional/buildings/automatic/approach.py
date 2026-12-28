"""Optional second pass using an approach cue, never a new observation of a door.

Use the frozen result if an independent entrance is known, access is blocked,
or the footprint cannot support the indicated side. All dimensions are metres.
"""

import sys
from copy import deepcopy
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from automatic import generate_entry as entry
from automatic import generate_plan as plan
from automatic import generator
from storefronts.form import require
from urban.urban_sites import grade


def _side(site, x, side):
    left, right = site.get("front_span", [0, site["width"]])
    position = (x - left) / (right - left)
    if side == "left":
        return position < 0.43
    if side == "right":
        return position > 0.57
    return 0.33 <= position <= 0.67


def _linked(site):
    """A spatial coincidence alone cannot make a neighbor part of the house."""
    items = {
        p["id"]: p for key in ("neighbors", "auxiliary") for p in site.get(key, [])
    }
    for p in items.values():
        if (
            p.get("addressed") is False
            and p.get("linked") is True
            and p.get("inventory_parent") == site["id"]
        ):
            yield p, plan.sh.Polygon(p["footprint"])


def _stoop(site, steps):
    """Small rectangular or clipped platform, shallow and against the street wall."""
    matches = []
    for p, shape in _linked(site):
        if p.get("has_owner") is not False or not shape.is_valid:
            continue
        l, y, r, t = shape.bounds
        x = (l + r) / 2
        if not (
            1.5 <= r - l <= min(3.15, 0.48 * site["width"])
            and 0.55 <= -y <= 1.62
            and abs(t) < 0.1
            and -0.05 <= l < r <= site["width"] + 0.05
            and _side(site, x, steps)
            and shape.area / shape.envelope.area >= 0.7
        ):
            continue
        # Require ground beneath the center of the landing, including the
        # chamfered corners of a shallow platform, not just its bounding box.
        if shape.buffer(0.06).covers(plan.sh.box(x - 0.59, 0.8 * y, x + 0.59, -0.1)):
            matches.append((p["id"], [-y, l, r]))
    require(len(matches) <= 1, "Ambiguous front platforms")
    return matches[0] if matches else (None, None)


def _recess(site, volumes, projection):
    """Find a covered run beside one projecting end, in the original frame."""
    first = min(v["box"][1] for v in volumes)
    wings = [
        (i, v["box"])
        for i, v in enumerate(volumes)
        if v["box"][1] == first
        and _side(site, (v["box"][0] + v["box"][2]) / 2, projection)
    ]
    require(len(wings) == 1, "No separate projecting end")
    index, (x, y, r, t) = wings[0]
    require(t - y >= 0.7, "No usable projection")
    opposite = "left" if projection == "right" else "right"
    items = []
    for p, shape in _linked(site):
        if not p.get("has_owner") or not shape.is_valid:
            continue
        a, b, c, d = shape.bounds
        if not (
            0.9 <= d - b <= 3.35
            and c - a >= 1.65
            and abs(d - t) <= 0.15
            and abs(b - y) <= 0.3
            and shape.area / shape.envelope.area >= 0.92
            and _side(site, (a + c) / 2, opposite)
        ):
            continue
        if abs(c - x if projection == "right" else a - r) <= 0.2:
            items.append((p["id"], [d - b, a, c]))
    require(len(items) <= 1, "Ambiguous cover beside a projection")
    owner, strip = items[0] if items else (None, None)
    return index, opposite, owner, strip


def _garage(site, profile, index, side, blocked):
    """A pair of solid, recessed vehicle leaves above a single low apron."""
    v = profile["volumes"][index]
    l, y, r, _ = v["box"]
    w = round(min(3.85, 0.79 * (r - l)), 3)
    require(w >= 2.72 and r - l <= 7, "Vehicle opening needs a distinct broad bay")
    x = (l + r) / 2
    half, depth = w / 2 + 0.075, 0.77
    require(
        not blocked.intersects(
            plan.strip("front", y, x - half, x + half, depth + 0.05)
        ),
        "Vehicle apron is obstructed",
    )
    require(y - depth > site["walk"][1], "No yard for a vehicle apron")
    levels = [
        grade(site, x + i * half / 12, y - j * depth / 2)
        for j in range(3)
        for i in range(-12, 13)
    ]
    # Let the higher edge set the sill. A steep crossfall needs a graded
    # driveway instead of the horizontal apron this kit can produce.
    z = round(max(levels) + 0.039, 4)
    require(
        z - 0.012 - min(levels) < 0.145 and z - 0.036 > v["z"],
        "One apron would not fit the measured grade",
    )
    height = round(min(0.65 * w, v["top"] / v["levels"] - z - 0.29), 3)
    require(height >= 2.04, "Insufficient headroom for a vehicle")
    profile["patterns"]["garage"] = {
        "kind": "door",
        "role": "garage",
        "width": w,
        "height": height,
        "depth": 0.16,
        "leaves": 2,
        "paneled": True,
        "casing": True,
        "leaf": profile["finishes"]["trim"],
        "landing": {"depth": depth, "extra": 0.15, "rails": False, "finish": "cast"},
    }
    v["walls"]["front"] = [{"use": "garage", "at": [x], "z": z}]
    profile["decisions"]["garage"] = {
        "side": side,
        "opening_m": w,
        "apron_depth_m": depth,
        "grade_clearance_m": [
            round(z - 0.012 - level, 4) for level in (max(levels), min(levels))
        ],
        "estimate": "Two solid leaves and a local apron. Driveway and operation unverified.",
    }


def _rebuild(site, first, cues, hints):
    record = deepcopy(first["record"])
    decisions = record["decisions"]
    steps, garage = hints.get("steps"), hints.get("garage")
    projection = garage or hints.get("projection")
    volumes = record["volumes"]
    strip, owner, stoop = decisions.get("porch_strip"), decisions.get("porch_id"), None
    if projection:
        index, opposite, owner, strip = _recess(site, volumes, projection)
        require(
            cues.get("porch") == "partial" and not decisions.get("porch_id"),
            "No independently indicated partial cover",
        )
        require(
            steps in (None, "center", opposite), "Conflicting approach and projection"
        )
    elif steps and not owner and cues.get("porch") == "none":
        stoop, strip = _stoop(site, steps)
    blocked = plan.obstacles(site, owner or stoop)
    bays = entry.bays(site, volumes, blocked, cues, strip if not projection else None)
    if projection:
        # The kit's regular porch control assumes the first street plane.
        # Fit a local run at the actual recess, including its own elevation.
        x, y, r, t = volumes[index]["box"]
        run = [
            b
            for b in bays
            if b.room != index
            and abs(b.plane - t) < 0.16
            and (b.right <= x + 0.02 if projection == "right" else b.left >= r - 0.02)
        ]
        require(run, "Missing a free bay on the recessed face")
        left, right = min(b.left for b in run), max(b.right for b in run)
        if strip:
            left, right = max(strip[1], left), min(strip[2], right)
        left, right = left + 0.075, right - 0.075
        n = max(1, min(len(run), int((right - left) / 1.56)))
        require(
            right - left >= 1.55 and len({b.room for b in run}) == 1,
            "Recess is divided or too narrow",
        )
        require(
            _side(site, (left + right) / 2, opposite),
            "Recess crosses the opposite half",
        )
        step = (right - left) / n
        candidates = [
            entry.Bay(
                run[0].room,
                "front",
                left + i * step,
                left + (i + 1) * step,
                run[0].plane,
            )
            for i in range(n)
        ]
        bays = candidates + [
            b for b in bays if b not in run and (not garage or b.room != index)
        ]
        # A full cover on the recessed room spans only part of the house.
        decisions.update(porch="full", setback_m=round(t - y, 3))
        if owner:
            decisions["porch_id"] = owner
        if steps == "center":
            steps = projection
    else:
        candidates = [b for b in bays if _side(site, b.center, steps)]
        if strip:
            candidates = [b for b in candidates if strip[1] < b.center < strip[2]]
        require(candidates, "No clear bay on the indicated side")
    if stoop:
        decisions["stoop_id"] = stoop
    # Regenerate the affected wall rows and attached details against the
    # frozen roof, floor heights and volumes. Do not alter the source cues.
    for v in volumes:
        v["walls"] = {}
    record["attachments"] = {}
    record["courses"] = {k: v for k, v in record["courses"].items() if k == "soffit"}
    record["surround"].pop("paving", None)
    fitting = candidates if projection or stoop else bays
    # For a shallow stoop, constrain the solver to the mapped platform only.
    doors, _ = entry.entry(
        site, record, blocked, fitting, {"entry": steps or "center"}, decisions
    )
    require(
        len(doors) == 1 and doors[0] in candidates,
        "Approach fit escaped its supported run",
    )
    if stoop:
        walls = volumes[doors[0].room]["walls"]["front"]
        walls[0]["set"]["landing"]["rails"] = True
    if projection:
        require(
            decisions["porch"] in ("partial", "full"), "Recess does not support a porch"
        )
        decisions.update(
            porch="partial",
            setback_m=first["decisions"]["setback_m"],
            projection_m=round(t - y, 3),
        )
        if strip:
            decisions["porch_strip"] = strip
        if garage:
            _garage(site, record, index, garage, blocked)
    decisions.update(
        entry_estimated=True,
        bays=len(bays) + int(bool(garage)),
        approach_estimates=hints,
        consumed_ids=[x for x in (owner, stoop) if x],
    )
    record["evidence"]["estimates"] = {
        "approach": hints,
        "limitation": "The location of the pedestrian door is inferred from the approach.",
    }
    generator._windows(site, record, bays, doors, blocked)
    generator._courses(record, blocked)
    if garage:
        # End the foundation at the two garage jambs instead of carrying
        # its projecting band across a recessed vehicle opening.
        base = record["courses"].get("foundation", {}).get("boxes", [])
        l, y, r, _ = volumes[index]["box"]
        base[:] = [
            box for box in base if not (box[4] == y and box[0] >= l and box[3] <= r)
        ]
    result = generator.assemble(site, record)
    if garage:
        (door,) = [d for d in result["design"]["doors"] if d.get("role") == "garage"]
        (pad,) = [p for p in result["design"]["landings"] if p["door"] == door["id"]]
        require(pad["steps"] == 1, "Vehicle apron would require a stair")
    return result


def refine(site, cues, hints):
    """Apply approach estimates only when a first-pass street entrance exists."""
    first = generator.generate(site, cues)
    hints = {
        k: v
        for k, v in (hints or {}).items()
        if k in ("steps", "garage", "projection") and v in ("left", "right", "center")
    }
    if (
        not hints
        or first.get("hold")
        or not first["decisions"]["entry_estimated"]
        or first["decisions"]["entrance_side"] != "front"
        or hints.get("garage") == "center"
        or hints.get("projection") == "center"
        or (
            "garage" in hints
            and hints["garage"] != hints.get("projection", hints["garage"])
        )
    ):
        return first
    try:
        return _rebuild(site, first, cues or {}, hints)
    except ValueError:
        return first
