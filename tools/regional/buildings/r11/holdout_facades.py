"""Replay the locked R11 façade trial offline. Do not install these drafts."""

import json
from pathlib import Path
from time import perf_counter

from facade_study import evaluate
from holdout import LOCKED, STUDY
from inventory import require

EVIDENCE = Path(__file__).with_name("holdout_evidence.json")
TARGET = STUDY.parent / "assisted"


def compare_sources():
    inputs, results, rows = [
        json.loads((STUDY / (name + ".json")).read_bytes())
        for name in ("inputs", "results", "placements")
    ]
    evidence = json.loads(EVIDENCE.read_bytes())
    require(list(inputs) == LOCKED and set(evidence) == set(LOCKED), "Unexpected study cohort")
    for k, cue in evidence.items():
        require(cue["id"] == k and cue["source"], "Check reference ID and source")
        require(not results[k]["issues"], "Missing baseline")
    # Replay the recorded choices before adding the independent aerial observations.
    blind = evaluate(inputs, results, rows, {})
    require(blind["placements"] == rows, "Unassisted baseline changed")
    records = evaluate(inputs, results, rows, {k: v["records_only"] for k, v in evidence.items()})
    start = perf_counter()
    replay = evaluate(inputs, results, rows, evidence)
    seconds = perf_counter() - start
    fields = {}
    for k in LOCKED:
        prior = records["audit"][k]["assisted"]
        combined = replay["audit"][k]["assisted"]
        fields[k] = {
            name: [prior.get(name), combined.get(name)]
            for name in ("type", "finish", "group", "upper_count")
            if prior.get(name) != combined.get(name)
        }
        for variant in (records, replay):
            if not variant["audit"][k]["changed"]:
                require(
                    [p for p in variant["placements"] if p["site"] == k]
                    == [p for p in rows if p["site"] == k],
                    "Unexpected edit",
                )
        require(
            replay["inputs"][k]["plan"]["footprint"] == inputs[k]["plan"]["footprint"],
            "Footprint moved",
        )
        require(replay["results"][k]["mass"] == results[k]["mass"], "Shell changed")
        require(replay["results"][k]["checks"]["doors"] == 1, "Check the entrance")
    replay["comparison"] = {"records": records["summary"], "added_fields": fields}
    return replay, seconds


def run_study():
    require(not (TARGET / "Automatic.blend").exists(), "Preserve the saved assisted study")
    replay, seconds = compare_sources()
    TARGET.mkdir(exist_ok=True)
    for name, data in replay.items():
        (TARGET / (name + ".json")).write_text(json.dumps(data, allow_nan=False, separators=(",", ":")))
    print(replay["summary"], "assisted seconds", round(seconds, 3))


if __name__ == "__main__":
    run_study()
