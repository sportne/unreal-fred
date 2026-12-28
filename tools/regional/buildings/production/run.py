"""Compose the complete active set of supervised Light drafts in neighborhood scratch."""

import argparse
from collections import Counter
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from manhattan.sites import ROOT, batch, require
from production import fit, inventory
from rehearsal import describe, geometry, residual
from rehearsal.residual import digest, write

HOME = inventory.HOME
INPUTS = ("batch.json", "readings.json", "decisions.json")
AGGREGATES = ("block.json", "sites.json", "descriptions.json", "report.json", "run.json")


def versions():
    """Invalidate affected caches when the implementation or pinned inputs change."""
    describe.verify()
    base = HERE.parent
    pins = [digest(ROOT / "Art/World/R3a" / n) for n in ("evidence.json", "recipes.json")]
    dirs = ("automatic", "combinations", "rehearsal", "residential", "urban", "manhattan",
            "transfer", "r11", "storefronts", "wolfe")
    files = [p for d in dirs for p in (base / d).glob("*.py")
             if not p.name.startswith(("test_", "ue_")) and p.name != "stage.py"]
    files += [HERE / "fit.py", HERE / "upper_windows.py"]
    rules = {p.relative_to(base).as_posix(): describe.digest(p) for p in files}
    env = [pins, sys.version, geometry.np.__version__, geometry.sh.__version__]
    survey = {k: v for k, v in rules.items() if k.startswith(
        ("automatic/survey", "rehearsal/describe", "residential/", "manhattan/", "r11/"))}
    return dict(survey=fit.signature([env, survey]), rules=fit.signature([env, rules]),
                workflow=describe.digest(HERE / "run.py"))


def sources(root, names):
    result = {}
    for name in sorted(names):
        inventory.safe_name(name)
        for file in INPUTS:
            path = root / name / file
            result[name + "/" + file] = digest(path) if path.is_file() else None
    return result


def inputs(root, names):
    batches, readings, decisions = [], {}, {}
    for name in sorted(names):
        folder = root / inventory.safe_name(name)
        data = batch.load(folder / "batch.json")
        require(data["name"] == name, "Misfiled batch " + name)
        batches.append(data)
        keys = {r["id"] for r in data["sites"]}
        for file, target in (("readings.json", readings), ("decisions.json", decisions)):
            path = folder / file
            if path.exists():
                entries = batch.load(path)
                require(isinstance(entries, dict) and entries.keys() <= keys,
                        "Unknown or misfiled stable ID in " + str(path))
                target.update(entries)
    inventory.validate_batches(batches)
    for key, choice in decisions.items():
        require(isinstance(choice, dict) and choice.keys() == {"action", "reason"}
                and choice["action"] in ("hold", "revert", "draft")
                and isinstance(choice["reason"], str) and choice["reason"].strip(),
                "Expected action and reason for " + key)
    rows = sorted((r for b in batches for r in b["sites"]), key=lambda r: r["id"])
    require(all(re.fullmatch(r"[A-Za-z0-9_]+", r["ref"]) for r in rows), "Unsafe ref")
    return rows, readings, decisions


def previous(out):
    receipt = out / "receipt.json"
    if not receipt.exists():
        return {"files": {}, "sources": {}, "sites": {}, "batches": []}
    old = batch.load(receipt)
    require(old.get("seal") == fit.signature({k: v for k, v in old.items() if k != "seal"}),
            "Changed transfer receipt")
    for name, sha in old["files"].items():
        path = out / name
        require(path.resolve() == path and path.is_relative_to(out) and path.is_file()
                and digest(path) == sha, "Missing or manually edited export " + name)
    return old


def changes(old, names, current, drop, replace):
    """Never infer deletion of a whole neighborhood, a correction or a refusal."""
    missing = set(old["batches"]) - set(names)
    require(missing == set(drop), f"Confirm omitted batches with --drop {sorted(missing)}")
    before = old["sites"]
    for key, prev in before.items():
        if prev["batch"] in missing:
            require(key not in current, "Moved owner " + key)
            continue
        require(key in current, "Keep the locked owner and use action revert for " + key)
        entry = current[key]
        require(entry["batch"] == prev["batch"], "Moved owner " + key)
        choice = entry["operator"]
        require(not prev["operator"] or choice, "Missing earlier decision " + key)
        require(not prev["reading"] or entry["reading"], "Missing earlier reading " + key)
        release = prev["operator"].get("action") in ("hold", "revert")
        changed = prev["mesh"] and entry["mesh"] != prev["mesh"]
        if (release or changed) and choice.get("action") not in ("hold", "revert"):
            require(key in replace, "Confirm replacement or release with --replace " + key)
    return dict(added=sorted(current.keys() - before.keys()),
                removed=sorted(before.keys() - current.keys()),
                revised=sorted(k for k in before.keys() & current.keys() if before[k] != current[k]))


