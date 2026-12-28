"""Select the R11A test cohort from mapped outlines before collecting references."""

import math
from datetime import UTC, datetime
from pathlib import Path
from shutil import copyfile

from fresh import DEST, OUT, ROOT, STUDY, load, prior_ids, require, sample_sites, save
from holdout import build, infer_shared, run
from porch_select import TARGET as PREVIOUS
from porch_select import candidates
from shape_study import context, sh

TARGET = OUT.parent / "A"
QUOTAS = {"irregular": 2, "simple": 3, "no_projection": 3}
LOCKED = [
    f"VGIN:{n}" for n in (2324491, 2320665, 2313043, 2317025, 2316982, 2320048, 2317330, 2312508)
]


def exclusions(queue):
    prior = prior_ids()
    for folder in (STUDY, DEST / "base", PREVIOUS / "base"):
        for item in load(folder / "selection.json")["screened"]:
            prior.add(item["id"])
            if item.get("projection"):
                prior.add(item["projection"])
    addresses = {a for k in prior if k in queue for a in queue[k]["address_hints"]}
    return prior | {k for k, v in queue.items() if addresses.intersection(v["address_hints"])}


def groups(queue, plans, roads, excluded):
    ranked = {group: [] for group in QUOTAS}
    # Use the same projection test for both access modes. Only yard plans
    # can enter the projected groups. Never change an actual input plan.
    screening_plans = {
        k: dict(p, access={"mode": "yard"}) if p.get("access", {}).get("mode") == "road" else p
        for k, p in plans.items()
    }
    adjacent = set()
    for distance, key, address, strip in candidates(queue, screening_plans, roads, excluded):
        adjacent.add(key)
        if plans[key]["access"]["mode"] == "yard" and strip not in excluded:
            group = "irregular" if len(plans[strip]["footprint"]) > 4 else "simple"
            ranked[group].append((distance, key, address, strip))
    lines = {}
    for road in roads.values():
        lines.setdefault(road["name"], []).append(sh.LineString(road["xy"]))
    for key, row in queue.items():
        if key in excluded or key in adjacent or row["zone"] != "playable":
            continue
        hints = row["address_hints"]
        if len(hints) != 1 or not hints[0].endswith(" Street"):
            continue
        name = hints[0].partition(" ")[2].replace(" Street", " St")
        plan = plans[key]
        if (
            name not in lines
            or "footprint" not in plan
            or type(plan.get("front")) is not int
            or plan.get("access", {}).get("mode") not in ("yard", "road")
            or plan["context"]["tile"] not in ("T_C1", "T_C2", "T_C320")
        ):
            continue
        body = sh.Polygon(plan["footprint"])
        if 45 <= body.area <= 230 and min(map(body.centroid.distance, lines[name])) <= 28:
            ranked["no_projection"].append((math.hypot(*row["center"]), key, hints[0], None))
    # The nine unprojected yard candidates yielded one usable control.
    # Fill the two open slots with the nearest buildable road plans.
    return {
        g: sorted(rows, key=lambda r: (plans[r[1]]["access"]["mode"] != "yard", r))
        for g, rows in ranked.items()
    }


def screen():
    pins = load(ROOT / "Art/World/R3a/evidence.json")["pins"]
    roads, raw = context()
    plans = {b["id"]: b for b in raw}
    queue = load(OUT.parent / "queue/private.json")
    excluded = exclusions(queue)
    pool = groups(queue, plans, roads, excluded)
    counts = {g: len(rows) for g, rows in pool.items()}
    print("Pools", counts, flush=True)
    samples = sample_sites(plans, [r[1] for group in pool.values() for r in group[:20]], pins)
    inputs, results, parts, log, names = {}, {}, [], [], {}
    for group, rows in pool.items():
        accepted = 0
        for distance, key, address, strip in rows[:20]:
            reports, placements = run({key: samples[key]}, infer=infer_shared, build=build)
            issues = reports[key]["issues"]
            if address in names.values():
                issues = [*issues, "duplicate address"]
            log.append(
                {
                    "group": group,
                    "id": key,
                    "distance_m": round(distance, 3),
                    "projection": strip,
                    "issues": issues,
                }
            )
            print(key, address, strip, issues, flush=True)
            if issues:
                continue
            inputs[key] = samples[key]
            results.update(reports)
            parts.extend(placements)
            names[key] = address
            accepted += 1
            if accepted == QUOTAS[group]:
                break
        require(accepted == QUOTAS[group], f"Not enough controls in {group}")
    require(not excluded.intersection(inputs) and len(inputs) == 8, "Reused holdout")
    require(list(inputs) == LOCKED, "Holdout changed")
    tickets = load(OUT.parent / "queue/tickets.json")
    selection = {
        "selected": list(inputs),
        "screened": log,
        "addresses": names,
        "excluded": len(excluded),
        "pools": counts,
    }
    base = {"inputs": inputs, "results": results, "placements": parts}
    return base, selection, {k: tickets[k] for k in inputs}


def select():
    require(
        not any((TARGET / name).exists() for name in ("selection.json", "tickets.json", "base")),
        "Preserve original lock and drafts",
    )
    base, selection, tickets = screen()
    selection["locked_utc"] = datetime.now(UTC).isoformat()
    save(TARGET / "base", base)
    save(TARGET, {"tickets": tickets, "selection": selection})
    copyfile(Path(__file__).with_name("validation_observations.json"), TARGET / "observations.json")


if __name__ == "__main__":
    select()
