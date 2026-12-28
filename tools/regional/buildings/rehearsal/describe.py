"""Rehearse frozen M8 Light on the M9 principals, preserving every hold.

Run with --survey-only for the baseline. After locking one reading per site
run without flags. All outputs go under Saved/regional-rollout/M9. The site,
description and report maps are keyed by VGIN owner ID. Observations use Bxx.
"""

import argparse
from collections import Counter
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import sys
from time import perf_counter

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from automatic import generator, revisit, survey, trial
from rehearsal import selection

WORK = survey.ROLLOUT / "M9"
LOCK = HERE / "block.json"
OBSERVATIONS = HERE / "observations.json"
ANONYMOUS = "No NAD address to identify a street. View is a targeting estimate only."
# The original M8 survey used 00a88cb24e9e9361b916a316021b8595d590dcb5a9b436f79e81faa4b7ebb118.
# R12C keeps collapsed, unowned triangles as obstacles and moves close
# shared corners inward. Give these rules a new identity on replay.
# Arc retries shallow edge conflicts and can reserve a paved join for steps.
# Check for spurious porch wings and prefer the observed deck at hidden entries.
# Prior Ring tools 0bd0a18114dde5044e7ad8f4b6319296f6609daef3d95c7abe498b806a01ad21.
FROZEN = "9532282da8fcc6c918d9492f8a04286942e1ad74452c0b25cea50c17e9419ace"
FILES = (
    "accents.py", "approach.py", "dormers.py", "generate_entry.py", "generate_plan.py",
    "generator.py", "motifs.json", "revisit.py", "rhythm.py", "roofs.py", "survey.py", "trial.py",
)
FEATURES = {
    "steps": ("left", "right", "center"), "garage": ("left", "right"),
    "projection": ("left", "right"), "attic_pair": (True,),
    "dormers": ("single", "pair", "wide"), "picture": ("center",),
    "door_paint": ("red",), "upper_count": (3,), "upper_pairs": (True,),
    "left_pair": (True,), "upper_bay": (True,), "chimney": ("left", "offset"),
    "front_peak": ("right", "center"), "peak_color": tuple(generator.WALLS),
}


def digest(path):
    return sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def verify():
    pins = {name: digest(HERE.parent / "automatic" / name) for name in FILES}
    if sha256(json.dumps(pins, sort_keys=True).encode()).hexdigest() != FROZEN:
        raise ValueError("Frozen M8 generator changed")
    return pins


def unique(pairs):
    data = dict(pairs)
    if len(data) != len(pairs):
        raise ValueError("Duplicate key in observations")
    return data


def write(path, data, compact=False):
    raw = (json.dumps(data, indent=None if compact else 2, allow_nan=False) + "\n").encode()
    if path.exists() and path.read_bytes() == raw:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_bytes(raw)
    tmp.replace(path)


def surveys(rows):
    # _front expects a string containing a number and street. Leave both absent
    # on anonymous sites, retain the raw failure, and restore the null address.
    requests = [dict(r, address=r["address"] or "") for r in rows]
    sites = survey.survey(requests)
    if sites.keys() != {r["id"] for r in rows}:
        raise ValueError("Missing or extra surveys")
    for row in rows:
        site = sites[row["id"]]
        if not row["address"]:
            site.update(address=None, survey_error=site.get("hold"), hold=ANONYMOUS)
        if any(site[k] != row[k] for k in ("ref", "id", "address")):
            raise ValueError("Moved survey " + row["ref"])
    return sites


def baseline(rows, sites):
    fields = ("id", "ref", "address", "road", "street", "frame", "front_span", "width",
              "curb_y", "walk", "walk_gaps", "walk_measured", "walk_material", "approach",
              "source", "tiles", "lidar", "hold", "survey_error")
    return {r["id"]: {k: v for k, v in sites[r["id"]].items() if k in fields}
            for r in rows}


