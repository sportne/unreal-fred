"""Second R11 holdout. Select before observation, then replay the existing rules."""

import json
import sys
from time import perf_counter

from facade_study import evaluate as apply_facades
from holdout import (
    BASE,
    GROUPS,
    OUT,
    ROOT,
    STUDY,
    prior_ids,
    ranked,
    read,
    require,
    sample_sites,
    screen,
)
from shape_study import HERE, load
from shape_study import evaluate as apply_shapes

DEST = OUT.parent / "fresh"
IDS = [f"VGIN:{i}" for i in (2324369, 2317086, 2317019, 2324496, 2321715, 2321587, 2320944, 2320836)]


def save(path, outputs):
    require(not (path / "Automatic.blend").exists(), "Preserve saved scene")
    path.mkdir(exist_ok=True, parents=True)
    for name, value in outputs.items():
        (path / (name + ".json")).write_text(json.dumps(value, allow_nan=False, separators=(",", ":")))


def select():
    pins = load(ROOT / "Art/World/R3a/evidence.json")["pins"]
    plans = {p["id"]: p for p in read(BASE + "plan.json", pins)["buildings"]}
    queue = load(OUT.parent / "queue/private.json")
    excluded = prior_ids() | {x["id"] for x in load(STUDY / "selection.json")["screened"]}
    groups = {g: ranked(queue, plans, excluded, *args) for g, args in GROUPS.items()}
    ids = [k for group in groups.values() for _, k, skip in group if not skip]
    data = sample_sites(plans, ids, pins)
    inputs, results, parts, log = screen(groups, data)
    require(list(inputs) == IDS and excluded.isdisjoint(inputs), "Changed or reused holdout")
    save(
        DEST / "base",
        {
            "inputs": inputs,
            "results": results,
            "placements": parts,
            "selection": {"screened": log, "selected": IDS},
        },
    )


def replay():
    evidence = load(HERE / "fresh_evidence.json")
    cues = load(HERE / "fresh_cues.json")
    source = DEST / "base"
    old = [load(source / (x + ".json")) for x in ("inputs", "results", "placements")]
    require(list(old[0]) == IDS and set(IDS) == evidence.keys() == cues.keys(), "Unexpected cohort")
    for k, v in evidence.items():
        require(v["id"] == k and v["source"], "Missing source")
    start = perf_counter()
    control = apply_facades(*old, evidence)
    save(DEST / "assisted", control)
    mid = perf_counter()
    trial = apply_shapes("pass3", prior=DEST / "assisted", refs=evidence, cues=cues)
    end = perf_counter()
    for k in IDS:
        require(control["results"][k]["mass"] == old[1][k]["mass"], "Control mass changed")
        require(
            trial["inputs"][k]["plan"]["footprint"] == old[0][k]["plan"]["footprint"], "Moved footprint"
        )
        require(trial["results"][k]["checks"]["doors"] == 1, "Invalid entry")
        if "held" in trial["audit"][k]:

            def parts(data, site=k):
                return [p for p in data["placements"] if p["site"] == site]

            require(parts(control) == parts(trial), "Held site changed")
    trial["seconds"] = {"facades": mid - start, "fit": end - mid}
    save(DEST / "fitted", trial)
    print(trial["seconds"])
    print(control["summary"])
    for k, v in trial["audit"].items():
        print(k, v)


if __name__ == "__main__":
    {"select": select, "replay": replay}[sys.argv[1]]()
