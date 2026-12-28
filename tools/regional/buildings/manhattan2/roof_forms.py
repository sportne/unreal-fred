"""Street-relative roof treatments for the offline Manhattan follow-up.

Fit above the existing eaves. Geometry decisions see only the roof observation,
floor-corrected box dimensions and local returns. The example index supplies
adjustable defaults and separately identifies the development replays.
"""

import json
import re
from copy import deepcopy
from pathlib import Path

import sites

# isort: split
# sites locates the R11 package and the cached NumPy and Shapely wheels.
import assembly
import massing
from experiment import grade, local_site, require, residuals, shape
from facade_parts import _local
from fit import Fit, transform
from inspect_fit import inspect_fit
from shape_dormer import add_dormer

np, sh = sites.np, sites.sh
LIBRARY = json.loads(Path(__file__).with_name("roof_examples.json").read_bytes())
PARAMS = LIBRARY["parameters"]


def _feature(key):
    return [r["id"] for r in LIBRARY["examples"] if key in r["features"]]


def _cue(obs):
    """Prefer a structured roof_cue. Otherwise normalize only the roof field.

    'axis' describes the ridge in frontage coordinates, x parallel to the
    street and y perpendicular. A missing axis preserves a plausible fitted
    direction. 'dormers' and 'lights' specify separate caps and sashes per cap.
    """
    if "roof_cue" in obs:
        data = obs["roof_cue"]
        require(isinstance(data, dict), "Invalid roof controls")
        cue = {"axis": None, "steep": False, "dormers": 0, "lights": 1, "small": False}
        require(set(data) <= {*cue, "kind"}, "Unknown roof control")
        cue.update(data)
    else:
        text = " ".join(re.findall(r"[a-z0-9]+", str(obs.get("roof", "")).lower()))
        words = set(text.split())
        require(
            not words
            & {
                "unknown",
                "obscured",
                "unseen",
                "unclear",
                "not",
                "neighbor",
                "adjacent",
                "gambrel",
                "mansard",
                "clipped",
            },
            "Unclear roof form",
        )
        hip = bool(words & {"hip", "hips", "hipped"})
        gable = bool(words & {"gable", "gables", "gabled"})
        flat = bool(words & {"flat", "flatter"})
        cross = bool(words & {"cross", "intersecting", "intersect", "crossing"})
        axis = None
        if (
            re.search(r"\b(side|parallel) (?:facing )?gabl", text)
            or "parallel" in words
        ):
            axis = "x"
        elif (
            re.search(r"\b(front|street) (?:facing )?gabl", text)
            or "perpendicular" in words
        ):
            axis = "y"
        if "shed" in words or "mono pitch" in text or "monopitch" in words:
            kind = "shed"
        elif flat and (gable or "pitched" in words):
            kind = "range"
        elif flat:
            kind = "flat"
        elif hip and gable:
            kind = "ambiguous" if "or" in words else "hip-gable"
        elif hip:
            kind = "hip"
        elif gable and words & {"centered", "centred"} and "front" in words:
            kind = "centered"
        elif cross and gable:
            kind = "cross"
        elif gable or "pitched" in words:
            kind = "gable"
        else:
            raise ValueError("No supported roof form")
        small = bool(words & {"small", "narrow"})
        cfg = PARAMS["dormer"]
        count = 0
        if words & {"dormer", "dormers"} and not re.search(
            r"\b(?:no|without) .*?dormer", text
        ):
            count = (
                1 if "dormer" in words else cfg["several"] if small else cfg["plural"]
            )
            for n, term in enumerate(("one", "two", "three", "four"), 1):
                if term in words or str(n) in words:
                    count = n
                    break
        grouped = kind == "hip" or bool(words & {"grouped", "multiple", "triplet"})
        cue = {
            "kind": kind,
            "axis": axis,
            "steep": "steep" in words,
            "dormers": count,
            "lights": 3 if grouped and count else 1,
            "small": small,
        }
    kind = cue.get("kind")
    require(
        kind
        in (
            "gable",
            "hip",
            "range",
            "flat",
            "shed",
            "cross",
            "centered",
            "hip-gable",
            "ambiguous",
        ),
        "Unsupported roof form",
    )
    require(
        cue["axis"] in (None, "x", "y")
        and type(cue["steep"]) is bool
        and type(cue["small"]) is bool,
        "Invalid roof option",
    )
    require(
        type(cue["dormers"]) is int
        and 0 <= cue["dormers"] <= 6
        and type(cue["lights"]) is int
        and 1 <= cue["lights"] <= 3,
        "Invalid dormer count",
    )
    if cue["dormers"]:
        require(
            kind in ("gable", "cross")
            or (kind == "hip" and cue["dormers"] == 1 and cue["lights"] == 3),
            "Unsupported dormer arrangement",
        )
    return cue


