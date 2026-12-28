"""R11A. Replay porch_retry.fit unchanged. Cue agreement alone tests buildability."""

import math
from collections import Counter
from time import perf_counter

from fresh import load, require, save
from porch_retry import check_approach, draft, fit, protected, source
from split_study import loadable
from validation_select import LOCKED, TARGET

FIELDS = ("street_edge", "entrance_edge", "approach", "stories", "roof", "finish", "porch")
SIDES = ("left", "center", "right", "unknown")


def validate(base, selection, tickets, refs):
    inputs, results, rows = base
    require(
        list(inputs) == selection["selected"] == LOCKED
        and list(results) == LOCKED
        and tickets.keys() == refs.keys() == {p["site"] for p in rows} == set(LOCKED)
        and len({p["id"] for p in rows}) == len(rows),
        "Changed R11A cohort",
    )
    for key in LOCKED:
        p, ticket, ref = inputs[key]["plan"], tickets[key], refs[key]
        aerial = ref.get("aerial") or {}
        require(
            key == p["id"] == ticket["id"] == ref["id"] == aerial.get("id", key)
            and aerial.get("search_latlon", ticket["search_latlon"]) == ticket["search_latlon"]
            and not results[key]["issues"],
            f"Unmatched R11A draft or observation {key}",
        )
        for name in ("street_edge", "entrance_edge"):
            i = ref.get(name)
            require(i is None or type(i) is int and 0 <= i < len(p["footprint"]), f"Invalid {name}")
        require((ref.get("approach") or "unknown") in SIDES, "Invalid approach")
        for name in ("porch", "light_porch", "railing"):
            require(ref.get(name) is None or type(ref[name]) is bool, f"Invalid {name}")


def observed(ref, field):
    """Separate feature confidence from pin identity. Never treat null as absence."""
    aerial = ref.get("aerial") or {}
    rating = ref.get(field.removesuffix("_edge") + "_confidence", aerial.get("features_confidence"))
    if (
        not ref.get("verified")
        or not aerial.get("identified")
        or not aerial.get("source")
        or not aerial.get("pin_check")
        or aerial.get("confidence") not in ("moderate", "high")
        or rating not in ("moderate", "high")
        or ref.get(field) in ("unknown", "")
    ):
        return None
    return ref.get(field)


def unsupported(ref, mode):
    """Describe limitations separately from the unmodified fit result."""
    reasons = []
    if ref.get("type") != "house" or not ref.get("verified"):
        reasons.append("house unconfirmed")
    if mode != "yard":
        reasons.append("existing road plan bypasses projection search")
    if observed(ref, "street_edge") is None:
        reasons.append("street edge uncertain")
    porch = observed(ref, "porch")
    if porch is None:
        reasons.append("porch uncertain")
    elif not porch:
        reasons.append("observed absence")
    elif ref.get("porch_span") not in ("partial_right", "full"):
        reasons.append("unsupported porch span")
    return reasons


def roof_form(d, edge, expected):
    """Compare ridge to the reference street even when the draft faces another way."""
    roof = (d.entry.get("roof_specs") or d.mass["roofs"])[0]
    if roof["kind"] != "gable" or expected not in ("front_gable", "side_gable"):
        return roof["kind"]
    if edge is None:
        return None
    plan = d.site["plan"]
    ring = plan["footprint"]

    def angle(i):
        x, y = ring[i]
        u, v = ring[(i + 1) % len(ring)]
        return math.atan2(v - y, u - x)

    ridge = angle(plan["front"]) + (math.pi / 2 if roof["axis"] == "y" else 0)
    return "side_gable" if abs(math.cos(ridge - angle(edge))) > 0.7071 else "front_gable"


def score(d, ref, note):
    """Street access, observed door edge and approach are independent checks."""
    expected = {name: observed(ref, name) for name in FIELDS}
    plan = d.site["plan"]
    i, ring = plan["front"], plan["footprint"]
    road = plan["access"]
    width = math.dist(ring[i], ring[(i + 1) % len(ring)])
    on_street = i == expected["street_edge"]
    l, r = note.get("span", (0, width)) if on_street else (0, width)
    # Use the built door, not the requested target. Report its position within
    # the strip (whole wall if no strip), viewed from the street.
    u = (d.entry["door_u"] - l) / (r - l)
    bay = "left" if u < 1 / 3 else "right" if u > 2 / 3 else "center"
    model = {
        "street_edge": i
        if road.get("road") == ref.get("street") and road["mode"] == "road"
        else None,
        "entrance_edge": i,
        "approach": bay if on_street else None,
        "stories": d.entry["levels"],
        "roof": roof_form(d, expected["street_edge"], expected["roof"]),
        "finish": d.entry["finish"],
        "porch": any(p["mesh"] == "r9_porch_roof" for p in d.rows),
    }
    matches = {}
    for field, value in expected.items():
        if value is None or field == "roof" and model[field] is None:
            matches[field] = None
        else:
            matches[field] = value == model[field]
    return {"model": model, "observed": expected, "matches": matches, "door_fraction": round(u, 3)}