def remaining(folder, owners, prior):
    """Re-cut changed batches from the original owner arrays, never a previous residual."""
    cuts = {}
    for key in sorted(owners):
        cuts.setdefault(owners[key], []).append(key)
    same = {k: prior[k] for k in cuts if k in prior and prior[k]["removed"] == cuts[k]}
    changed = {k: v for k, v in owners.items() if v not in same}
    plans, buffers = residual.prepare(dict(sorted(changed.items()))) if changed else ({}, {})
    for label in plans:
        write(folder / (label + ".bin"), buffers[label[-4:]])
    plans.update(same)
    plans = {label: plans[label] for label in sorted(cuts)}
    write(folder / "plans.json", plans)
    return ["residual/" + label + ".bin" for label in same]


def publish(out, stage, old, receipt):
    """Only replace known exports after all checks. Equal files retain their mtimes."""
    files = receipt["files"]
    for p in stage.rglob("*"):
        if p.is_file():
            name = p.relative_to(stage).as_posix()
            target = out / name
            require(target.resolve() == target and (name in old["files"] or not target.exists()),
                    "Untracked file in transfer " + name)
            files[name] = digest(p)
    retired = old["files"].keys() - files.keys()
    require(all(re.fullmatch(r"(geometry|residual)/[A-Za-z0-9_]+\.bin", n) for n in retired),
            "Unexpected stale files")
    require(previous(out) == old, "Export changed during build")
    for name in sorted(files):
        if files[name] != old["files"].get(name):
            target = out / name
            target.parent.mkdir(exist_ok=True, parents=True)
            (stage / name).replace(target)
    for name in retired:
        (out / name).unlink()
    receipt["files"] = dict(sorted(files.items()))
    receipt["seal"] = fit.signature(receipt)
    write(out / "receipt.json", receipt)


def run(names, root, out, drop=(), replace=()):
    root, out = root.resolve(), out.resolve()
    require(out.is_relative_to(HOME.resolve()) and out != HOME.resolve()
            and not out.is_relative_to(root), f"Use a dedicated {inventory.PROFILE} output folder")
    old = previous(out)
    require(names or drop, "Supply batch names or --drop to retire the last batch")
    pins = sources(root, names)
    version = versions()
    if (old["sources"] == pins and old.get("version") == version
            and old["batches"] == sorted(names) and not drop):
        print("Verified unchanged transfer", len(old["sites"]), "sites")
        return old
    rows, readings, decisions = inputs(root, names)
    cache = out / "cache"
    sites, surveyed = fit.surveys(rows, cache, version["survey"])
    records, report, results, outcomes, rebuilt = fit.build(
        rows, sites, readings, decisions, cache, version["rules"])
    state = {}
    for row in rows:
        key, ref = row["id"], row["ref"]
        state[key] = dict(batch=ref.rsplit("_", 1)[0], ref=ref,
                          reading=fit.signature(readings[key]) if key in readings else None,
                          operator=decisions.get(key, {}), outcome=outcomes[ref],
                          mesh=results[ref][1]["sha"] if ref in results else None)
    delta = changes(old, names, state, drop, replace)
    counts = dict(Counter(v["stage"] for v in outcomes.values()))
    out.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=out) as work:
        stage = Path(work)
        write(stage / "block.json", dict(batches=sorted(names), sites=rows))
        describe.write(stage / "sites.json", sites, compact=True)
        write(stage / "descriptions.json", records)
        write(stage / "report.json", report)
        write(stage / "run.json", dict(version=version, sources=pins, counts=counts))
        geo = stage / "geometry"
        geometry.store_exports({n: digest(stage / n) for n in AGGREGATES}, results, outcomes, geo)
        owners = residual.checked_owners(batch.load(geo / "manifest.json"), outcomes,
                   rows, sites, records, residual.evidence(), owners_for=fit.wings.ownership, folder=geo)
        prior = (batch.load(out / "residual/plans.json") if old.get("version") == version else {})
        same = remaining(stage / "residual", owners, prior)
        receipt = dict(batches=sorted(names), version=version, sources=pins, sites=state,
                       files={n: old["files"][n] for n in same}, changes=delta)
        require(pins == sources(root, names) and version == versions(), "Inputs changed during build")
        publish(out, stage, old, receipt)
    print(counts, "surveyed", surveyed, "rebuilt", rebuilt, "changes", delta)
    return receipt


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("names", nargs="*", help="All active batches")
    parser.add_argument("--inventory", type=Path, default=HOME / "inventory")
    parser.add_argument("--out", type=Path, default=HOME / "live")
    parser.add_argument("--drop", action="append", default=[], metavar="BATCH")
    parser.add_argument("--replace", action="append", default=[], metavar="VGIN:ID")
    args = parser.parse_args()
    run(args.names, args.inventory, args.out, args.drop, args.replace)
