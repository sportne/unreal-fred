"""Offline R11 comparison. Keep the prior geometry study and installed world intact."""

import json
from collections import Counter, defaultdict
from pathlib import Path

from experiment import OUT, grade, local_site, np, shape

# isort: split
from assembly import assemble
from facade_parts import adapt
from facade_rules import classify
from inspect_fit import inspect_fit

BASE = OUT.parent / "next"
STUDY = BASE.parent / "facade"
EVIDENCE = Path(__file__).with_name("facade_evidence.json")


def retarget(record, result, edge):
    """Move the assumed door within a parallel bay, retaining the survey frame and street goal."""
    p = record["plan"]
    ring = np.asarray(p["footprint"])
    if type(edge) is not int or not 0 <= edge < len(ring):
        raise ValueError("unknown entrance edge")
    i = p["front"]
    u = ring[(i + 1) % len(ring)] - ring[i]
    u /= np.linalg.norm(u)
    span = ring[(edge + 1) % len(ring)] - ring[edge]
    mid = ring[edge] + span / 2
    depth = float((mid - ring[i]) @ [-u[1], u[0]])
    if not 0 < depth <= 2 or np.linalg.norm(span) < 1.75 or span @ u < 0.99 * np.linalg.norm(span):
        raise ValueError("not a parallel setback")
    access = dict(p["access"], door=mid.tolist())
    access["distance"] = float(np.linalg.norm(mid - access["destination"]))
    plan = dict(p, access=access, suppress=[j for j in p["suppress"] if j != edge])
    revised = dict(record, plan=plan)
    local_grade, obstacles = local_site(revised)
    parts, entry = assemble(
        plan, result["mass"], local_grade, obstacles, xyz=record["xyz"], entry_depth=depth
    )
    entry.update(entrance="estimated from reference", entry_edge=edge)
    return revised, dict(result, entry=entry), parts


def envelope(rows):
    return {
        p["id"]: (p["mesh"], tuple(p["loc"]), tuple(p["scale"]), p["yaw"])
        for p in rows
        if "/roof/" in p["id"]
    }


def compare(record, result, original, evidence):
    prediction = classify(record, result)
    choice = classify(record, result, evidence)
    audit = {"geometry": prediction, "assisted": choice, "changed": False}
    if result["issues"] or not choice.get("source"):
        return record, result, original, audit
    candidate, trial, parts = record, result, original
    try:
        if (
            choice["type"] == "shop"
            and "entry_edge" in evidence
            and evidence.get("entry_confidence") in ("moderate", "high")
        ):
            candidate, trial, parts = retarget(record, result, evidence["entry_edge"])
        # A verified finish alone cannot authorize a geometry-based row cornice.
        treatment = choice if choice["confidence"] != "low" else dict(choice, type="unknown")
        rows, info = adapt(candidate, trial, parts, treatment)
        if info["fallback"]:
            raise ValueError(", ".join(info["fallback"]))
        if info["displays"]:
            rows = [p for p in rows if p["mesh"] != "r9_hood"]
        if envelope(rows) != envelope(original):
            raise ValueError("roof moved")
        checks = inspect_fit(rows, shape(record["neighbors"]), grade)
        if checks["issues"] or checks["warnings"] or checks["doors"] != 1:
            raise ValueError("final inspection failed")
    except ValueError as exc:
        audit["fallback"] = str(exc)
        return record, result, original, audit
    info.pop("checks")
    audit.update(applied=info, changed=rows != original)
    entry = dict(trial["entry"], finish=info["finish"], windows=checks["windows"])
    return candidate, dict(trial, entry=entry, checks=checks), rows, audit


def evaluate(inputs, results, rows, evidence):
    by_site = defaultdict(list)
    for row in rows:
        by_site[row["site"]].append(row)
    data, final, audit, placements = {}, {}, {}, []
    if not evidence.keys() <= inputs.keys() or inputs.keys() != results.keys():
        raise ValueError("study cohort mismatch")
    for key, record in inputs.items():
        data[key], final[key], parts, audit[key] = compare(
            record, results[key], by_site[key], evidence.get(key)
        )
        placements.extend(parts)
    summary = {
        name: Counter(audit[k][name]["type"] for k in by_site if by_site[k])
        for name in ("geometry", "assisted")
    }
    summary.update(
        changed=[k for k, v in audit.items() if v["changed"]],
        holds=sum(bool(r["issues"]) for r in results.values()),
        fallback={k: v["fallback"] for k, v in audit.items() if "fallback" in v},
    )
    return {
        "inputs": data,
        "results": final,
        "placements": placements,
        "audit": audit,
        "summary": summary,
    }


if __name__ == "__main__":
    if (STUDY / "Automatic.blend").exists():
        raise ValueError("Preserve the saved facade study")
    args = [
        json.loads((BASE / (file + ".json")).read_bytes())
        for file in ("inputs", "results", "placements")
    ]
    outputs = evaluate(*args, json.loads(EVIDENCE.read_bytes()))
    STUDY.mkdir(exist_ok=True)
    for name, value in outputs.items():
        (STUDY / (name + ".json")).write_text(json.dumps(value, allow_nan=False, separators=(",", ":")))
    print(outputs["summary"])
