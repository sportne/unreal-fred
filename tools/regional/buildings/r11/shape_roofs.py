"""Estimate R11 kit roofs from reference cues and front-frame 3DEP points."""

from copy import deepcopy
from itertools import pairwise

from experiment import np, residuals, sh

# isort: split
import assembly
import massing
from fit import Fit


def _cross(boxes):
    """Fit the side gable to the entire street face up to the first setback."""
    front = [r for r in boxes if r[1] == 0]
    if not front:
        raise ValueError("no street roof")
    left, right = min(r[0] for r in front), max(r[2] for r in front)
    depth = min(r[3] for r in front)
    body = [left, 0, right, depth]
    roofs = [(body, "gable", "x")]
    if len(boxes) == 1:
        # A small centered street gable runs back into the main ridge.
        mid = (left + right) / 2
        half = min(2.1, (right - left) * 0.25)
        roofs.append(([mid - half, 0, mid + half, depth / 2], "gable", "y"))
        return roofs

    # Only a wing contained between the two ends can join the main ridge.
    ends = [r for r in boxes if left <= r[0] < r[2] <= right and r[1] < depth and r[3] > depth + 1]
    wing = max(ends, key=lambda r: r[3], default=None)
    if wing:
        roofs.append(([wing[0], depth / 2, wing[2], wing[3]], "gable", "y"))
    for rect in boxes:
        if rect == wing or (rect in front and rect[3] == depth):
            continue
        a, b, c, d = rect
        if left <= a < c <= right:
            b = max(b, depth)
        if d > b:
            roofs.append(([a, b, c, d], "hip", "x" if c - a >= d - b else "y"))
    return roofs


def _layout(boxes, cue):
    kind = cue["roof"]
    axis = {"parallel": "x", "perpendicular": "y", "auto": None}[cue["ridge"]]
    if kind == "cross":
        if axis == "y":
            raise ValueError("cross layout expects a side gable")
        return _cross(boxes)
    if kind == "flat":
        return [(r, "flat", "x") for r in boxes]
    if kind not in ("hip", "gable"):
        raise ValueError("unknown roof cue")
    if cue.get("rear_gable") and len(boxes) == 1:
        a, b, c, d = boxes[0]
        mid = (b + d) / 2
        if kind != "hip" or axis == "x" or d - b < c - a:
            raise ValueError("rear gable expects a deep plan with a street hip")
        return [([a, b, c, mid], "hip", "y"), ([a, mid, c, d], "gable", "y")]
    return [
        (
            r,
            kind,
            (axis if not i else None) or ("x" if r[2] - r[0] >= r[3] - r[1] else "y"),
        )
        for i, r in enumerate(boxes)
    ]


def finish(rows, cue):
    """Apply the same red to the hip and porch skins, preserving trim and linked meshes."""
    if not cue.get("red_roof"):
        return rows
    slots = {"r9_hip": "slate", "r9_porch_roof": "iron"}
    return [
        dict(r, overrides={**r["overrides"], slots[r["mesh"]]: "oxblood"}) if r["mesh"] in slots else r
        for r in rows
    ]


def _profile(rect, kind, axis, xy, z, eave, ceiling, minimum=0.18, adjust=(0, 1)):
    if kind == "flat":
        rise, fallback = 0.15, False
        unit = np.ones(len(xy))
    else:
        i = "xy".index(axis)
        size = np.subtract(rect[2:], rect[:2])
        dist = np.minimum(xy - rect[:2], rect[2:] - xy) / size
        unit = 2 * dist[:, 1 - i]
        if kind == "hip":
            unit = np.minimum(unit, dist[:, i] * (12 / 3.8))
        # Bound the pitch even under dense canopy. Prefer moderate runs
        # when no informative returns distinguish a ridge from an eave.
        span = size[1 - i]
        lower = min(ceiling, span * minimum)
        upper = min(ceiling, span * 0.46)
        default = min(ceiling, span * 0.30)
        options = np.linspace(lower, upper, 41)
        errors = abs(z - eave - options[:, None] * unit)
        score = np.maximum(0, 1 - (errors / 0.45) ** 2) @ unit
        best = int(np.argmax(score))
        fallback = bool(score[best] < max(3, 0.15 * unit.sum()))
        rise = default if fallback else options[best]
    peak = round(float(eave + rise), 3)
    if adjust != (0, 1):
        dz, factor = adjust
        rise = (peak - eave) * factor
        if rise > 4.01:
            raise ValueError("pitch limit")
        eave += dz
        peak = eave + rise
    hits = int(np.sum(abs(z - eave - (peak - eave) * unit) <= 0.45))
    return {
        "kind": kind,
        "axis": axis,
        "eave": eave,
        "peak": peak,
        "support": hits,
        "samples": len(z),
        "fallback": fallback,
        "ridge_fraction": 0.5,
    }