def _points(record):
    plan = record["plan"]
    origin, frame, _, source = massing._front_frame(plan)
    pts = np.asarray(record["xyz"], float).reshape(-1, 3)
    xy = (pts[:, :2] - origin) @ frame
    mask = (pts[:, 2] > plan["ground"] + 2.2) & sh.contains_xy(
        source.buffer(-0.2), *xy.T
    )
    require(mask.sum() >= 8, "Too few usable roof returns")
    return xy[mask], pts[mask, 2]


def _inside(rect, xy):
    return ((xy >= rect[:2]) & (xy <= rect[2:])).all(1)


def _spec(kind, axis, eave, rise, z, unit, fallback=False):
    return {
        "kind": kind,
        "axis": axis,
        "eave": eave,
        "peak": round(float(eave + rise), 3),
        "samples": len(z),
        "support": int((abs(z - eave - rise * unit) <= 0.45).sum()),
        "fallback": fallback,
        "ridge_fraction": 0.5,
    }


def _flat(rect, points, eave):
    xy, z = points
    dz = PARAMS["range"]["flat_thickness_m"]
    return _spec("flat", "x", eave, dz, z[_inside(rect, xy)], 1)


def _rise(unit, dz, lower, upper, default):
    """Tolerate branches and wall hits. Favor support away from the eave."""
    options = np.linspace(lower, upper, 56)
    errors = abs(dz - unit * options[:, None])
    score = np.maximum(0, 1 - (errors / 0.55) ** 2) @ unit
    best = int(np.argmax(score))
    if score[best] < max(2.0, unit.sum() * 0.12):
        return float(default), True
    return float(options[best]), False


def _pitch(rect, points, eave, kind, axis, *, steep=False, max_rise=5.5):
    xy, z = points
    inside = _inside(rect, xy)
    xy, z = xy[inside], z[inside]
    size = np.subtract(rect[2:], rect[:2])
    i = "xy".index(axis)
    dist = np.minimum(xy - rect[:2], rect[2:] - xy) / size
    unit = 2 * dist[:, 1 - i]
    if kind == "hip":
        unit = np.minimum(unit, dist[:, i] * (12 / 3.8))
        unit = (0.09 + 2.45 * unit) / 2.54
    else:
        unit = (0.12 + 2.5 * unit) / 2.62
    cfg = PARAMS[kind]
    run = size[1 - i] / 2
    low = PARAMS["cross"]["steep_min_pitch"] if steep else cfg["min_pitch"]
    upper = min(max_rise, run * cfg["max_pitch"])
    lower = min(upper, run * low)
    default = min(upper, run * max(low, cfg["default_pitch"]))
    rise, weak = _rise(unit, z - eave, lower, upper, default)
    return _spec(kind, axis, eave, rise, z, unit, weak)


def _shed(rect, points, eave):
    """Fit either fall direction along the depth of a narrow range."""
    _, y, _, t = rect
    xy, z = points
    mask = _inside(rect, xy)
    a = (xy[mask, 1] - y) / (t - y)
    z = z[mask]
    cfg = PARAMS["shed"]
    best = None
    for reverse, u in ((False, 1 - a), (True, a)):
        unit = (0.12 + 0.72 * u) / 0.84
        rise, weak = _rise(
            unit, z - eave, cfg["min_pitch"] * (t - y), cfg["max_pitch"] * (t - y), 0.0
        )
        if weak:
            continue
        # The high street edge is extrapolated beyond the measured plane.
        # Keep the raised frieze short where a comparable low slope fits.
        if not reverse and rise > cfg["max_front_rise_m"]:
            lower = cfg["max_front_rise_m"]
            if (abs(z - eave - lower * unit) <= 0.45).sum() >= 0.9 * (
                abs(z - eave - rise * unit) <= 0.45
            ).sum():
                rise = lower
        spec = _spec("shed", "x", eave, rise, z, unit)
        spec["high_edge"] = "rear" if reverse else "front"
        if not best or spec["support"] > best["support"]:
            best = spec
    require(best and best["support"] >= max(8, len(z) * 0.36), "Unclear shed fall")
    return best


