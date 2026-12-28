"""Reapply optional combinations to the frozen Lafayette export. Run with python -B."""

from pathlib import Path
import sys
from time import perf_counter

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from automatic import revisit, trial
from combinations import engine, wings
from manhattan.sites import batch, require
from rehearsal import geometry, residual as old
from rehearsal.residual import digest, write

WORK = old.WORK.parent / "M10"
GEO = WORK / "geometry"
CUES = HERE / "cues.json"
VIEWS = ("views", "pavement", "street", "detail", "context", "control")


def replay(rows, sites, records, baseline, report, cues):
    require(cues.keys() <= {r["ref"] for r in rows}, "Unknown site in readings")
    for row in rows:
        key, ref = row["id"], row["ref"]
        if ref not in baseline:
            continue
        site, item = sites[key], report[key]
        require(revisit.signature(engine.assemble(site, records[key]))[0]
                == baseline[ref]["model_sha256"] == item["model_sha256"],
                "Prior design changed " + ref)
        hints = item["inputs"]["features"]
        extras = cues.get(ref, {})
        require(hints.keys().isdisjoint(extras), "Reading overwrites M9 evidence " + ref)
        record = records[key] = engine.adjust(site, records[key], hints | extras)
        model = engine.assemble(site, record)
        item.update(trial.report(model), additional_hints=extras,
                    model_sha256=revisit.signature(model)[0])
    return records, report


def main():
    start = perf_counter()
    rows, sites, records = old.inputs()
    before = batch.load(old.GEO / "audit.json")
    baseline = batch.load(old.GEO / "manifest.json")
    original = {p.name: digest(p) for p in old.INPUTS}
    require(before["inputs"] == original and before["files"]["manifest.json"]
            == digest(old.GEO / "manifest.json"), "Re-export the M9 reference first")
    cues = batch.load(CUES)
    records, report = replay(rows, sites, records, baseline, batch.load(old.INPUTS[3]), cues)
    # Rebuild after serialization. No implicit carry-over of Python state.
    write(WORK / "sites.json", (old.WORK / "sites.json").read_bytes())
    write(WORK / "descriptions.json", records)
    write(WORK / "report.json", report)
    records = batch.load(WORK / "descriptions.json")
    results, outcomes = geometry.exports(
        rows, sites, records, batch.load(old.HERE / "holds.json"),
        assemble=engine.for_street, owners_for=wings.ownership)
    require(baseline.keys() == results.keys(), "Export set changed " + str({
        ref: outcomes[ref] for ref in baseline.keys() ^ results.keys()}))
    changed = []
    prior_entries = batch.load(old.GEO / "entries.json")
    for ref, (_, baked, entry, _) in results.items():
        require(entry == prior_entries[ref], "Changed ground approach " + ref)
        key = baked["id"]
        require(report[key]["model_sha256"] == baked["model_sha256"],
                "Serializing changed the design " + ref)
        applied = any(d["applied"] for d in report[key]["decisions"].get("combinations", {}).values())
        require(applied == (baked["sha"] != baseline[ref]["sha"]),
                "Unexpected geometry difference or missing feature " + ref)
        if applied:
            changed.append(ref)
    for ref, result in outcomes.items():
        require((result.get("hold"), result["stage"]) ==
                (before["outcomes"][ref].get("hold"), before["outcomes"][ref]["stage"]),
                "Unexpected hold change " + ref)
    require(original == {p.name: digest(p) for p in old.INPUTS}, "M9 inputs changed")
    for name in VIEWS:
        path = old.WORK / (name + ".json")
        write(WORK / path.name, path.read_bytes())
    inputs = [old.INPUTS[0], *(WORK / p.name for p in old.INPUTS[1:5]), old.INPUTS[5]]
    write(WORK / "run.json", dict(
        baseline=original, cues=digest(CUES), changed=changed,
        outputs={p.name: digest(p) for p in inputs[1:4]}))
    geometry.store_exports({p.name: digest(p) for p in inputs}, results, outcomes, GEO)
    owners = old.checked_owners(batch.load(GEO / "manifest.json"), outcomes, rows, sites,
                                records, old.evidence(), owners_for=wings.ownership, folder=GEO)
    plans, buffers = old.prepare(owners)
    for label in plans:
        write(WORK / "residual" / (label + ".bin"), buffers[label[-4:]])
    write(WORK / "residual/plans.json", plans)
    print("Changed", len(changed), *changed)
    print("Owners", len(owners), "batches", len(plans),
          "replay seconds", round(perf_counter() - start, 2))


if __name__ == "__main__":
    main()