def guidance(rows, readings):
    """Keep the original observations in the report, including unused low-confidence cues."""
    if set(readings) != {r["ref"] for r in rows} or len(readings) != len(rows):
        raise ValueError("One observation or explicit blank required per locked principal")
    notes = {}
    for row in rows:
        ref = row["ref"]
        note = readings[ref]
        if any(k in note and note[k] != row[k] for k in ("ref", "id", "address")):
            raise ValueError("Mismatched observation " + ref)
        if note.get("date"):
            date.fromisoformat(note["date"])
        elif note["confidence"] not in ("low", "unknown"):
            raise ValueError("Missing reference date " + ref)
        if note.get("look") not in ("N", "E", "S", "W", None):
            raise ValueError("Invalid viewing direction " + ref)
        confidence = "low" if note["confidence"] == "unknown" else note["confidence"]
        features = {}
        for k, v in note.get("features", {}).items():
            if k not in FEATURES:
                raise ValueError(f"Unknown feature {ref}/{k}")
            if v in (None, "unknown"):
                continue
            if not any(type(v) is type(option) and v == option for option in FEATURES[k]):
                raise ValueError(f"Invalid feature {ref}/{k}/{v}")
            if confidence != "low":
                features[k] = v
        notes[ref] = dict(confidence=confidence, cues=note["cues"], features=features)
    return trial.accepted(rows, notes)


def portable(row, site, model):
    """Only reopen serialized controls. A changed model is an integration error."""
    record = json.loads(json.dumps(model["record"], allow_nan=False))
    if any(record["evidence"][k] != row[k] for k in ("id", "ref", "address")):
        raise ValueError("Moved model " + row["ref"])
    reopened = generator.assemble(site, record)
    original = json.loads(json.dumps(revisit.signature(model), allow_nan=False))
    replay = json.loads(json.dumps(revisit.signature(reopened), allow_nan=False))
    if original != replay:
        raise ValueError("Changed model, walk or porch on replay " + row["ref"])
    return record, original[0]


def describe(rows, sites, readings):
    """One describe call per site, including survey holds. No retries or selective controls."""
    notes = guidance(rows, readings)
    records, report = {}, {}
    elapsed = 0
    for row in rows:
        key, ref = row["id"], row["ref"]
        site, note = sites[key], notes[ref]
        start = perf_counter()
        try:
            model = revisit.describe(site, note["cues"], note["features"])
        except survey.ERRORS as exc:
            # Some supplemental adjustments can fail outside generator.generate.
            model = dict(hold=f"{type(exc).__name__}: {exc}", decisions={})
        elapsed += perf_counter() - start
        item = dict(row, guidance=readings[ref], inputs=note, street=site.get("street"),
                    approach=site.get("approach"), **trial.report(model))
        if site.get("hold") and model.get("hold") != site["hold"]:
            raise ValueError("Survey hold lost " + ref)
        if model.get("hold"):
            records[key] = {"hold": model["hold"]}
            item["stage"] = "survey" if site.get("hold") else "description"
        else:
            records[key], item["model_sha256"] = portable(row, site, model)
            item["stage"] = "draft"
        report[key] = item
    if not (len(rows) == len(records) == len(report) == len(sites)):
        raise ValueError("Incomplete block rehearsal")
    return records, report, elapsed


def counts(report):
    rows = list(report.values())
    groups = {
        "all": rows,
        "addressed": [r for r in rows if r["address"]],
        "prior": [r for r in rows if r["prior"]],
        "ordinary": [r for r in rows if r["house_proxy"]],
        "ordinary_no_prior_fit": [r for r in rows if r["house_proxy"] and not r["prior"]],
    }
    return {k: dict(attempted=len(v), **Counter(r["stage"] for r in v)) for k, v in groups.items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--survey-only", action="store_true")
    args = parser.parse_args()
    verify()
    locked = trial.read(LOCK)
    if locked != selection.draw():
        raise ValueError("M9 block drift")
    rows = locked["sites"]
    start = perf_counter()
    sites = surveys(rows)
    elapsed = perf_counter() - start
    write(WORK / "sites.json", sites, compact=True)
    write(WORK / "survey.json", baseline(rows, sites))
    print("Survey", round(elapsed, 2), Counter(s.get("hold", s.get("approach")) for s in sites.values()))
    if args.survey_only:
        return
    pins = {p.name: digest(p) for p in (LOCK, OBSERVATIONS)}
    readings = json.loads(OBSERVATIONS.read_bytes(), object_pairs_hook=unique)["readings"]
    records, report, fit_seconds = describe(rows, sites, readings)
    if pins != {p.name: digest(p) for p in (LOCK, OBSERVATIONS)}:
        raise ValueError("Inputs changed during description")
    verify()
    write(WORK / "descriptions.json", records)
    write(WORK / "report.json", report)
    result = dict(autogen=FROZEN, inputs=pins, counts=counts(report),
                  survey_seconds=round(elapsed, 4), describe_seconds=round(fit_seconds, 4),
                  outputs={name: digest(WORK / name) for name in ("sites.json", "descriptions.json", "report.json")})
    write(WORK / "run.json", result)
    print(result["counts"])


if __name__ == "__main__":
    main()
