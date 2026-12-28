"""Evaluate one batch correction without editing the original cases or grades.

The frozen run remains the basis for the automatic yield claim. Supplemental
inputs describe visible features, never dimensions or replacement placements.
"""

import argparse
import json
from hashlib import sha256
from pathlib import Path
import sys
from time import perf_counter

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from automatic import approach, dormers, generator, trial
from storefronts import studio


def improve(site, cues, hints):
    proposal = approach.refine(site, cues, hints)
    if proposal.get("hold"):
        return proposal
    record = dormers.balance(proposal["record"], attic_pair=hints.get("attic_pair", False), site=site)
    record = dormers.add(record, hints.get("dormers"))
    if hints:
        record["evidence"]["supplemental"] = hints
    # Re-open the actual portable description before inspecting the geometry.
    # In particular a garage must not depend on an in-memory door override.
    try:
        return generator.assemble(site, json.loads(json.dumps(record, allow_nan=False)))
    except ValueError as exc:
        proposal["decisions"]["fallbacks"].append("Omitted roof adjustment. " + str(exc))
        return proposal


def signature(model):
    if model.get("hold"):
        return None
    return (studio.model_hashes(model, ["economy"])["economy"],
            model["site"]["surround"].get("paving", []),
            model["decisions"].get("porch_id"))


def finish(site, proposal, motifs):
    """A final round of observed details. Keep the approach and existing doors."""
    if proposal.get("hold") or not motifs:
        return proposal
    from automatic import accents, rhythm

    record = proposal["record"]
    for module, keys in ((rhythm, {"picture", "door_paint", "upper_count",
                                   "upper_pairs", "left_pair", "upper_bay"}),
                         (accents, {"chimney", "front_peak", "peak_color"})):
        hints = {k: v for k, v in motifs.items() if k in keys}
        if hints:
            record = module.adjust(record, hints, site)
    result = generator.assemble(site, json.loads(json.dumps(record, allow_nan=False)))
    for key in ("entrance_centers", "porch_id", "paths", "floors"):
        if proposal["decisions"].get(key) != result["decisions"].get(key):
            raise ValueError("A surface detail changed " + key)
    if result["site"]["surround"].get("paving") != proposal["site"]["surround"].get("paving"):
        raise ValueError("A surface detail moved an approach")
    return result


def describe(site, cues, features=None):
    """Build one Light description from a survey and a single set of observations.

    Only the study runner needs earlier controls or a sample list. A missing
    feature is unknown, so an unobserved entrance keeps the procedural fit.
    """
    features = features or {}
    hints = {k: v for k, v in features.items()
             if k in {"steps", "garage", "projection", "attic_pair", "dormers"}}
    return finish(site, improve(site, cues, hints), features)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--final", action="store_true", help="Also apply the observed roof and opening motifs")
    final = cli.parse_args().final
    root = trial.ROOT
    out = root / ("final" if final else "second")
    first = trial.read(root / "first/results.json")
    if trial.fingerprint() != first["inputs"]:
        raise ValueError("The frozen controls have changed")
    rows = trial.read(HERE / "sample.json")["sites"]
    notes = trial.accepted(rows, trial.read(HERE / "observations.json")["readings"])
    extra = trial.read(HERE / "additional.json")["observations"]
    motifs = trial.read(HERE / "motifs.json")["observations"] if final else {}
    if not (extra.keys() | motifs.keys()) <= notes.keys():
        raise ValueError("Unknown target in supplemental observations")
    sources = ["revisit.py", "approach.py", "dormers.py", "additional.json", "observations.json"]
    if final:
        sources += ["accents.py", "rhythm.py", "motifs.json"]
    hashes = {name: sha256((HERE / name).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
              for name in sources}
    start = perf_counter()
    surveys = trial.survey.survey(rows)
    results = []
    for row, before in zip(rows, first["rows"], strict=True):
        ref, key = row["ref"], row["id"]
        if before["ref"] != ref or before["id"] != key or notes[ref] != before["guidance"]:
            raise ValueError("Changed inputs for " + ref)
        site, cues, hints = surveys[key], notes[ref]["cues"], extra.get(ref, {})
        original = generator.generate(site, cues)
        if before["guided"] != json.loads(json.dumps(trial.report(original))):
            raise ValueError("First pass did not reproduce for " + ref)
        tick = perf_counter()
        middle = improve(site, cues, hints)
        revised = finish(site, middle, motifs.get(ref, {}))
        dt = perf_counter() - tick
        changed = signature(original) != signature(revised)
        if original.get("hold") != revised.get("hold"):
            raise ValueError("Holds must carry through this comparison")
        results.append(dict(before, revised=changed, hints={**hints, **motifs.get(ref, {})},
                            motif_change=signature(middle) != signature(revised),
                            guided=trial.report(revised), fit_seconds=round(dt, 4)))
        if changed:
            batch = trial.comparison(site, revised, original)
            batch["original"] = batch.pop("unassisted")
            walks = batch["site"]["walks_by_model"]
            walks["original"] = walks.pop("unassisted")
            stem = row["address"].split()[0]
            prior = trial.read(root / "first/models" / ref / (stem + ".json"))
            # The same prior attachment must remain in the control even for
            # a newly claimed porch. Compare owner, mesh and transform.
            if studio.model_hashes(batch, ["original"])["original"] != studio.model_hashes(prior, ["economy"])["economy"]:
                raise ValueError("Original geometry changed for " + ref)
            trial.write(out / "models" / ref / (stem + ".json"), batch, compact=True)
            trial.write(out / "descriptions" / (ref + ".json"), revised["record"])
            print(ref, row["address"], results[-1]["hints"])
    trial.write(out / "results.json", dict(original=first["inputs"], inputs=hashes,
                elapsed_s=round(perf_counter() - start, 3), rows=results))


if __name__ == "__main__":
    main()
