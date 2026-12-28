"""Offline R11 comparison of the shared porch fitter on previously unseen drafts."""

from time import perf_counter

from experiment import grade, local_site, roof_error, shape
from fresh import DEST, HERE, load, require, save
from inspect_fit import inspect_fit
from porch_select import LOCKED
from porch_study import attempt, protected
from shape_study import context
from split_entry import orient
from split_study import Draft, build, infer_shared

TARGET = DEST.parent / "porchtest"


def control(record, prior, rows, ref):
    """Make the same entrance decision for both drafts, without optional changes."""
    note = {}
    cue = {
        key: ref.get(key)
        for key in (
            "street",
            "porch_side",
            "porch_span",
            "porch",
            "railing",
            "light_porch",
        )
    }
    if not cue["porch"]:
        cue["porch_span"] = None
    try:
        site, note, cue = orient(record, cue, ref)
        if site["plan"]["front"] != record["plan"]["front"]:
            original = Draft(
                record, prior["mass"], prior["entry"], rows, prior["checks"]
            )
            _, obstacles = local_site(site)
            mass = infer_shared(site["plan"], site["xyz"], obstacles)
            mass["levels"] = original.mass["levels"]
            draft = build(original, site, mass)
            result = dict(
                prior,
                mass=draft.mass,
                entry=draft.entry,
                checks=draft.checks,
                median_error_m=roof_error(site, {"auto": draft.rows}),
            )
            return site, result, draft.rows, note, cue
    except ValueError as exc:
        note["held"] = str(exc)
    return record, prior, rows, note, cue


def compare(record, prior, rows, note, cue, plans):
    """A rejected porch preserves even a newly oriented entrance."""
    try:
        if "held" in note:
            raise ValueError(note["held"])
        require(cue["porch"], "no corroborated porch cue")
        proposal, entry, log = attempt(record, prior, rows, cue, note, plans)
        if log["status"] != "added":
            return prior, rows, log
        require(protected(proposal) == protected(rows), "opening or main roof changed")
        checks = inspect_fit(proposal, shape(record["neighbors"]), grade)
        flags = checks["issues"] + checks["warnings"]
        require(not flags, ", ".join(flags))
        return dict(prior, entry=entry, checks=checks), proposal, log
    except ValueError as exc:
        return prior, rows, {"status": "held", "reason": str(exc)}


def run(base, refs):
    start = perf_counter()
    inputs, results, placements, selection = [
        load(base / (name + ".json"))
        for name in ("inputs", "results", "placements", "selection")
    ]
    require(
        len(inputs) == 8
        and list(inputs) == selection["selected"]
        and inputs.keys() == results.keys() == refs.keys()
        and inputs.keys() == {r["site"] for r in placements}
        and all(k == v["plan"]["id"] == refs[k]["id"] for k, v in inputs.items()),
        "unexpected porch cohort",
    )
    plans = {p["id"]: p for p in context()[1]}
    before = {"inputs": {}, "results": {}, "placements": []}
    revised = {"inputs": before["inputs"], "results": {}, "placements": [], "audit": {}}
    for k, original in inputs.items():
        parts = [p for p in placements if p["site"] == k]
        site, prior, rows, note, cue = control(original, results[k], parts, refs[k])
        before["inputs"][k] = site
        before["results"][k] = prior
        before["placements"].extend(rows)
        result, proposal, log = compare(site, prior, rows, note, cue, plans)
        revised["results"][k] = result
        revised["placements"].extend(proposal)
        revised["audit"][k] = dict(
            log,
            confidence=refs[k]["aerial"].get("confidence"),
            orientation=note,
            changed=proposal != rows,
            triangle_delta=result["checks"]["triangles"] - prior["checks"]["triangles"],
        )
    revised["seconds"] = perf_counter() - start
    return before, revised


if __name__ == "__main__":
    require(
        load(TARGET / "base/selection.json")["selected"] == LOCKED, "holdout changed"
    )
    for folder in ("before", "revised"):
        require(
            not (TARGET / folder / "Automatic.blend").exists(), "preserve saved pair"
        )
    before, revised = run(TARGET / "base", load(HERE / "porch_evidence.json"))
    save(TARGET / "before", before)
    save(TARGET / "revised", revised)
    for k, log in revised["audit"].items():
        print(k, log["status"], log.get("reason", ""), log["triangle_delta"])
    print(round(revised["seconds"], 3), "seconds")