def _close_shed(h, i, rect, spec, obstacles):
    x, y, r, t = rect
    eave = spec["eave"]
    sz = (spec["peak"] - eave) / 0.84
    rear = spec["high_edge"] == "rear"
    a, yaw = ((r, t), 180) if rear else ((x, y), 0)
    h.place(
        f"roof/{i}/shed",
        "r9_shed",
        (*a, eave + 0.12 * sz),
        ((r - x) / 5, (t - y) / 4, sz),
        yaw,
        {"stone": "trim", "iron": "zinc"} if spec.get("light") else {"stone": "trim"},
    )
    # Mark a continuous rake fill just as the hand-fitted unequal gable
    # does. This closes the high edge from the cornice to the underside.
    # Run the wall courses up to a short frieze instead of an uninterrupted
    # area of flat trim. Return the trim at the two smooth rake panels.
    height, width = 0.72 * sz, r - x
    h.place(f"roof/{i}/high/fill", "wall_unit", (*a, eave), (width, 1, height), yaw)
    if height > 0.35 and obstacles.disjoint(
        sh.box(x - 0.11, y - 0.11, r + 0.11, t + 0.11)
    ):

        def at(u, v, z):
            return transform((u, v, z), (*a, eave), yaw)

        h.box(
            f"roof/{i}/high/lip",
            at(0, -0.10, height - 0.085),
            (width, 0.11, 0.085),
            yaw=yaw,
        )
        h.box(
            f"roof/{i}/high/frieze",
            at(0, -0.055, height - 0.245),
            (width, 0.065, 0.16),
            yaw=yaw,
        )
        for j, u in enumerate((0, width - 0.11)):
            h.box(
                f"roof/{i}/high/stop/{j}",
                at(u, -0.045, 0),
                (0.11, 0.05, height - 0.245),
                yaw=yaw,
            )


def _mixed(rect, points, eave, direction=None):
    """Locate a sustained elevated range inside a low roof, then fit its ridge.

    A projected cluster suggests the approximate length along the ridge. Try
    symmetric runs of several widths around the high points. Score the whole
    rectangle including the remaining flat portion, so a tiny peak cannot win.
    """
    cfg = PARAMS["range"]
    xy, heights = points
    mask = _inside(rect, xy)
    xy, z = xy[mask], heights[mask] - eave
    raised = (z > cfg["min_relief_m"]) & (z < 5.5)
    require(raised.sum() >= 12, "No sustained ridge above the low range")
    flat = cfg["flat_thickness_m"]
    loss0 = np.minimum(abs(z - flat), 1.5).sum()
    best = None
    for axis in direction or "xy":
        i = "xy".index(axis)
        j = 1 - i
        # Reject isolated high points at the ends. Snap the range to a close
        # outside wall. An interior edge can instead meet the flat cap.
        lo, hi = np.quantile(xy[raised, i], [0.04, 0.96])
        pad = max(0.65, (hi - lo) * 0.11)
        lo = rect[i] if lo - rect[i] < pad + 0.8 else lo - pad
        hi = rect[i + 2] if rect[i + 2] - hi < pad + 0.8 else hi + pad
        if hi - lo < cfg["min_run_m"]:
            continue
        along = (xy[:, i] >= lo) & (xy[:, i] <= hi)
        center = np.median(xy[raised & (z >= np.quantile(z[raised], 0.63)), j])
        span = rect[j + 2] - rect[j]
        step = min(0.28, span / 36)
        for mid in center + np.arange(-4, 5) * step:
            limit = min(mid - rect[j], rect[j + 2] - mid)
            for run in np.linspace(cfg["min_run_m"] / 2, limit, 11):
                if run < cfg["min_run_m"] / 2:
                    continue
                a, b = mid - run, mid + run
                if a < rect[j] + 0.65:
                    a = rect[j]
                if b > rect[j + 2] - 0.65:
                    b = rect[j + 2]
                pos = (xy[:, j] - a) / (b - a)
                active = along & (pos >= 0) & (pos <= 1)
                u = (0.12 + 5 * np.minimum(pos[active], 1 - pos[active])) / 2.62
                dz = z[active]
                if len(dz) < 12:
                    continue
                rise, weak = _rise(u, dz, 0.7, min(5.0, (b - a) * 0.6), 0)
                if weak:
                    continue
                candidate = np.full(len(z), flat)
                candidate[active] = rise * u
                gain = loss0 - np.minimum(abs(z - candidate), 1.5).sum()
                if best is None or gain > best[0]:
                    box = [lo, a, hi, b] if i == 0 else [a, lo, b, hi]
                    spec = _spec("gable", axis, eave, rise, dz + eave, u)
                    best = gain, [round(float(v), 3) for v in box], spec
    require(best and best[0] > 5, "Unclear break between flat and pitched sections")
    _, patch, spec = best
    # Refine the ends using only returns that follow the fitted slope.
    # High branches over a flat back can otherwise extend an entire ridge.
    i = "xy".index(spec["axis"])
    j = 1 - i
    frac = (xy[:, j] - patch[j]) / (patch[j + 2] - patch[j])
    pred = (spec["peak"] - eave) * (0.12 + 5 * np.minimum(frac, 1 - frac)) / 2.62
    good = raised & (abs(z - pred) < 0.55)
    if good.sum() >= 10:
        lo, hi = np.quantile(xy[good, i], [0.03, 0.97])
        if hi - lo >= cfg["min_run_m"]:
            patch[i] = rect[i] if lo < rect[i] + 1.6 else round(float(lo - 0.8), 3)
            patch[i + 2] = (
                rect[i + 2] if hi > rect[i + 2] - 1.6 else round(float(hi + 0.8), 3)
            )
            spec = _pitch(patch, points, eave, "gable", spec["axis"])
    # Remove narrow strips between the end range and the outside wall.
    # A substantial flat wing still keeps its own independent cap.
    for dim in (0, 1):
        snap = min(
            cfg["edge_snap_m"], cfg["max_edge_fraction"] * (rect[dim + 2] - rect[dim])
        )
        for edge in (dim, dim + 2):
            if abs(patch[edge] - rect[edge]) < snap:
                patch[edge] = rect[edge]
    spec = _pitch(patch, points, eave, "gable", spec["axis"])
    remainder = sh.box(*rect).difference(sh.box(*patch))
    require(remainder.area > 1, "No low range remains")
    rest = []
    for polygon in sh.get_parts(remainder):
        require(not polygon.interiors, "Pitch isolated from every exterior edge")
        for x, y, w, d in assembly.bases(list(polygon.exterior.coords[:-1])):
            rest.append([x, y, x + w, y + d])
    return [patch, *rest], [spec, *[_flat(b, points, eave) for b in rest]]