def refine(record, mass, cue, adjust=(0, 1)):
    """Return a new mass, with an unchanged wall outline and shared eave."""
    result = deepcopy(mass)
    if cue["roof"] == "keep":
        return result, []
    layout = _layout(result["boxes"], cue)
    boxes = [rect for rect, _, _ in layout]
    if not sh.union_all([sh.box(*r) for r in boxes]).equals(sh.Polygon(result["outline"])):
        raise ValueError("changed roof coverage")
    plan = record["plan"]
    origin, frame, _, _ = massing._front_frame(plan)
    points = np.asarray(record["xyz"], dtype=float).reshape(-1, 3)
    xy = (points[:, :2] - origin) @ frame
    z = points[:, 2]
    free = z > plan["ground"] + 2.2
    eave = result["eave"]
    specs = []
    notes = []
    for i, (rect, kind, axis) in enumerate(layout):
        mask = free & ((rect[:2] <= xy) & (xy <= rect[2:])).all(axis=1)
        free[mask] = False
        ceiling = 4.0
        if i and cue["roof"] == "cross":
            ceiling = (specs[0]["peak"] - specs[0]["eave"]) / adjust[1]
        minimum = 0.18
        if cue.get("rear_gable"):
            # Insist on a visible hip with a taller gable behind it.
            minimum = 0.24 if kind == "hip" else 0.27
        spec = _profile(rect, kind, axis, xy[mask], z[mask], eave, ceiling, minimum, adjust)
        if spec["fallback"]:
            notes.append(f"Roof {i} pitch estimated with weak 3DEP support")
        specs.append(spec)
    support = sum(s["support"] for s in specs)
    total = sum(s["samples"] for s in specs)
    basis = f"Reference form, 2022 3DEP pitch, {support}/{total} within 0.45 m, first box per point"
    result.update(
        boxes=boxes,
        roofs=specs,
        eave=eave + adjust[0],
        peak=max(s["peak"] for s in specs),
        roof_basis=basis,
    )
    return result, notes


def _step(mass):
    """Keep the cross gable up to a rear wall step. Never divide an exterior bay."""
    boxes, specs = mass["boxes"], mass["roofs"]
    if mass["levels"] != 2 or len(boxes) < 3:
        return None
    if [(s["kind"], s["axis"]) for s in specs[:2]] != [("gable", "x"), ("gable", "y")]:
        return None
    front, back = boxes[:2]
    ring = mass["outline"]
    body = sh.Polygon(ring)
    edges = [sh.LineString([a, b]) for a, b in pairwise(ring + ring[:1])]
    for cut in sorted({y for _, y in ring if front[3] + 1 < y < back[3] - 2}):
        tail = [*back[:3], cut]
        high = sh.box(*front).union(sh.box(*tail))
        wing = sh.orient_polygons(body.difference(high))
        if not isinstance(wing, sh.Polygon) or wing.interiors or wing.bounds[1] < front[3]:
            continue
        if all(wing.covers(e) or high.covers(e) for e in edges):
            return high, wing, tail
    return None


