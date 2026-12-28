"""Second offline R11 study. Leave the original trial, seed and installed buildings intact."""

import json
from collections import Counter
from time import perf_counter

from experiment import OUT, grade, np, residuals, run, sample, shape

# isort: split
# experiment locates the project-local R9 dependencies.
from assembly import assemble
from inspect_fit import inspect_fit
from shared_edges import infer_shared
from stability import crosscheck
from wings import try_wings

STUDY = OUT.parent / "next"


def build(record, mass, local_grade, obstacles):
    """Compare a lower addition with the common-eave result before selecting it."""
    p, xyz = record["plan"], record["xyz"]
    if mass.get("shared_edge", {}).get("status") == "held":
        raise ValueError("neighbor overlap")
    rows, entry = assemble(p, mass, local_grade, obstacles, xyz=xyz)
    if entry["porch"] or len(mass["boxes"]) < 2:
        return rows, entry
    alternative = try_wings(p, xyz, mass, local_grade, obstacles)
    if alternative is None:
        return rows, entry
    variant, info = alternative
    check = inspect_fit(variant, shape(record["neighbors"]), grade)
    errors, total = residuals(record, {"shared": rows, "lower": variant})
    # A small wing can move few enough points to leave the median unchanged.
    # Compare mean absolute error clipped at 1.5 m to reduce the effect of trees.
    costs = {
        k: round(float(np.minimum(e, 1.5).mean()), 5)
        for k, e in errors.items()
        if k != "flat" and len(e)
    }
    comparison = {
        "samples": len(errors["lower"]),
        "total": total,
        "cost_m": costs,
        "flags": check["issues"] + check["warnings"],
    }
    if (
        not comparison["flags"]
        and costs
        and comparison["samples"] >= 0.95 * total
        and costs["lower"] < costs["shared"]
    ):
        return variant, dict(info, comparison=comparison)
    return rows, dict(entry, comparison=comparison)


def group_summary(before, after, keys):
    passed = [k for k in keys if not after[k]["issues"]]
    return {
        "count": len(keys),
        "original": sum(not before[k]["issues"] for k in keys),
        "assembled": len(passed),
        "new": [k for k in passed if before[k]["issues"]],
        "lost": [k for k in keys if after[k]["issues"] and not before[k]["issues"]],
        "holds": Counter(after[k]["issues"][0] for k in keys if after[k]["issues"]),
        "better_than_flat": sum(
            e["auto"] < e["flat"] for k in passed if "flat" in (e := after[k]["median_error_m"])
        ),
    }


def evaluate(data):
    start = perf_counter()
    before, original = run(data)
    mid = perf_counter()
    after, rows = run(data, infer=infer_shared, build=build)
    finish = perf_counter()
    selected = list(data)
    groups = {
        "controls": selected[:2],
        "central": selected[2:26],
        "northwest": selected[26:50],
        "simple": selected[50:],
    }
    summary = {name: group_summary(before, after, keys) for name, keys in groups.items()}
    for key, r in after.items():
        if r["issues"]:
            continue
        r["changed"] = [p for p in original if p["site"] == key] != [
            p for p in rows if p["site"] == key
        ]
    return {
        "initial": before,
        "initial_rows": original,
        "results": after,
        "placements": rows,
        "summary": summary,
        "timing": {"baseline_s": mid - start, "followup_s": finish - mid},
    }


if __name__ == "__main__":
    if (STUDY / "Automatic.blend").exists():
        raise ValueError("Preserve the saved study and its verification inputs")
    data = sample(extended=True)
    outputs = evaluate(data)
    print(outputs["summary"], outputs["timing"])
    outputs["inputs"] = data
    for spatial, name in ((False, "stability"), (True, "spatial")):
        outputs[name] = crosscheck(
            data, outputs["results"], predict=infer_shared, build=build, spatial=spatial
        )
    STUDY.mkdir(exist_ok=True)
    for name, value in outputs.items():
        (STUDY / (name + ".json")).write_text(json.dumps(value, allow_nan=False, separators=(",", ":")))
