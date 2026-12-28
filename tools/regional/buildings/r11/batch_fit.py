"""One R11C kit draft in memory. A successful fit still needs visual and in-world review.

Pass an experiment.sample_sites record and, optionally, an observation.parse result.
The pinned visual reading can describe a roof or panel without establishing a use.
Only a corroborated house entrance can replace a procedural door. Keep all mapped
solids, including possible porches, in both the baseline and the revised checks.
"""

import json
from copy import deepcopy
from dataclasses import replace
from hashlib import sha256

import experiment as exp

# isort: split
# experiment locates the local R9 dependencies.
import followup
import observation
import porch_front
import porch_retry
import validation
from facade_parts import TILE, adapt, wall_uv
from facade_rules import CONFIDENCE, FINISHES
from inspect_fit import inspect_fit
from inventory import require
from massing import _front_frame
from shape_roofs import refine
from split_mass import _bounds, floor_mass, roof_options
from split_study import MAX_INCREASE, Draft, loadable

np, sh = exp.np, exp.sh
DATA_ERRORS = (
    ValueError,
    KeyError,
    IndexError,
    TypeError,
    AttributeError,
    ArithmeticError,
    OSError,
    sh.errors.GEOSException,
    np.linalg.LinAlgError,
)


def _record(record):
    """Validate before local_site indexes the front or normalizes its direction."""
    plan = record["plan"]
    require(isinstance(plan.get("id"), str) and plan["id"].strip(), "missing building ID")
    require(type(plan.get("front")) is int, "missing indexed front")
    _front_frame(plan)
    access = plan.get("access") or {}
    require(isinstance(access, dict), "invalid access")
    for name in ("door", "destination"):
        if access.get(name) is not None:
            pt = np.asarray(access[name], dtype=float)
            require(pt.shape == (2,) and np.isfinite(pt).all(), "invalid approach coordinates")
    plan = dict(
        plan,
        footprint=np.asarray(plan["footprint"], dtype=float).tolist(),
        access={"mode": "unknown", **access},
        model=plan.get("model"),
    )
    require(record.get("neighbors") is not None, "missing neighbor inventory")
    near = exp.shape(record["neighbors"])
    require(near.is_valid, "invalid neighbor inventory")
    exp.neighbor_radius(record.get("neighbor_radius_m", exp.DEFAULT_RADIUS))
    require(record.get("xyz") is not None, "missing roof points")
    json.dumps(record, allow_nan=False)
    return dict(record, plan=plan)


def _measure(site, rows):
    # The flat seed has no bearing on comparisons between two assembled drafts.
    record = dict(site, plan=dict(site["plan"], model=None))
    errors, total = exp.residuals(record, {"kit": rows})
    values = errors["kit"]
    return {
        "total": total,
        "samples": len(values),
        "median_m": float(np.median(values)) if len(values) else None,
        "status": "checked" if total and total == len(values) else "incomplete",
    }


def _build(site, mass=None):
    grade, obstacles = exp.local_site(site)
    if mass is None:
        mass = followup.infer_shared(site["plan"], site["xyz"], obstacles)
    rows, entry = followup.build(site, mass, grade, obstacles)
    checks = inspect_fit(rows, exp.shape(site["neighbors"]), exp.grade)
    return Draft(site, mass, entry, loadable(rows), checks)


def _verify(original, draft, roof):
    """Accept structural revisions only on complete, identical interior samples."""
    require(not draft.checks["issues"], ", ".join(draft.checks["issues"]))
    require(not draft.checks["warnings"], ", ".join(draft.checks["warnings"]))
    require(draft.entry["porch"] == original.entry["porch"], "would change porch")
    require(
        bool(draft.entry.get("wing")) == bool(original.entry.get("wing")), "would change lower wing"
    )
    after = _measure(draft.site, draft.rows)
    require(
        after["total"] > 0
        and after["samples"] == after["total"] == roof["samples"] == roof["total"],
        "incomplete common roof coverage",
    )
    error = after["median_m"]
    require(
        error <= roof["baseline_m"] + MAX_INCREASE,
        f"median roof error {error:.3f} m exceeds baseline by over {MAX_INCREASE:.2f} m",
    )
    return replace(draft, error=error)