def lower_rear(record, mass, grade, obstacles, rows, entry):
    """Optional low addition for a documented stepped rear. Return None on weak support."""
    step = _step(mass)
    if not step or entry["porch"]:
        return None
    high, wing, tail = step
    plan = record["plan"]
    origin, frame, _, source = massing._front_frame(plan)
    points = np.asarray(record["xyz"], dtype=float).reshape(-1, 3)
    xy = (points[:, :2] - origin) @ frame
    core = source.intersection(wing).buffer(-0.35)
    mask = sh.contains_xy(core, *xy.T) & (points[:, 2] > plan["ground"] + 2.2)
    z = points[mask, 2]
    if len(z) < 12:
        return None
    deck = entry["deck"]
    levels = deck + np.arange(2.75, 4.35, 0.05)
    cap = round(float(levels[np.argmax((abs(levels[:, None] - z) <= 0.45).sum(1))]), 3)
    hits = abs(z - cap) <= 0.45
    coverage = sh.MultiPoint(xy[mask][hits]).convex_hull.intersection(wing).area / wing.area
    if hits.sum() < max(12, len(z) / 3) or coverage < 0.3 or cap > mass["eave"] - 1:
        return None
    low = round(cap - 0.15, 3)
    height = low - deck
    ring = mass["outline"]
    body = sh.Polygon(ring)
    blocked = assembly.frontage(plan)[2]
    h = Fit(
        plan,
        plan["front"],
        entry["finish"],
        deck,
        entry["footing"],
        [deck + 0.69],
        (1.04, min(1.65, height - 1.09)),
    )
    replace = []
    corners = set()
    for i, (a, b) in enumerate(pairwise(ring + ring[:1])):
        if wing.covers(sh.LineString([a, b])):
            replace.append(f"{h.site}/wall/{i}/")
            edge = assembly.Edge(a, b)
            bays = assembly.bays(edge, False, body, obstacles, blocked)
            assembly.exterior(h, f"wing/wall/{i}", edge, low, bays, None, grade, obstacles, height)
        if not high.covers(sh.Point(a)):
            corners.add(f"{h.site}/corner/{i}")
            if obstacles.disjoint(sh.box(a[0] - 0.07, a[1] - 0.07, a[0] + 0.07, a[1] + 0.07)):
                h.corner(f"wing/{i}", *a, low)
    for i, (a, b) in enumerate(pairwise(wing.exterior.coords)):
        if high.covers(sh.LineString([a, b])):
            edge = assembly.Edge(b, a)
            clear = obstacles.disjoint(edge.strip(*edge.span, 0, 0.06))
            h.wall(f"wing/junction/{i}", b, a, mass["eave"], cornice=clear)

    # The full-height gable terminates at the step. Tile the lower cap
    # exactly once even where the original pitched boxes overlapped.
    replace.extend(f"{h.site}/roof/{i}/" for i in range(1, len(mass["boxes"])))
    boxes = [mass["boxes"][0], tail]
    specs = deepcopy(mass["roofs"][:2])
    assembly.roof(h, 1, tail, specs[1], obstacles, body)
    for x, y, width, depth in assembly.bases(list(wing.exterior.coords[:-1])):
        rect = [x, y, x + width, y + depth]
        spec = {"kind": "flat", "axis": "x", "eave": low, "peak": cap}
        assembly.roof(h, len(boxes), rect, spec, obstacles, body)
        boxes.append(rect)
        specs.append(spec)
    remaining = [r for r in rows if r["id"] not in corners and not r["id"].startswith(tuple(replace))]
    candidate = remaining + list(h.items.values())
    errors, total = residuals(
        dict(record, plan=dict(plan, model=None)), {"before": rows, "after": candidate}
    )
    if len(errors["after"]) != total or not total:
        return None
    before, after = (float(np.median(errors[k])) for k in ("before", "after"))
    if before - after < 0.45:
        return None
    detail = {
        "levels": 1,
        "peak": cap,
        "samples": len(z),
        "hits": int(hits.sum()),
        "support_area_fraction": round(coverage, 3),
        "shared_median_m": round(before, 3),
        "lower_median_m": round(after, 3),
    }
    return candidate, dict(
        entry,
        wing=detail,
        roof_boxes=boxes,
        roof_specs=specs,
        windows=sum(r["mesh"] == "r9_sash" for r in candidate),
    )