def _shape(cue, boxes, specs, points, notes):
    """Select a family from the visible roof alone, never a neighboring note."""
    rect, main = boxes[0], specs[0]
    x, y, r, t = rect
    eave = main["eave"]
    kind = cue["kind"]
    long_axis = "y" if t - y >= r - x else "x"
    if kind == "ambiguous":
        notes.append(
            "Ambiguous aerial. The scan and existing main form guide the choice."
        )
        if main["kind"] == "hip":
            return "hip", ["hip"]
        require(main["kind"] == "gable", "Unknown primary slope")
        # A return may join a street-parallel gable at the rear. Require
        # support above the old surface, not just a hint of a second ridge.
        if main["axis"] == "x" and len(boxes) == 1:
            cfg = PARAMS["cross"]
            width = min(cfg["max_width_m"], 0.68 * (r - x))
            xy, z = points
            rear = (xy[:, 1] > y + (t - y) * 0.63) & (xy[:, 1] < t - 0.35)
            high = rear & (z > eave + (main["peak"] - eave) * 0.52)
            if high.sum() >= 8:
                mid = float(
                    np.clip(np.median(xy[high, 0]), x + width / 2, r - width / 2)
                )
                wing = [mid - width / 2, (y + t) / 2, mid + width / 2, t]
                # A falling far edge suggests a hip return. A full gable
                # needs height support all the way to the rear cornice.
                end = high & (xy[:, 1] > t - 1.4)
                form = "gable" if end.sum() >= 3 else "hip"
                slope = _pitch(
                    wing,
                    (xy[rear], z[rear]),
                    eave,
                    form,
                    "y",
                    max_rise=main["peak"] - eave - 0.08,
                )
                if slope["support"] >= 8 and not slope["fallback"]:
                    boxes.append(wing)
                    specs.append(slope)
                    notes.append(
                        "Rear return width and location estimated from high returns."
                    )
                    if form == "hip":
                        return "side gable with rear hip", ["gable", "hip"]
                    return "intersecting gables", ["gable", "cross"]
        return "side gable" if main["axis"] == "x" else "front gable", ["gable"]

    if kind == "hip-gable":
        require(
            {"hip", "gable"} <= {s["kind"] for s in specs}, "No joined hip and gable"
        )
        notes.append("Existing gables and hips match the observed combination.")
        return "hip and gable", ["hip", "cross"]

    if kind == "shed":
        specs[0] = _shed(rect, points, eave)
        notes.append("The aerial allowed a low roof. Fall direction follows the scan.")
        return "shallow shed", ["shed"]

    if kind == "flat":
        if any(s["kind"] != "flat" for s in specs):
            proposed = [
                _flat(b, points, s["eave"]) for b, s in zip(boxes, specs, strict=True)
            ]
            require(
                all(
                    s["samples"] < 8 or s["support"] >= 0.36 * s["samples"]
                    for s in proposed
                ),
                "A sloped secondary range may be present",
            )
            specs[:] = proposed
        return "flat", ["flat"]

    if kind == "range":
        boxes[:1], specs[:1] = _mixed(rect, points, eave, direction=cue["axis"])
        notes.append(
            "The pitched extent and ridge direction follow the scan. Flat areas use "
            "the existing wall height, including any unresolved steps."
        )
        return (
            "side" if specs[0]["axis"] == "x" else "front"
        ) + " gable and flat range", ["range", "flat", "gable"]

    if kind == "hip":
        specs[0] = _pitch(rect, points, eave, "hip", cue["axis"] or long_axis)
        if cue["dormers"]:
            return "hip with front dormer", ["hip", "hip dormer"]
        return "hip", ["hip"]

    if kind == "centered":
        cfg = PARAMS["cross"]
        body = _pitch(rect, points, eave, "gable", "x")
        half = min((r - x) * cfg["width_fraction"], cfg["max_width_m"]) / 2
        mid = (x + r) / 2
        boxes.append([mid - half, y, mid + half, (y + t) / 2])
        specs[0] = body
        specs.append(
            _spec(
                "gable",
                "y",
                eave,
                (body["peak"] - eave) * cfg["rise_fraction"],
                np.array([]),
                1,
                True,
            )
        )
        notes.append(
            "Width and rise of the centered street gable are proportional estimates."
        )
        return "side gable with centered front gable", ["cross", "gable"]

    if kind == "cross":
        require(len(boxes) >= 2, "No projection for an intersecting gable")
        # The biggest box need not reach the street. Give a true projection
        # its own outward-facing gable and fit the major wings independently.
        xy, z = points
        free = np.ones(len(z), dtype=bool)
        for i, (b, old) in enumerate(zip(boxes, specs, strict=True)):
            a, c, d, f = b
            mask = _inside(b, xy) & free
            free[mask] = False
            front = c < y - 0.4
            if i and not front and mask.sum() < 16:
                # Small returns around the body can sit almost wholly under
                # the main slope. Do not manufacture another tall gable.
                if old["peak"] - old["eave"] > 1.5:
                    specs[i] = _flat(b, points, old["eave"])
                continue
            axis = (
                "y"
                if front
                else old["axis"]
                if old["kind"] == "gable"
                else ("y" if f - c > d - a else "x")
            )
            specs[i] = _pitch(
                b, (xy[mask], z[mask]), old["eave"], "gable", axis, steep=cue["steep"]
            )
        require(
            len({s["axis"] for s in specs if s["kind"] == "gable"}) == 2,
            "No transverse gable",
        )
        notes.append(
            "Street projection and intersecting ridges estimated separately. "
            "Smaller overlapping wings are approximate."
        )
        return "cross gable", ["cross", "gable"]

    if kind == "gable":
        axis = cue["axis"] or (main["axis"] if main["kind"] == "gable" else long_axis)
        if main["kind"] != "gable" or main["axis"] != axis or cue["steep"]:
            specs[0] = _pitch(rect, points, eave, "gable", axis, steep=cue["steep"])
        return "front gable" if axis == "y" else "side gable", ["gable"]
    raise ValueError("Unsupported or uncertain roof observation")


