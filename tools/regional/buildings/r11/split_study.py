"""R11 isolated retest. Each valid change survives a failed later stage."""

from copy import deepcopy
from dataclasses import dataclass, replace
from time import perf_counter

from experiment import grade, local_site, np, residuals, shape

# isort: split
from assembly import assemble
from facade_parts import adapt
from facade_rules import classify
from followup import infer_shared
from fresh import DEST, HERE, IDS, load, require, save
from inspect_fit import inspect_fit
from shape_detail import accents, street_rhythm
from shape_porch import add_porch
from split_entry import orient
from split_mass import floor_mass, roof_options

TARGET = DEST.parent / "split/revised"
MAX_INCREASE = 0.20


@dataclass
class Draft:
    site: dict
    mass: dict
    entry: dict
    rows: list
    checks: dict
    error: float = 0


def measure(original, rows):
    errors, total = residuals(original.site, {"control": original.rows, "candidate": rows})
    require(total > 0 and len(errors["candidate"]) == total, "incomplete common roof coverage")
    return float(np.median(errors["control"])), float(np.median(errors["candidate"])), total


def validate(original, draft):
    before, after, _ = measure(original, draft.rows)
    require(
        after <= before + MAX_INCREASE,
        f"roof error {after:.3f} m exceeds control {before:.3f} m + 0.20 m",
    )
    checks = inspect_fit(draft.rows, shape(draft.site["neighbors"]), grade)
    flags = checks["issues"] + checks["warnings"]
    require(not flags, ", ".join(flags))
    return replace(
        draft, error=after, checks=checks, entry=dict(draft.entry, windows=checks["windows"])
    )


def build(original, site, mass, bays=None):
    g, o = local_site(site)
    plan = dict(site["plan"], siding=original.entry["finish"])
    # Do not trigger the legacy coupled porch setback during structural fitting.
    mass = dict(mass, low_front=0)
    rows, entry = assemble(plan, mass, g, o, front_bays=bays)
    return validate(original, Draft(site, mass, entry, rows, {}))


def optional(original, draft, cue, ref, log):
    if cue.get("front_bays"):
        try:
            draft = build(original, draft.site, draft.mass, cue["front_bays"])
            log["bays"] = "applied"
        except ValueError as ex:
            log["bays"] = str(ex)
    if cue.get("upper_bays"):
        try:
            require(draft.site["plan"]["access"]["mode"] == "road", "unresolved street side")
            rows = street_rhythm(draft.site, draft.rows, cue["upper_bays"])
            draft = validate(original, replace(draft, rows=rows))
            log["upper"] = "applied"
        except ValueError as ex:
            log["upper"] = str(ex)
    report = {"mass": draft.mass, "entry": draft.entry, "checks": draft.checks, "issues": []}
    choice = classify(draft.site, report, ref)
    if choice["type"] == "shop" and not any(p["mesh"] == "r9_display" for p in draft.rows):
        try:
            rows, info = adapt(draft.site, report, draft.rows, choice)
            require(not info["fallback"], str(info["fallback"]))
            if info.get("displays"):
                rows = [x for x in rows if x["mesh"] != "r9_hood"]
            draft = validate(original, replace(draft, rows=rows))
            log["display"] = "applied"
        except ValueError as ex:
            log["display"] = str(ex)
    if cue.get("light_roof") and all(r["kind"] == "flat" for r in draft.mass["roofs"]):
        rows = [
            dict(x, overrides={"trim": "cream"})
            if "/roof/" in x["id"] and x["id"].endswith("/cap")
            else x
            for x in draft.rows
        ]
        draft = replace(draft, rows=rows)
    if cue.get("dark_door"):
        draft = replace(
            draft, rows=accents(draft.site, draft.mass, draft.entry, draft.rows, {"dark_door": True})
        )
    return draft


def porch_stage(original, draft, cue, log):
    if not (cue["porch"] or cue.get("canopy")):
        return draft
    entry = log.get("orientation", {})
    if draft.site["plan"]["access"]["mode"] != "road" or not entry.get("porch_allowed", True):
        log["porch"] = {
            "status": "held",
            "reason": entry.get("porch_reason", "unresolved street approach"),
        }
        return draft
    report = {"mass": draft.mass, "entry": draft.entry, "checks": draft.checks, "issues": []}
    try:
        rows, entry, note = add_porch(draft.site, report, draft.rows, cue)
        if note["status"] == "added":
            draft = validate(original, replace(draft, rows=rows, entry=entry))
        log["porch"] = note
    except ValueError as ex:
        log["porch"] = {"status": "held", "reason": str(ex)}
    return draft