def _visual(cue, site):
    """An unverified address never supplies missing visual evidence."""
    aerial = cue["aerial"]
    require(cue["id"] == aerial["id"] == site["plan"]["id"], "different building")
    require(
        cue["review"]["status"] == "observed"
        and aerial["identified"] is True
        and aerial["confidence"] in CONFIDENCE
        and aerial["source"]
        and aerial["pin_check"]
        and aerial["dates"]
        and aerial["retrieved"]
        and aerial["reuse"],
        "missing or rejected visual identification",
    )


def _field(cue, name):
    if cue.get(name.removesuffix("_edge") + "_confidence") in CONFIDENCE:
        return cue.get(name)


def _entrance(original, cue, log):
    """Do not move a door on the strength of a street name, cover, or stair alone."""
    edge = _field(cue, "entrance_edge")
    if edge is None:
        return original
    try:
        plan = original.site["plan"]
        require(edge == _field(cue, "street_edge"), "different street and entrance walls")
        require(_field(cue, "approach") in ("left", "center", "right"), "unknown approach")
        validation.eligible(plan, cue)
        require(edge not in plan.get("suppress", []), "suppressed street wall")
        # Bypass conditional projection subtraction. A mapped solid stays an obstacle.
        site, note, _ = porch_front.orient(original.site, dict(cue, porch=False), cue)
        require(site["neighbors"] == original.site["neighbors"], "changed neighbor inventory")
        site = porch_retry.approach(site, note, cue["approach"])
        _, obstacles = exp.local_site(site)
        mass = followup.infer_shared(site["plan"], site["xyz"], obstacles)
        mass["levels"] = original.entry["levels"]
        trial = _verify(original, _build(site, mass), log["roof"])
        porch_retry.check_approach(trial)
        chosen, review = observation.select_entrance(original, trial, cue, {"orientation": note})
        require(review["safe_to_apply"], ", ".join(review["reasons"]))
        if not review["unchanged"]:
            log["applied"].append("entrance")
            return chosen
    except DATA_ERRORS as exc:
        log["holds"]["entrance"] = str(exc)
    return original


def _profile(site, cue):
    """Translate a street-relative gable into the original door's coordinate frame."""
    roof = _field(cue, "roof")
    if roof in ("flat", "hip"):
        return {"roof": roof, "ridge": "auto"}
    require(roof in ("front_gable", "side_gable"), "unsupported or unknown roof")
    i = _field(cue, "street_edge")
    _, _, ring, _ = _front_frame(site["plan"])
    require(type(i) is int and 0 <= i < len(ring), "unknown gable orientation")
    require("conflicting frontage directions" not in cue["review"]["issues"], "ambiguous frontage")
    x, y = abs(ring[(i + 1) % len(ring)] - ring[i])
    require(max(x, y) > 3 * min(x, y), "oblique street edge")
    parallel = (x > y) == (roof == "side_gable")
    return {"roof": "gable", "ridge": "parallel" if parallel else "perpendicular"}


def _matches(draft, profile):
    main = (draft.entry.get("roof_specs") or draft.mass["roofs"])[0]
    axis = {"parallel": "x", "perpendicular": "y", "auto": main["axis"]}[profile["ridge"]]
    return main["kind"] == profile["roof"] and main["axis"] == axis


def _cap(site, mass, profile, deck):
    """A pitched eave can lie far below a measured flat roof. Fit the cap directly.

    Limit this to a single roof. A whole-building median can hide a low wing,
    and the shared eave would also change the height of that secondary roof.
    """
    require(len(mass["roofs"]) == 1, "flat cap would replace secondary roofs")
    origin, frame, _, body = _front_frame(site["plan"])
    points = np.asarray(site["xyz"])
    xy = (points[:, :2] - origin) @ frame
    core = sh.contains_xy(body.buffer(-0.35), *xy.T)
    use = core & (points[:, 2] > site["plan"]["ground"] + 2.2)
    if use.sum() < 12:
        return
    z = points[use, 2]
    top = float(np.median(z))
    hits = abs(z - top) <= 0.45
    if hits.sum() <= len(z) / 2 or sh.MultiPoint(xy[use][hits]).convex_hull.area < 0.3 * body.area:
        return
    proposal = dict(mass, eave=round(top - 0.15, 3))
    low, high = _bounds(site, proposal, profile, deck, mass["levels"])
    if not low <= proposal["eave"] <= high:
        return
    flat, _ = refine(site, proposal, profile)
    roof = flat["roofs"][0]
    if roof["support"] >= max(8, roof["samples"] / 3):
        return flat