def _join_gable(keep, h, i, rect, spec, obstacles, flat):
    """Continue the exterior wall up to the rakes. Return trim at the flat wing."""
    for j in range(2):
        face = h.items[f"{h.site}/roof/{i}/end/{j}"]
        width, _, height = face["scale"]
        retained = []
        for row in keep:
            if (
                not row["id"].endswith("/cornice")
                or abs(row["yaw"] - face["yaw"]) > 1e-4
            ):
                retained.append(row)
                continue
            start, offset, z = _local(face, row)
            length, depth, thick = row["scale"]
            end = start + length
            if (
                abs(offset) > 0.09
                or abs(z + thick) > 0.005
                or start >= width
                or end <= 0
            ):
                retained.append(row)
                continue
            for k, (a, b) in enumerate(
                ((start, min(end, 0)), (max(start, width), end))
            ):
                if b - a > 0.02:
                    retained.append(
                        dict(
                            row,
                            id=row["id"] + f"/return/{k}",
                            loc=transform((a - start, 0, 0), row["loc"], row["yaw"]),
                            scale=(b - a, depth, thick),
                        )
                    )
        keep = retained
        x, y, r, t = rect
        if spec["axis"] == "x":
            start, yaw = ((r, y), 90) if j == 0 else ((x, t), 270)
        else:
            start, yaw = ((x, y), 0) if j == 0 else ((r, t), 180)

        def at(u, v, start=start, yaw=yaw):
            return transform((u, v, 0), (*start, spec["eave"]), yaw)

        outside = sh.box(*at(0, -0.11)[:2], *at(width, -0.002)[:2])
        if outside.intersects(obstacles) or flat.covers(outside):
            continue
        for n, (u, v, angle) in enumerate(((0, 0.01, -90), (width, -0.09, 90))):
            h.place(
                f"roof/{i}/rake/{j}/{n}",
                "barge",
                at(u, v),
                (1, width / 10, height / 2.5),
                yaw + angle,
                solid=False,
            )
    return keep