def fit(original, cue, ref):
    prior, _, n = measure(original, original.rows)
    draft = replace(original, error=prior)
    log = {}
    try:
        site, note, choice = orient(original.site, cue)
        if site["plan"]["front"] != original.site["plan"]["front"]:
            _, obs = local_site(site)
            source = infer_shared(site["plan"], site["xyz"], obs)
            source["levels"] = original.mass["levels"]
            draft = build(original, site, source)
            cue = choice
            log["orientation"] = dict(note, error_m=round(draft.error, 3))
    except ValueError as ex:
        log["orientation"] = {"held": str(ex)}
    # A floor change can also need a different roof, so test both with and without it.
    mass = draft.mass
    adjusted = None
    try:
        adjusted = floor_mass(draft.site, deepcopy(mass), cue, draft.entry["deck"])
        if adjusted["levels"] != mass["levels"] or adjusted["eave"] != mass["eave"]:
            draft = build(original, draft.site, adjusted)
        log["floor_only"] = round(draft.error, 3)
    except ValueError as ex:
        log["floor_only"] = str(ex)
    roof_trials = []
    failures = []
    if cue["roof"] != "keep":
        hypotheses = [draft.mass]
        if adjusted is not None and adjusted["levels"] != draft.mass["levels"]:
            hypotheses.append(adjusted)
        for hypothesis in hypotheses:
            try:
                for option in roof_options(draft.site, deepcopy(hypothesis), cue, draft.entry["deck"]):
                    try:
                        candidate = build(original, draft.site, option)
                        roof_trials.append(candidate)
                    except ValueError as ex:
                        failures.append(str(ex))
            except ValueError as ex:
                failures.append(str(ex))
        if roof_trials:
            draft = min(roof_trials, key=lambda x: (x.mass["levels"] != cue["levels"], x.error))
        log["roof"] = {"accepted": len(roof_trials), "rejected": len(failures), "example": failures[:1]}
    else:
        log["roof"] = {"held": "unsupported reference shape"}
    log["levels"] = [original.entry["levels"], draft.entry["levels"], cue["levels"]]
    if draft.site["plan"]["access"]["mode"] == "road":
        draft = optional(original, draft, cue, ref, log)
    before_porch = draft
    draft = porch_stage(original, draft, cue, log)
    log["porch_changed"] = draft.rows != before_porch.rows
    log["samples"] = n
    log["control_error_m"] = round(prior, 3)
    log["final_error_m"] = round(draft.error, 3)
    return draft, log


def run():
    start = perf_counter()
    cues, refs, fronts = [
        load(HERE / (f + ".json")) for f in ("fresh_cues", "fresh_evidence", "split_fronts")
    ]
    inputs, results, rows = [
        load(DEST / "assisted" / (f + ".json")) for f in ("inputs", "results", "placements")
    ]
    previous = load(DEST / "fitted/placements.json")
    require(list(inputs) == IDS and set(IDS) == refs.keys() == cues.keys(), "unexpected cohort")
    output = {"placements": [], "inputs": {}, "results": {}, "audit": {}}
    for k in IDS:
        r = results[k]
        orig = Draft(inputs[k], r["mass"], r["entry"], [p for p in rows if p["site"] == k], r["checks"])
        draft, log = fit(orig, dict(cues[k], **fronts.get(k, {})), refs[k])
        before = [p for p in previous if p["site"] == k]
        _, old_err, n = measure(orig, before)
        log["previous_error_m"] = round(old_err, 3)
        log["changed"] = loadable(draft.rows) != before
        output["inputs"][k] = draft.site
        output["placements"].extend(draft.rows)
        output["results"][k] = dict(
            r,
            mass=draft.mass,
            entry=draft.entry,
            checks=draft.checks,
            median_error_m={
                "previous": log["previous_error_m"],
                "corrected": log["final_error_m"],
                "samples": n,
            },
        )
        output["audit"][k] = log
        print(k, log, flush=True)
    output["seconds"] = perf_counter() - start
    return output


def loadable(rows):
    import json

    return json.loads(json.dumps(rows, allow_nan=False))


if __name__ == "__main__":
    require(not (TARGET / "Automatic.blend").exists(), "preserve draft")
    save(TARGET, run())
