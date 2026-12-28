"""Offline comparison of the previous eight drafts, new fronts and optional porches."""

from time import perf_counter

from fresh import HERE, load, require, save
from porch_front import check_coverage, orient
from porch_holdout import TARGET as PRIOR
from porch_select import LOCKED
from porch_study import protected
from shape_porch import add_porch
from shape_study import context, local_site, np, sh, shape
from split_study import Draft, build, infer_shared, validate

TARGET = PRIOR.parent / "porchretry"


def approach(site, note, side):
    """Aim at a bay, without claiming to know the surveyed door location."""
    plan = site["plan"]
    ring = np.asarray(plan["footprint"])
    i = plan["front"]
    a = ring[i]
    axis = ring[(i + 1) % len(ring)] - a
    width = np.linalg.norm(axis)
    lo, hi = note.get("span", (0, width))
    fraction = {"left": 0.24, "right": 0.76, "center": 0.5, "unknown": 0.5}[side]
    door = a + axis * ((lo + fraction * (hi - lo)) / width)
    access = dict(plan["access"], door=door.tolist())
    return dict(site, plan=dict(plan, access=access))


def try_cover(original, control, note, cue):
    if not note.get("span") or not note.get("attached"):
        return control, {
            "status": "held",
            "reason": note.get("porch_reason", "no supported strip"),
        }
    cue = dict(
        cue, flexible_posts=True, silhouette=note["span"], porch_depth=note["depth"]
    )
    result = {"entry": control.entry, "mass": control.mass, "checks": control.checks}
    spans = [("mapped strip", note["span"])]
    if cue["porch_span"] == "full":
        wall = control.mass["outline"]
        x, y = control.entry["door_u"], control.entry["door_y"]
        for a, b in zip(wall, wall[1:] + wall[:1]):
            if a[0] < x < b[0] and max(abs(a[1] - y), abs(b[1] - y)) < 0.01:
                for left, right in (
                    (0.14, 0.14),
                    (0.42, 0.14),
                    (0.14, 0.42),
                    (0.42, 0.42),
                ):
                    spans.append(("estimated full wall", [a[0] + left, b[0] - right]))
                break
    rejected = []
    for basis, span in spans:
        rows, entry, report = add_porch(
            control.site, result, control.rows, dict(cue, silhouette=span)
        )
        if report["status"] == "added":
            roof = next(p for p in rows if p["mesh"] == "r9_porch_roof")
            scale = roof["scale"][2]
            report.update(
                basis=basis,
                fitted_span=[entry["left"], entry["right"]],
                estimated=True,
                stair_width=entry["stair_width"],
                roof_scale=scale,
                beam_height=round(roof["loc"][2] - entry["deck"] - 0.21 * scale, 3),
            )
            break
        rejected.append(
            {"span": span, "reason": report.get("reason", report["status"])}
        )
    report["rejected_spans"] = rejected
    if report["status"] != "added":
        return control, report
    require(
        protected(rows) == protected(control.rows),
        "cover altered openings or main roof",
    )
    draft = validate(original, Draft(control.site, control.mass, entry, rows, {}))
    return draft, report


def check_approach(control):
    """Screen the actual selected door bay as well as the wall midpoint."""
    plan = control.site["plan"]
    ring = np.asarray(plan["footprint"])
    i = plan["front"]
    u = ring[(i + 1) % len(ring)] - ring[i]
    u = u / np.linalg.norm(u)
    v = np.array([-u[1], u[0]])
    door = ring[i] + u * control.entry["door_u"] + v * control.entry["door_y"]
    toe = door + v * (control.entry["toe_y"] - control.entry["door_y"])
    path = sh.LineString([door, toe, plan["access"]["destination"]]).buffer(0.55, cap_style="flat")
    check_coverage(control.site, path)
    require(
        shape(control.site["neighbors"]).disjoint(path),
        "fitted approach crosses adjacent footprint",
    )


def fit(original, ref):
    cue = {
        k: ref[k]
        for k in (
            "street",
            "porch_side",
            "porch_span",
            "porch",
            "railing",
            "light_porch",
        )
    }
    site, note, cue = orient(original.site, cue, ref)
    require(site["plan"]["access"]["mode"] == "road", "street approach unresolved")
    site = approach(site, note, ref["approach"])
    _, obstacles = local_site(site)
    mass = infer_shared(site["plan"], site["xyz"], obstacles)
    mass["levels"] = original.mass["levels"]
    control = build(original, site, mass)
    check_approach(control)
    try:
        final, report = try_cover(original, control, note, cue)
        check_approach(final)
    except ValueError as exc:
        final, report = control, {"status": "held", "reason": str(exc)}
    return (
        control,
        final,
        dict(
            report,
            orientation=note,
            approach_cue=ref["approach"],
            door_u=control.entry["door_u"],
            door_inferred=True,
        ),
    )


def source(folder):
    return [load(folder / (n + ".json")) for n in ("inputs", "results", "placements")]


def draft(data, k):
    inputs, results, placements = data
    r = results[k]
    return Draft(
        inputs[k],
        r["mass"],
        r["entry"],
        [p for p in placements if p["site"] == k],
        r["checks"],
    )


def run():
    start = perf_counter()
    base, prior = source(PRIOR / "base"), source(PRIOR / "revised")
    refs, cues = [
        load(HERE / f"porch_{name}.json") for name in ("evidence", "approaches")
    ]
    require(
        list(base[0]) == LOCKED == list(prior[0])
        and refs.keys() == cues.keys() == set(LOCKED),
        "unexpected cohort",
    )
    context()
    before, revised = (
        {"inputs": {}, "results": {}, "placements": []} for _ in range(2)
    )
    audit = {}
    for k in LOCKED:
        old = draft(prior, k)
        try:
            control, final, log = fit(draft(base, k), dict(refs[k], **cues[k]))
        except ValueError as exc:
            control = final = old
            log = {"status": "held", "reason": str(exc), "retained_previous": True}
        for d, out in [(control, before), (final, revised)]:
            out["inputs"][k] = d.site
            out["results"][k] = {
                "stage": "visual review",
                "mass": d.mass,
                "entry": d.entry,
                "checks": d.checks,
            }
            out["placements"].extend(d.rows)
        log.update(
            street=final.site["plan"]["access"]["mode"] == "road",
            porch_delta=final.checks["triangles"] - control.checks["triangles"],
            total_delta=final.checks["triangles"] - old.checks["triangles"],
        )
        audit[k] = log
        print(
            k,
            log["status"],
            log.get("reason", ""),
            log["street"],
            log["porch_delta"],
            flush=True,
        )
    revised.update(audit=audit, seconds=perf_counter() - start)
    return before, revised


if __name__ == "__main__":
    for stage in ("before", "revised"):
        require(
            not (TARGET / stage / "Automatic.blend").exists(), "preserve saved draft"
        )
    for stage, data in zip(("before", "revised"), run(), strict=True):
        save(TARGET / stage, data)