def _build(record, result, boxes, specs):
    plan, entry = record["plan"], result["entry"]
    h = Fit(plan, plan["front"], entry["finish"], specs[0]["eave"], 0, [], None)
    _, obstacles = local_site(record)
    body = sh.Polygon(entry.get("enclosed_outline", result["mass"]["outline"]))
    require(
        body.symmetric_difference(sh.union_all([sh.box(*b) for b in boxes])).area
        < 1e-5,
        "Roof treatment would alter the enclosed outline",
    )
    keep = [
        p for p in result["placements"] if not p["id"].startswith(h.site + "/roof/")
    ]
    flat = sh.union_all(
        [sh.box(*b) for b, s in zip(boxes, specs, strict=True) if s["kind"] == "flat"]
    )
    for i, rect, spec in assembly.roof_sections(boxes, specs):
        if spec["kind"] == "shed":
            _close_shed(h, i, rect, spec, obstacles)
        elif spec.get("junction"):
            # Abutting flat roofs receive a flush eave. An automatic
            # overhang here would cut below the surface of the flat cap.
            assembly.roof(h, i, rect, spec, obstacles.union(flat), body)
            keep = _join_gable(keep, h, i, rect, spec, obstacles, flat)
        else:
            assembly.roof(h, i, rect, spec, obstacles, body)
            if spec["kind"] == "flat" and spec.get("finish"):
                h.items[f"{h.site}/roof/{i}/cap"]["overrides"] = {
                    "trim": spec["finish"]
                }
    return keep + list(h.items.values())


def _clear_runs(i, boxes, specs, left):
    """Subtract other high roof sections at the chosen receiving slope."""
    x, y, r, t = boxes[i]
    side = specs[i]["axis"] == "y"
    length = (t - y) if side else (r - x)
    runs = [(0, length)]
    for j, (a, b, c, d) in enumerate(boxes):
        threshold = max(0.95, 0.4 * (specs[i]["peak"] - specs[i]["eave"]))
        if i == j or specs[j]["peak"] < specs[i]["eave"] + threshold:
            continue
        if side and not left and (c < r - 1.6 or a > r + 0.1):
            continue
        if left and (a > x + 1.6 or c < x - 0.1):
            continue
        if not side and (d < y - 0.1 or b > y + 1.6):
            continue
        lo, hi = (
            ((t - d, t - b) if left else (b - y, d - y)) if side else (a - x, c - x)
        )
        runs = [
            (p, q)
            for start, end in runs
            for p, q in ((start, min(end, lo - 0.15)), (max(start, hi + 0.15), end))
            if q > p
        ]
    return sorted(runs, key=lambda r: r[0] - r[1])


def _dormer(record, entry, plane, box, spec, tag, u, lights, small, left):
    """Set a cheeked gable and real opening into the actual placed slope."""
    cfg = PARAMS["dormer"]
    x, y, r, t = box
    side = spec["axis"] == "y"
    start, rotation = ((r, y, 0), 90) if side else ((x, y, 0), 0)
    if left:
        start, rotation = (x, t, 0), -90
    run = ((r - x) if side else (t - y)) / 2
    slope = 2.5 * plane["scale"][2] / (5 * plane["scale"][1])
    low = side and lights == 1 and spec["peak"] - spec["eave"] < 3
    setback = cfg["low_setback_m"] if low else cfg["setback_m"]
    surface = spec["peak"] - slope * (run - setback)
    sill = max(0.25, 0.22 * slope + 0.12)
    available = spec["peak"] - surface - sill - 0.37
    factor = min(
        cfg["low_scale"] if low else 0.84 if small else 1.0,
        available / (cfg["sash_height_m"] + cfg["gable_rise_m"]),
    )
    require(factor >= 0.68, "Too little rise above the dormer")
    width = cfg["width_m"] * factor
    sash = cfg["sash_width_m"] * factor
    spacing = sash + 0.17
    width += (lights - 1) * spacing
    height = cfg["sash_height_m"] * factor
    top = surface + sill + height + (0.23 if low else 0.28)
    peak = top + cfg["gable_rise_m"] * factor * (0.8 if low else 1)
    # Bury even the ridge cover under the main slate, ahead of the ridge.
    depth = (peak - surface + 0.065) / slope
    require(setback + depth < run, "Dormer crosses the ridge")
    plan = record["plan"]
    h = Fit(plan, plan["front"], entry["finish"], surface - 0.05, 0, [], None)
    h.origin = transform(start, h.origin, h.angle)
    h.angle += rotation
    a, b = u - width / 2, u + width / 2
    centers = [u + (j - (lights - 1) / 2) * spacing for j in range(lights)]
    front, back = setback, setback + depth
    h.wall(
        tag + "/front",
        (a, front),
        (b, front),
        top,
        centers,
        sills=[surface + sill],
        size=(sash, height),
        cornice=False,
    )
    h.wall(tag + "/left", (a, back), (a, front), top, cornice=False)
    h.wall(tag + "/right", (b, front), (b, back), top, cornice=False)
    h.gable(tag + "/cap", (a, front), 0, width, depth, top, peak, False, overhang=0.1)
    h.box(
        tag + "/fascia",
        (a - 0.035, front - 0.065, top - 0.09),
        (width + 0.07, 0.085, 0.09),
    )
    face = ("left" if left else "right") if side else "front"
    return list(h.items.values()), {
        "face": face,
        "lights": lights,
        "center_m": round(u, 3),
        "width_m": round(width, 3),
        "setback_m": setback,
        "peak_m": round(peak, 3),
    }


