"""Isolated R11 silhouette replay. Preserve the previous fronts and main buildings."""

from time import perf_counter

from fresh import HERE, IDS, load, require, save
from inspect_fit import OPENINGS, inspect_fit
from shape_porch import add_porch
from shape_study import context, grade, np, sh, shape
from split_study import TARGET as PRIOR

TARGET = PRIOR.parents[1] / "porches/revised"


def envelope(plan, note, outline):
    """Read extent in the street wall's frame. Heights here are kit estimates."""
    require(
        note["host"] == plan["id"]
        and outline["id"] == note["attached"]
        and note["front"] == plan["front"]
        and note.get("conditional_clearance")
        and len(note["low_by_third"]) == 3
        and all(note["low_by_third"]),
        "missing projection evidence",
    )
    ring = np.asarray(plan["footprint"])
    i = plan["front"]
    direction = ring[(i + 1) % len(ring)] - ring[i]
    width = np.linalg.norm(direction)
    x, y = direction / width
    u, v = (
        (np.asarray(outline["footprint"]) - ring[i]) @ np.array([[x, -y], [y, x]])
    ).T
    # Leave a small margin at wall ends and the outer edge of the mapped strip.
    left, right = max(0.13, float(u.min())), min(width - 0.13, float(u.max()))
    require(abs(v.max()) < 0.16 and 1.35 <= -v.min() <= 3.35, "misaligned projection")
    depth = min(3.0, round(float(-v.min()) - 0.1, 2))
    deck = sh.box(left, -depth, right, 0)
    strip = sh.Polygon(np.column_stack([u, v]))
    require(
        strip.is_valid
        and left < right
        and deck.intersection(strip).area >= 0.9 * deck.area,
        "poor rectangular porch fit",
    )
    return [left, right], depth


def attempt(record, prior, rows, cue, note, plans):
    if prior["entry"].get("porch"):
        return rows, prior["entry"], {"status": "existing"}
    if not cue["porch"]:
        from porch_special import add_special

        return add_special(record, prior, rows, cue)
    require(note.get("attached") in plans, "unresolved projection")
    limits, depth = envelope(record["plan"], note, plans[note["attached"]])
    change, entry, report = add_porch(
        record, prior, rows, dict(cue, silhouette=limits, porch_depth=depth)
    )
    return change, entry, dict(report, span=limits, proposed_depth=depth)


def protected(rows):
    return {p["id"]: p for p in rows if p["mesh"] in OPENINGS or "/roof/" in p["id"]}


def run():
    start = perf_counter()
    inputs, results, rows, audit = [
        load(PRIOR / (name + ".json"))
        for name in ("inputs", "results", "placements", "audit")
    ]
    require(list(inputs) == IDS and set(results) == set(IDS), "unexpected cohort")
    plans = {p["id"]: p for p in context()[1]}
    cues = load(HERE / "fresh_cues.json")
    details = load(HERE / "porch_cues.json")
    out = {"inputs": inputs, "results": {}, "placements": [], "audit": {}}
    for k in IDS:
        original = [r for r in rows if r["site"] == k]
        prior = results[k]
        orientation = audit[k].get("orientation", {})
        try:
            proposal, entry, log = attempt(
                inputs[k],
                prior,
                original,
                dict(cues[k], **details.get(k, {})),
                orientation,
                plans,
            )
            require(
                protected(proposal) == protected(original),
                "opening or main roof changed",
            )
            checks = inspect_fit(proposal, shape(inputs[k]["neighbors"]), grade)
            flags = checks["issues"] + checks["warnings"]
            require(not flags, ", ".join(flags))
        except ValueError as exc:
            proposal, entry, checks = original, prior["entry"], prior["checks"]
            log = {"status": "held", "reason": str(exc)}
        log.update(
            changed=proposal != original,
            orientation=orientation,
            triangle_delta=checks["triangles"] - prior["checks"]["triangles"],
        )
        out["placements"].extend(proposal)
        out["results"][k] = dict(prior, entry=entry, checks=checks)
        out["audit"][k] = log
        print(k, log["status"], log.get("reason", ""), log["triangle_delta"])
    out["seconds"] = perf_counter() - start
    return out


if __name__ == "__main__":
    require(not (TARGET / "Automatic.blend").exists(), "preserve existing scene")
    save(TARGET, run())
