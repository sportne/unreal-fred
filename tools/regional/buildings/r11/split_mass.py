"""Independent floor and roof proposals for the second R11 holdout, in metres."""

from copy import deepcopy

from shape_roofs import _profile, massing, np, refine
from shape_study import require


def _bounds(record, mass, cue, deck, levels):
    # Assembly needs 2.55 m per storey. Reserve 5 cm for grade variation.
    high = 4.05
    if cue["roof"] == "flat":
        high = 4.50
        if levels == 1:
            # Allow a tall hall only when the clipped returns support its cap.
            z = np.asarray(record["xyz"], dtype=float).reshape(-1, 3)[:, 2]
            z = z[z > record["plan"]["ground"] + 2.2]
            if np.sum(abs(z - mass["eave"] - 0.15) <= 0.45) >= max(12, len(z) / 3):
                high = 6.50
    return deck + levels * 2.60, deck + levels * high


def floor_mass(record, mass, cue, deck):
    """Retain a plausible measured eave and the original roof form and rise."""
    levels = cue["levels"]
    require(type(levels) is int and 1 <= levels <= 4, "unsupported levels")
    low, high = _bounds(record, mass, cue, deck, levels)
    result = deepcopy(mass)
    result["levels"] = levels
    if low <= mass["eave"] <= high:
        return result
    top = round(max(low, min(high, mass["eave"])), 3)
    dz = top - mass["eave"]
    for spec in result["roofs"]:
        spec.update(eave=top, peak=round(spec["peak"] + dz, 3))
        # A translated roof has not been remeasured against the original returns.
        spec.update(support=0, samples=0, fallback=True)
    result.update(
        eave=top,
        peak=max(s["peak"] for s in result["roofs"]),
        roof_basis="Prior profiles shifted for floor clearance, pending roof check",
    )
    return result


def _flat_rear(record, mass, cue):
    """Estimate the end of a documented side gable. Retain one shared wall height."""
    require((cue["roof"], cue["ridge"]) == ("gable", "parallel"), "expected side gable")
    left, start, right, end = mass["boxes"][0]
    origin, frame, _, _ = massing._front_frame(record["plan"])
    points = np.asarray(record["xyz"], dtype=float).reshape(-1, 3)
    xy = (points[:, :2] - origin) @ frame
    x, y = xy.T
    z = points[:, 2]
    core = (left <= x) & (x <= right) & (start <= y) & (y <= end)
    core &= z > record["plan"]["ground"] + 2.2
    eave = mass["eave"]
    best = None
    # Test half-metre cuts, keeping at least 4 m for the gable and 3 m behind.
    for depth in np.arange(4, min(16, end - start - 3) + 1e-6, 0.5):
        cut = round(float(start + depth), 3)
        front = [left, start, right, cut]
        mask = core & (y <= cut)
        spec = _profile(front, "gable", "x", xy[mask], z[mask], eave, 4)
        rear = z[core & ~mask]
        hits = int(np.sum(abs(rear - eave - 0.15) <= 0.45))
        flat_hits = int(np.sum(abs(z[mask] - eave - 0.15) <= 0.45))
        if spec["fallback"] or spec["support"] < flat_hits + 12 or hits < max(12, len(rear) / 4):
            continue
        score = spec["support"] + hits
        if best is None or score > best[0]:
            best = score, front, spec
    if not best:
        return
    _, front, spec = best
    boxes = [front, [left, front[3], right, end], *mass["boxes"][1:]]
    # Flat sections share the same elevation. Assembly trims overlapping caps.
    result, _ = refine(record, dict(mass, boxes=boxes), dict(cue, roof="flat"))
    result["roofs"][0] = spec
    result["peak"] = spec["peak"]
    result["roof_basis"] = "Reference side gable and flat rear, cut estimated from 2022 3DEP"
    # Stock planes include thickness above the nominal slope. Compare a slightly
    # shallower rise on the same cut, without scaling the flat caps.
    shallow = deepcopy(result)
    mask = core & (y <= front[3])
    profile = _profile(front, "gable", "x", xy[mask], z[mask], eave, 4, adjust=(0, 0.94))
    shallow["roofs"][0] = profile
    shallow["peak"] = profile["peak"]
    yield result
    yield shallow


def _street_hip(mass):
    """On a deep plan, try a hipped street end with an estimated gable behind."""
    require(len(mass["boxes"]) == 1, "street hip needs one rectangle")
    left, start, right, end = mass["boxes"][0]
    width = right - left
    spec = mass["roofs"][0]
    require((spec["kind"], spec["axis"]) == ("hip", "y"), "expected perpendicular hip")
    require(end - start >= width, "street hip expects a deep plan")
    # Join along the hip's level ridge. A 0.8-span piece puts the stock
    # ridge start about a quarter-span back (0.8 * 3.8 / 12).
    hip = [left, start, right, round(start + 0.8 * width, 3)]
    gable = [left, round(start + 0.4 * width, 3), right, end]
    result = deepcopy(mass)
    roof = result["roofs"][0]
    roof.update(support=0, samples=0, fallback=True)
    result.update(
        boxes=[hip, gable],
        roofs=[roof, dict(roof, kind="gable")],
        roof_basis="Hipped street end with estimated rear gable, rise from full 3DEP hip fit",
    )
    return result


def roof_options(record, mass, cue, deck):
    """Refit pitch on each bounded eave. The caller compares assembled top skins."""
    if cue["roof"] == "keep":
        yield deepcopy(mass)
        return
    low, high = _bounds(record, mass, cue, deck, mass["levels"])
    if not cue.get("flat_rear"):
        # Retain a compatible measured profile, including any offset ridge.
        main = mass["roofs"][0]
        axis = {"parallel": "x", "perpendicular": "y", "auto": main["axis"]}[cue["ridge"]]
        if main["axis"] == axis and all(s["kind"] == cue["roof"] for s in mass["roofs"]):
            yield deepcopy(mass)
    for dz in (0, -0.1, 0.1, -0.2, 0.2):
        top = round(mass["eave"] + dz, 3)
        if not low - 0.0005 <= top <= high + 0.0005:
            continue
        trial = dict(mass, eave=top)
        if cue.get("flat_rear"):
            yield from _flat_rear(record, trial, cue)
        else:
            result, _ = refine(record, trial, dict(cue, rear_gable=False))
            if cue.get("rear_gable"):
                try:
                    yield _street_hip(result)
                except ValueError:
                    pass  # A shallow plan can still support the simple hip below.
            yield result