def eligible(plan, ref):
    """Road-mode orient skips pinned_wall. Check identity and use in both modes."""
    a = ref["aerial"]
    require(ref.get("type") == "house" and ref.get("verified") is True, "unverified house")
    require(
        plan["id"] == ref.get("id") == a.get("id")
        and a.get("identified") is True
        and a.get("confidence") == "high"
        and a.get("pin_check")
        and a.get("source")
        and len(a.get("dates") or {}) >= 2,
        "missing high-confidence pinned identity",
    )
    require(
        ref.get("street")
        and (ref.get("name") or "").partition(" ")[2].replace(" Street", " St") == ref["street"]
        and observed(ref, "street_edge") is not None,
        "unverified street",
    )
    if plan["access"]["mode"] == "road":
        require(
            plan["access"]["road"] == ref["street"] and plan["front"] == ref["street_edge"],
            "existing road frontage conflicts with observation",
        )


def compare(original, ref, answer=None):
    cue = dict(ref, approach=ref.get("approach") or "unknown", aerial=ref.get("aerial") or {})
    for key in ("street", "porch_side", "porch_span", "porch", "railing", "light_porch"):
        cue.setdefault(key, None)
    entered_fit = False
    try:
        eligible(original.site["plan"], cue)
        entered_fit = True
        control, final, log = fit(original, cue)
    except ValueError as exc:
        control = final = original
        log = {"status": "held", "reason": str(exc), "retained_base": True}
    require(protected(control.rows) == protected(final.rows), "Cover changed an opening or roof")
    require(log["status"] == "added" or control.rows == final.rows, "Held porch changed")
    for d in (control, final):
        require(
            d.site["plan"]["footprint"] == original.site["plan"]["footprint"]
            and d.checks["doors"] == 1
            and not d.checks["issues"]
            and not d.checks["warnings"],
            "Invalid comparison",
        )
    orientation = log.get("orientation", {})
    mode = original.site["plan"]["access"]["mode"]
    log["unsupported"] = unsupported(ref, mode)
    log["entered_fit"] = entered_fit
    log["projection_applicable"] = mode == "yard" and entered_fit
    log["scoring"] = "fit to cues" if answer is None else "separate reference"
    target = ref if answer is None else answer
    # One shared frame for every door on the observed street wall. A strip on
    # a different wall cannot define thirds for the independent answer.
    reference = orientation if orientation.get("front") == observed(target, "street_edge") else {}
    log["approach_span_m"] = reference.get("span")
    for stage, d in (("base", original), ("before", control), ("revised", final)):
        log[stage] = score(d, target, reference)
    observed_porch = log["revised"]["observed"]["porch"]
    added = log["status"] == "added"
    require(
        not log["base"]["model"]["porch"]
        and not log["before"]["model"]["porch"]
        and log["revised"]["model"]["porch"] == added,
        "Unexpected existing cover or cover status",
    )
    log["porch_result"] = {
        True: "supported addition" if added else "miss",
        False: "false addition" if added else "correct omission",
        None: "unverified addition" if added else "unknown",
    }[observed_porch]
    log["street"] = final.site["plan"]["access"]["mode"] == "road"
    log["route"] = "yard only"
    if log["street"]:
        try:
            check_approach(final)
            log["route"] = "conditional" if orientation.get("attached") else "clear in plan"
        except ValueError as exc:
            log["route"] = str(exc)
    log.update(
        base_changed=loadable(control.rows) != original.rows,
        porch_delta=final.checks["triangles"] - control.checks["triangles"],
        total_delta=final.checks["triangles"] - original.checks["triangles"],
    )
    return control, final, log


def summary(audit):
    report = {
        "porch": dict(Counter(log["porch_result"] for log in audit.values())),
        "status": dict(Counter(log["status"] for log in audit.values())),
        "retained_base": sum(bool(log.get("retained_base")) for log in audit.values()),
        "entered_fit": sum(log["entered_fit"] for log in audit.values()),
        "projection_applicable": sum(log["projection_applicable"] for log in audit.values()),
        "scoring": dict(Counter(log["scoring"] for log in audit.values())),
    }
    for stage in ("base", "before", "revised"):
        report[stage] = {}
        for field in FIELDS:
            values = [log[stage]["matches"][field] for log in audit.values()]
            report[stage][field] = {
                "matches": values.count(True),
                "known": len(values) - values.count(None),
                "unknown": values.count(None),
            }
    return report


def run(folder=TARGET, answers=None):
    base = source(folder / "base")
    selection, tickets, refs = [
        load(folder / f"{f}.json") for f in ("selection", "tickets", "observations")
    ]
    validate(base, selection, tickets, refs)
    if answers is not None:
        validate(base, selection, tickets, answers)
    start = perf_counter()
    before, revised = ({"inputs": {}, "results": {}, "placements": []} for _ in range(2))
    audit = {}
    for key in LOCKED:
        control, final, log = compare(
            draft(base, key), refs[key], None if answers is None else answers[key]
        )
        audit[key] = log
        for out, d in ((before, control), (revised, final)):
            out["inputs"][key] = d.site
            out["results"][key] = {
                "stage": "visual review",
                "mass": d.mass,
                "entry": d.entry,
                "checks": d.checks,
            }
            out["placements"].extend(d.rows)
    revised.update(audit=audit, summary=summary(audit), seconds=perf_counter() - start)
    return before, revised


if __name__ == "__main__":
    stages = ("before", "revised")
    require(not any((TARGET / s).exists() for s in stages), "Preserve R11A trials")
    for name, output in zip(stages, run(), strict=True):
        save(TARGET / name, output)
    for key, log in output["audit"].items():
        print(
            key,
            log["status"],
            log.get("reason", ""),
            log["porch_result"],
            log["revised"]["matches"],
        )
    print(output["summary"], output["seconds"])
