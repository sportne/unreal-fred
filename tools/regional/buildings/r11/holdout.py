"""Reproduce the eight R11 baselines, in selection order, without façade evidence."""

import json
import math
from time import perf_counter

from experiment import OUT, run, sample_sites
from followup import build, infer_shared
from inventory import BASE, ROLLOUT, ROOT, read, require
from roof_check import EDGES

STUDY = OUT.parent / "eight/base"
GROUPS = {
    "central": ((0, 0), ("Caroline", "William", "Princess Anne")),
    "northwest": ((-650, 600), ("Canal", "Charles", "Maury", "Herndon", "Prince Edward", "Stuart")),
}
# Lock the first successful drafts before reference work. Never substitute later.
LOCKED = [
    f"VGIN:{n}" for n in (2317429, 2317273, 2317125, 2317112, 2321639, 2321736, 2321696, 2321678)
]


def prior_ids():
    earlier = json.loads((OUT.parent / "next/inputs.json").read_bytes())
    installed = json.loads((ROOT / "Art/World/R3a/recipes.json").read_bytes())
    r9 = {s["id"] for s in json.loads((ROLLOUT / "R9/sites/sites.json").read_bytes())}
    require((len(earlier), len(installed), len(r9)) == (54, 240, 238), "Prior cohorts changed")
    # Roof checks and neighbors discussed in frontage_sources.md.
    return earlier.keys() | installed.keys() | r9 | EDGES.keys() | {"VGIN:2317153", "VGIN:2317353"}


def ranked(queue, plans, excluded, anchor, streets):
    suffixes = tuple(f" {s} Street" for s in streets)
    candidates = []
    for key, site in queue.items():
        if key in excluded or site["zone"] != "playable":
            continue
        hints = site["address_hints"]
        distance = math.dist(site["center"], anchor)
        if distance > 500 or len(hints) != 1 or not hints[0].endswith(suffixes):
            continue
        plan = plans[key]
        reason = None
        if plan["context"]["tile"] not in ("T_C1", "T_C2", "T_C320"):
            reason = "unsupported terrain tile"
        elif "footprint" not in plan or type(plan.get("front")) is not int:
            reason = "no indexed front or footprint"
        candidates.append((distance, key, reason))
    return sorted(candidates)


def screen(groups, data):
    inputs, results, placements, log = {}, {}, [], []
    for name, candidates in groups.items():
        accepted = 0
        for distance, key, skip in candidates:
            item = {"group": name, "id": key, "distance_m": round(distance, 3)}
            log.append(item)
            if skip:
                item["skip"] = [skip]
                continue
            start = perf_counter()
            reports, rows = run({key: data[key]}, infer=infer_shared, build=build)
            item["fit_s"] = perf_counter() - start
            if reports[key]["issues"]:
                item["skip"] = reports[key]["issues"]
                continue
            inputs[key] = data[key]
            results.update(reports)
            placements.extend(rows)
            accepted += 1
            if accepted == 4:
                break
        require(accepted == 4, f"Too few valid drafts in {name}")
    return inputs, results, placements, log


def main():
    require(not (STUDY / "Automatic.blend").exists(), "Preserve the saved baseline and its inputs")
    start = perf_counter()
    pins = json.loads((ROOT / "Art/World/R3a/evidence.json").read_bytes())["pins"]
    plans = {p["id"]: p for p in read(BASE + "plan.json", pins)["buildings"]}
    queue = json.loads((OUT.parent / "queue/private.json").read_bytes())
    prior = prior_ids()
    groups = {name: ranked(queue, plans, prior, *args) for name, args in GROUPS.items()}
    ids = [key for group in groups.values() for _, key, skip in group if not skip]
    data = sample_sites(plans, ids, pins)
    prepared = perf_counter()
    inputs, results, placements, log = screen(groups, data)
    require(list(inputs) == LOCKED, "Holdout changed")
    timing = {
        "inputs_s": prepared - start,
        "screening_s": perf_counter() - prepared,
        "accepted_fit_s": sum(s["fit_s"] for s in log if "skip" not in s),
    }
    selection = {
        "groups": GROUPS,
        "radius_m": 500,
        "screened": log,
        "selected": LOCKED,
        "timing": timing,
    }
    outputs = {
        "inputs": inputs,
        "results": results,
        "placements": placements,
        "selection": selection,
    }
    STUDY.mkdir(parents=True, exist_ok=True)
    for name, value in outputs.items():
        (STUDY / f"{name}.json").write_text(
            json.dumps(value, allow_nan=False, separators=(",", ":"))
        )
    print(len(placements), "placements", timing)


if __name__ == "__main__":
    main()