def _dormers(record, result, rows, cue, boxes, specs):
    if cue["kind"] == "hip":
        revised, report = add_dormer(record, result, rows, {"dormer": 3})
        require(
            report["status"] == "added", report.get("reason", "Hip dormer unavailable")
        )
        return revised, [{"face": "front", "lights": report["windows"]}]
    cfg = PARAMS["dormer"]
    small, count, lights = cue["small"], cue["dormers"], cue["lights"]
    min_span = max(
        cfg["min_spacing_m"],
        cfg["width_m"] + (lights - 1) * (cfg["sash_width_m"] + 0.17) + 0.55,
    )
    parts, reports = [], []
    by_id = {p["id"]: p for p in rows}
    site = record["plan"]["id"]
    _, neighbors = local_site(record)
    for i, (box, spec) in enumerate(zip(boxes, specs, strict=True)):
        plane = by_id.get(f"{site}/roof/{i}/plane/0")
        if not plane:
            continue
        x, y, r, t = box
        left = spec["axis"] == "y" and (
            neighbors.intersection(sh.box(r, y, r + 3, t)).area
            > neighbors.intersection(sh.box(x - 3, y, x, t)).area
        )
        for a, b in _clear_runs(i, boxes, specs, left):
            n = min(count - len(reports), int((b - a) / min_span))
            for j in range(n):
                center = a + (j + 0.5) * (b - a) / n
                tag = f"roof/{i}/dormer/{len(reports)}"
                try:
                    addition, report = _dormer(
                        record,
                        result["entry"],
                        plane,
                        box,
                        spec,
                        tag,
                        center,
                        lights,
                        small,
                        left,
                    )
                except ValueError:
                    continue
                parts.extend(addition)
                reports.append(dict(report, host=i))
                if len(reports) == count:
                    return rows + parts, reports
    require(reports, "No exposed slope with enough rise for a recessed dormer")
    return rows + parts, reports


def _check(record, original, rows):
    check = inspect_fit(rows, shape(record["neighbors"]), grade)
    require(not check["issues"], ", ".join(check["issues"]))
    require(not check["eave_gap_samples"], "Possible roof separation")
    errors, total = residuals(record, {"prior": original, "roof": rows})
    require(total and len(errors["roof"]) == total, "Incomplete common roof coverage")
    before, after = [float(np.median(errors[k])) for k in ("prior", "roof")]
    require(after <= before + 0.35, "Large increase in median roof error")
    return check, {
        "samples": total,
        "prior_median_m": round(before, 3),
        "median_m": round(after, 3),
        "p90_m": round(float(np.quantile(errors["roof"], 0.9)), 3),
    }


def _finish_evidence(obs):
    """Ignore pale roofs mentioned only as landmarks in an adjacent lot."""
    pieces = []
    for field in ("roof", "note", "pin_check"):
        for sentence in re.split(r"[.;]", str(obs.get(field, "")).lower()):
            pieces.append(
                re.split(
                    r"\b(?:nearby|beside|neighbor\w*|adjacent|next door)\b",
                    sentence,
                    maxsplit=1,
                )[0]
            )
    return ". ".join(pieces)