def _structure(original, draft, cue, log):
    """Try floors alone, roof alone and both. Preserve an accepted entrance exactly."""
    site, mass, deck = draft.site, draft.mass, draft.entry["deck"]
    holds, trials, proposals = log["holds"], [], [mass]
    levels = _field(cue, "stories")
    profile = None
    if _field(cue, "roof") is not None:
        try:
            candidate = _profile(site, cue)
            if not _matches(draft, candidate):
                profile = candidate
        except DATA_ERRORS as exc:
            holds["roof"] = str(exc)

    def attempt(option, field):
        try:
            trial = _build(site, option)
            require(observation.same_door(draft, trial), "would move entrance")
            trials.append(_verify(original, trial, log["roof"]))
        except DATA_ERRORS as exc:
            holds.setdefault(field, str(exc))

    if levels is not None and levels != draft.entry["levels"]:
        try:
            floor = {"levels": levels, "roof": mass["roofs"][0]["kind"]}
            adjusted = floor_mass(site, mass, floor, deck)
            proposals.append(adjusted)
            attempt(adjusted, "stories")
        except DATA_ERRORS as exc:
            holds["stories"] = str(exc)
    if profile:
        for base in proposals:
            try:
                if profile["roof"] == "flat":
                    cap = _cap(site, base, profile, deck)
                    if cap is not None:
                        attempt(cap, "roof")
                for option in roof_options(site, base, profile, deck):
                    main = option["roofs"][0]
                    if main["fallback"] or main["support"] < max(8, main["samples"] * 0.2):
                        continue
                    # A main-roof cue does not describe the shapes of smaller wings.
                    if len(base["roofs"]) > 1:
                        if option["eave"] != base["eave"]:
                            continue
                        option["roofs"][1:] = deepcopy(base["roofs"][1:])
                        option["peak"] = max(s["peak"] for s in option["roofs"])
                        option["roof_basis"] = (
                            "Observed main form, 3DEP pitch. Prior secondary roofs."
                        )
                    attempt(option, "roof")
            except DATA_ERRORS as exc:
                holds.setdefault("roof", str(exc))
        holds.setdefault("roof", "insufficient measured support for observed roof")
    if not trials:
        return draft

    def score(trial):
        floors = levels is not None and trial.entry["levels"] == levels
        roof = profile is not None and _matches(trial, profile)
        return -(int(floors) + int(roof)), trial.error

    best = min(trials, key=score)
    if best.entry["levels"] != draft.entry["levels"]:
        log["applied"].append("stories")
        holds.pop("stories", None)
    elif levels is not None and levels != best.entry["levels"]:
        holds.setdefault("stories", "incompatible with selected roof fit")
    if profile and _matches(best, profile):
        log["applied"].append("roof")
        holds.pop("roof", None)
    return best


def _finish(draft, cue, log):
    finish = _field(cue, "finish")
    material = _field(cue, "wall_material")
    if not finish or finish == draft.entry["finish"]:
        return draft
    try:
        require(finish in FINISHES, "unsupported wall swatch")
        if material in ("brick", "siding"):
            require((finish == "brick") == (material == "brick"), "conflicting wall material")
        report = {"entry": draft.entry, "issues": [], "checks": draft.checks}
        # Paint-only adapt refreshes the tiling on panels and gable ends. It must
        # never infer a shopfront, add trim, or recut a wall on the basis of hue.
        rows, info = adapt(
            draft.site, report, deepcopy(draft.rows), {"type": "unknown", "finish": finish}
        )
        require(not info["fallback"], ", ".join(info["fallback"]))
        # The triangle inspector does not check material bindings. Compare every
        # row with the checked geometry, allowing only this exact paint and UV.
        for old, new in zip(draft.rows, rows, strict=True):
            expected = old
            if old["mesh"] in ("wall_unit", "gable"):
                uv = wall_uv(old["loc"], old["yaw"], old["scale"], TILE[finish])
                expected = dict(old, overrides={"cream": "d_" + finish}, wall_uv=uv)
            require(new == expected, "unexpected change in painted placement " + old["id"])
        log["applied"].append("finish")
        return replace(draft, rows=rows, entry=dict(draft.entry, finish=finish))
    except DATA_ERRORS as exc:
        log["holds"]["finish"] = str(exc)
        return draft


