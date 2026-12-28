"""One-pass description study. No editor, map or asset writes.

The unassisted control receives the same site and no visual cue. The prior
comparison is the indexed regional02 mesh, including a previously separate
porch if the fitter explicitly claimed that owner.
"""

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
from time import perf_counter

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from automatic import survey, generator
from transfer import context

ROOT = context.ROLL / "M8"
INPUTS = ["survey.py", "generator.py", "generate_plan.py", "generate_entry.py", "roofs.py", "sample.json"]


def read(path):
    return json.loads(path.read_bytes())


def write(path, document, *, compact=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    body = json.dumps(document, indent=None if compact else 2, allow_nan=False)
    path.write_text(body + "\n", encoding="utf8")


def fingerprint():
    return {name: sha256((HERE / name).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
            for name in INPUTS}


def report(model):
    result = dict(hold=model.get("hold"), decisions=model["decisions"])
    if not result["hold"]:
        d = model["design"]
        result.update(windows=len(d["windows"]), doors=len(d["doors"]),
                      stairs=[t["steps"] for t in d["landings"]],
                      placements=len(model["economy"]), finishes=model["record"]["finishes"])
    return result


def include_definition(defs, name, body):
    if name in defs and defs[name] != body:
        raise ValueError("Conflicting mesh definitions for " + name)
    defs[name] = body


def comparison(site, guided, control):
    """Build a single review input so all versions share grade and framing."""
    if site.get("hold"):
        return None
    key = site["id"]
    result = dict(site=dict(site), definitions={}, previous=[])
    modes = {"economy": guided, "unassisted": control}
    claimed = set()
    for name, model in modes.items():
        if model.get("hold"):
            continue
        if model["site"]["frame"] != site["frame"]:
            raise ValueError("Site frame changed for " + key)
        result[name] = list(model["economy"])
        for mesh, definition in model["definitions"].items():
            include_definition(result["definitions"], mesh, definition)
        porch = model["decisions"].get("porch_id")
        if porch:
            claimed.add(porch)
        if "design" not in result:
            result.update(design=model["design"], site=dict(model["site"]))
    # Background buildings are constant. A generated path belongs only to
    # the model with the matching entry, never to the old regional body.
    result["site"]["walks_by_model"] = {"previous": []}
    for name, model in modes.items():
        if name in result:
            result["site"]["walks_by_model"][name] = model["site"]["surround"].get("paving", [])
    # A linked frontage piece can hide the entire house. Draw its actual
    # regional windows and doors in every version which leaves it in place.
    frontage = {p["id"] for p in site["auxiliary"] if p.get("has_owner")
                and min(y for x, y in p["footprint"]) <= 0.25}
    owners = claimed | frontage
    result["site"]["neighbors"] = [p for p in site["neighbors"] + site["auxiliary"]
                                    if p["id"] not in owners and p.get("has_owner", True)]
    for owner in [key, *sorted(owners)]:
        placement = dict(id=owner + "/phase2", site=key, mesh=context._mesh(owner), loc=[0, 0, 0],
                         yaw=0, scale=[1, 1, 1], overrides={}, solid=True)
        result["previous"].append(placement)
        result["definitions"][placement["mesh"]] = context._faces(site, owner)
        for name, model in modes.items():
            if name in result and owner != key and owner != model["decisions"].get("porch_id"):
                result[name].append(placement)
    return result


def trial(rows, observations, output, *, sites=None):
    start = perf_counter()
    if sites is None:
        sites = survey.survey(rows)
    seconds = perf_counter() - start
    records = []
    for row in rows:
        key, ref = row["id"], row["ref"]
        site = sites[key]
        if site["ref"] != ref or site["address"] != row["address"]:
            raise ValueError("Input identity changed")
        observation = observations.get(ref, {})
        t0 = perf_counter()
        guided = generator.generate(site, observation.get("cues", {}))
        dt = perf_counter() - t0
        control = generator.generate(site, {})
        item = dict(ref=ref, id=key, address=row["address"], street=site.get("street"),
                    facade_bearing=row.get("view", {}).get("bearing"),
                    guidance=observation, lidar=site.get("lidar"), walk=site.get("walk_measured"),
                    approach=site.get("approach"), street_edge=site.get("edge"),
                    wall_count=len(site.get("walls", [])), fit_seconds=round(dt, 4),
                    guided=report(guided), unassisted=report(control))
        records.append(item)
        paired = comparison(site, guided, control)
        folder = output / "models" / ref
        if paired:
            write(folder / (site["address"].split()[0] + ".json"), paired, compact=True)
        if "record" in guided:
            write(output / "descriptions" / (ref + ".json"), guided["record"])
        print(ref, item["address"], guided.get("hold", "fit"), flush=True)
    if len(set(i["ref"] for i in records)) != len(rows):
        raise ValueError("Duplicate test case")
    data = dict(inputs=fingerprint(), survey_seconds=round(seconds, 3),
                elapsed_including_control_and_comparator=round(perf_counter() - start, 3),
                rows=records)
    write(output / "results.json", data)
    print({mode: Counter(i[mode]["hold"] or "fit" for i in records)
           for mode in ("guided", "unassisted")})
    return data

VOCAB = dict(
    roof={"flat", "front_gable", "side_gable", "hip", "gambrel"},
    roof_color=set(generator.ROOFS), walls=set(generator.WALLS),
    porch={"none", "partial", "full", "canopy"},
    entry={"left", "right", "center", "paired"},
)


def accepted(rows, readings):
    if set(readings) != {r["ref"] for r in rows}:
        raise ValueError("One observation or explicit blank required per target")
    clean = {}
    for ref, reading in readings.items():
        if reading["confidence"] not in {"high", "medium", "low"}:
            raise ValueError(f"Missing identification confidence for {ref}")
        cues = {}
        for k, v in reading["cues"].items():
            if k not in generator.FIELDS:
                raise ValueError(f"Unknown input {ref}/{k}")
            if v in (None, "unknown"):
                continue
            if k in VOCAB:
                valid = v in VOCAB[k]
            elif k == "shutters":
                valid = type(v) is bool
            else:
                valid = type(v) is int and 1 <= v <= (4 if k == "floors" else 12)
            if not valid:
                raise ValueError(f"Invalid cue {ref}/{k}/{v}")
            cues[k] = v
        clean[ref] = dict(reading, cues=cues if reading["confidence"] != "low" else {})
    return clean


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze", action="store_true", help="Record scripts before exposing new cases")
    args = cli.parse_args()
    target = ROOT / "first"
    manifest = target / "inputs.json"
    if args.freeze:
        target.mkdir(parents=True, exist_ok=True)
        with manifest.open("x", encoding="utf8") as stream:
            json.dump(fingerprint(), stream, indent=2)
        print("Locked", manifest)
        return
    if not manifest.exists() or read(manifest) != fingerprint():
        raise ValueError("Missing lock or changed sample. Check first/inputs.json and --freeze.")
    rows = read(HERE / "sample.json")["sites"]
    cues = accepted(rows, read(HERE / "observations.json")["readings"])
    trial(rows, cues, target)


if __name__ == "__main__":
    main()