def apply(record, result, obs):
    """Return an independent result and notes. Preserve a sound roof on failed edits."""
    candidate = deepcopy(result)
    notes = []
    roof = str(obs.get("roof") or "").lower().strip()
    info = {
        "family": "retained",
        "sources": [],
        "notes": notes,
        "applied": False,
        "shape_changed": False,
        "finish_only": False,
        "observation": roof,
        "dormers": [],
    }
    try:
        require(
            obs.get("identified") is True
            and obs.get("id", record["plan"]["id"]) == record["plan"]["id"],
            "No matched roof observation",
        )
        cue = info["controls"] = _cue(obs)
        original = result["placements"]
        require(
            not any("/dormer/" in p["id"] or "/attic/" in p["id"] for p in original),
            "Keep existing attic work",
        )
        entry, mass = candidate["entry"], candidate["mass"]
        boxes = deepcopy(entry.get("roof_boxes", mass["boxes"]))
        specs = deepcopy(entry.get("roof_specs", mass["roofs"]))
        require(len(boxes) == len(specs) and boxes, "Unmatched roof sections")
        prior = deepcopy((boxes, specs))
        family, features = _shape(cue, boxes, specs, _points(record), notes)
        shape_changed = prior != (boxes, specs)
        description = _finish_evidence(obs)
        pale = re.search(r"\b(?:light|white|pale) (?:flat )?roof\b", description)
        if cue["kind"] == "range":
            specs[0]["junction"] = True
            notes.append("Exterior gables continue the wall courses.")
        if cue["kind"] in ("range", "flat") and pale:
            for spec in specs:
                if spec["kind"] == "flat":
                    spec["finish"] = "trim"
            notes.append("Pale cap follows the light roof observation.")
        if cue["kind"] == "shed" and re.search(
            r"\b(?:bright|white|light) metal roof", description
        ):
            specs[0]["light"] = True
            notes.append("Zinc estimates the bright metal roof.")
        changed = prior != (boxes, specs)
        if changed:
            if not shape_changed and cue["kind"] == "flat":
                rows = candidate["placements"]
                for row in rows:
                    if "/roof/" in row["id"] and row["id"].endswith("/cap"):
                        row["overrides"]["trim"] = "trim"
            else:
                rows = _build(record, candidate, boxes, specs)
            mass.update(
                boxes=boxes,
                roofs=specs,
                peak=max(s["peak"] for s in specs),
                roof_basis="Aerial form, fitted 2022 3DEP or estimated slopes",
            )
            entry.update(roof_boxes=boxes, roof_specs=specs)
        else:
            rows = candidate["placements"]
        if cue["dormers"]:
            try:
                new, dormers = _dormers(record, candidate, rows, cue, boxes, specs)
                checks, measure = _check(record, original, new)
                rows = new
                info["dormers"] = dormers
                if "hip dormer" not in features:
                    features.append("dormer")
                    family += " with dormer" + ("s" if len(dormers) > 1 else "")
                notes.append(
                    "Dormers observed. Count, face, spacing, cap and sash sizes estimated."
                )
            except ValueError as exc:
                notes.append(f"Dormer held. {exc}")
                family = family.removesuffix(" with front dormer")
                checks, measure = _check(record, original, rows)
        else:
            checks, measure = _check(record, original, rows)
        if not changed and not info["dormers"]:
            notes.append("Existing roof retained.")
        if any(s.get("fallback") for s in specs):
            notes.append("Some secondary slopes or ridge heights have weak support.")
        info.update(
            family=family,
            applied=rows != original,
            shape_changed=shape_changed or bool(info["dormers"]),
            finish_only=rows != original and not shape_changed and not info["dormers"],
            fit=measure,
            sources=sorted({key for feature in features for key in _feature(feature)}),
        )
        entry["windows"] = checks["windows"]
        candidate.update(placements=rows, checks=checks, issues=checks["issues"])
        if "audit" in candidate:
            candidate["audit"]["roof"] = dict(
                measure, total=measure["samples"], status="checked"
            )
        return candidate, info
    except ValueError as exc:
        notes.append(f"Kept previous roof. {exc}")
        info.update(dormers=[], reason=str(exc))
        return deepcopy(result), info


def development():
    """Replay independent local design examples. Never open the Manhattan sample."""
    examples = [r for r in LIBRARY["examples"] if r.get("inputs")]
    files = {
        source: sites.load(sites.X / source / "inputs.json")
        for source in sorted({r["inputs"] for r in examples})
    }
    records = {r["id"]: files[r["inputs"]][r["id"]] for r in examples}
    results = []
    with sites.local_tiles(records):
        for example in examples:
            site = records[example["id"]]
            result = sites.batch_fit.fit(site)
            require(result["stage"] == "visual review", "Invalid development draft")
            revised, info = apply(site, result, dict(example, identified=True))
            results.append(
                {
                    "id": example["id"],
                    "name": example["name"],
                    "plan": site["plan"],
                    "old": result["placements"],
                    "new": revised["placements"],
                    "info": info,
                }
            )
    return results