def _review(original, draft, cue, log):
    plan = draft.site["plan"]
    entrance = log["entrance"]
    entrance.update(
        front=plan["front"],
        mode=plan["access"]["mode"],
        unchanged=observation.same_door(original, draft),
        reasons=[],
        route="unverified",
    )
    if entrance["mode"] == "road":
        try:
            porch_retry.check_approach(draft)
            entrance["route"] = "clear in plan"
        except DATA_ERRORS as exc:
            entrance["reasons"].append(str(exc))
    if cue:
        try:
            review = observation.entrance_review(cue, draft, {}, original)
            entrance["reasons"].extend(review["reasons"])
            if not review["safe_to_apply"]:
                log["holds"].setdefault("entrance", ", ".join(review["reasons"]))
        except DATA_ERRORS as exc:
            log["holds"].setdefault("entrance", str(exc))
        if _field(cue, "porch") is not None and _field(cue, "porch") != draft.entry["porch"]:
            log["holds"]["porch"] = "retained procedural entrance and all mapped solids"
    if "entrance" in log["holds"]:
        for reason in log["holds"]["entrance"].split(", "):
            if reason not in entrance["reasons"]:
                entrance["reasons"].append(reason)


def _signature(site, result):
    fields = [result[k] for k in ("mass", "entry", "placements", "checks")]
    return sha256(json.dumps([site, fields], sort_keys=True, allow_nan=False).encode()).hexdigest()


def _cached(site, baseline):
    if not isinstance(baseline, dict) or baseline.get("stage") != "visual review":
        return False
    try:
        return baseline["audit"].get("baseline_sha256") == _signature(site, baseline)
    except DATA_ERRORS:
        return False


def _grade(checks):
    grade = {k: v for k, v in checks.items() if k.endswith("_above_grade_m")}
    return dict(
        grade, status="checked" if grade else "not checked", rises_m=checks.get("rises_m", [])
    )


def fit(record, cue=None, *, baseline=None):
    """Return a JSON-safe draft or explicit hold. Reuse only an intact fit(record)."""
    log = {
        "maturity": 2,
        "use": "unknown",
        "observation": "missing",
        "applied": [],
        "holds": {},
        "grade": {"status": "not checked"},
        "roof": {"status": "not checked"},
        "entrance": {},
    }
    result = {
        "stage": "held",
        "placements": [],
        "entry": {},
        "mass": {},
        "checks": {},
        "issues": [],
        "audit": log,
    }
    try:
        site = _record(record)
        if _cached(site, baseline):
            original = Draft(
                site,
                baseline["mass"],
                baseline["entry"],
                baseline["placements"],
                baseline["checks"],
            )
        else:
            original = _build(site)
        result.update(mass=original.mass, entry=original.entry, checks=original.checks)
        result["issues"] = original.checks["issues"]
        log["grade"] = _grade(original.checks)
        require(not result["issues"], ", ".join(result["issues"]))
        roof = _measure(site, original.rows)
        original.error = roof["median_m"]
        log["roof"] = dict(roof, baseline_m=original.error, limit_m=MAX_INCREASE)
    except DATA_ERRORS as exc:
        if not result["issues"]:
            result["issues"] = [str(exc)]
        log["holds"]["baseline"] = str(exc)
        if any(s in str(exc) for s in ("grade", "terrain", "sill", "landing", "footing")):
            log["grade"].update(status="held", reason=str(exc))
        if any(s in str(exc) for s in ("roof", "eave")):
            log["roof"].update(status="held", reason=str(exc))
        return result

    draft = original
    review = cue.get("review") if isinstance(cue, dict) else None
    if isinstance(review, dict) and review.get("status") == "missing":
        cue = None
    if cue is not None:
        try:
            _visual(cue, site)
            log["observation"] = "observed"
            if cue.get("verified") is True:
                log["use"] = cue.get("type") or "unknown"
        except DATA_ERRORS as exc:
            log["observation"] = "rejected"
            log["holds"]["observation"] = str(exc)
            cue = None
    if cue:
        draft = _entrance(original, cue, log)
        draft = _structure(original, draft, cue, log)
        draft = _finish(draft, cue, log)
        if log["applied"]:
            log["maturity"] = 3
    _review(original, draft, cue, log)
    log["grade"] = _grade(draft.checks)
    log["roof"]["median_m"] = draft.error
    result.update(
        stage="visual review",
        placements=draft.rows,
        entry=draft.entry,
        mass=draft.mass,
        checks=draft.checks,
    )
    if draft.site["plan"] != site["plan"]:
        result["plan"] = draft.site["plan"]
    if log["observation"] == "missing":
        log["baseline_sha256"] = _signature(site, result)
    return loadable(result)
