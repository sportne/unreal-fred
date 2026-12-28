"""Paired local design study. Only review files below Saved/ are written.

Run from the project root. 'prepare' and 'freeze' precede 'test'. Use
'develop' to compare earlier detailed studies with their R11 counterparts.
"""

import argparse
from copy import deepcopy
from time import perf_counter

from sites import (
    HERE, OUT, ROOT, ROLLOUT, X, batch_fit, digest, exp, load, local_tiles,
    prescreen, require, save,
)
from facade_parts import adapt, _paint
from shape_porch import add_porch
from finishes import COL, TILE
from inspect_fit import inspect_fit, stock

SELECT = OUT / "selection/selection.json"
LOCK = OUT / "frozen.json"
CUES = OUT / "cues.json"
LIBRARY = ["sites.py", "pilot.py", "sample.py", "render.py", "houses.py", "shops.py",
           "house_examples.py", "shop_examples.py"]


def prepare():
    selection = load(SELECT)
    ids = sum(selection["order"].values(), [])
    log, fits = prescreen(ids)
    save(OUT / "screen.json", log)
    save(OUT / "fits.json", fits)


def eligible(exclusions):
    """Never advance on a soft architectural miss or a declined treatment."""
    s, log = load(SELECT), load(OUT / "screen.json")
    accepted, ledger = {}, {}
    for name, keys in s["order"].items():
        n = 0
        for k in keys:
            if log[k] != "available":
                ledger[k] = "R11 hold · " + log[k]
            elif k in exclusions:
                note = exclusions[k]
                require(note["reason"] in ("prior study", "unsuitable") and note["source"],
                        "Unsupported substitution for " + k)
                ledger[k] = note
            else:
                accepted[k] = name
                ledger[k] = "selected"
                n += 1
            if n == s["quota_per_group"]:
                break
        require(n == s["quota_per_group"], "Insufficient eligible " + name)
    require(set(exclusions) <= set(ledger) - set(accepted), "Unexpected exclusion")
    return accepted, ledger


def fingerprint():
    return {f.relative_to(ROOT).as_posix(): digest(f) for f in (
        SELECT, OUT / "observations.json", OUT / "screen.json", OUT / "fits.json", CUES,
        *(HERE / name for name in LIBRARY),
        *sorted((HERE.parent / "r11").glob("*.py")),
        *(ROOT / "tools/phase4b/residential" / name for name in
          ("layout.py","blender.py","parts.py","finishes.py")),
        HERE.parent / "r9/parts9.py", ROLLOUT / "R9/kit/transfer.json",
    )}


def palette(rows):
    # Validate the actual slots, including overrides unused elsewhere in the kit.
    meshes = load(ROLLOUT / "R9/kit/transfer.json")["meshes"]
    valid = set(COL) | {"d_" + n for n in TILE if n != "slate"}
    for p in rows:
        slots = {t[0] for t in meshes[p["mesh"]]["tri"]}
        require(p["overrides"].keys() <= slots and set(p["overrides"].values()) <= valid,
                "Bad material override " + p["id"])


def stats(rows, key):
    require(rows and all(p["site"] == key and p["id"].startswith(key + "/") for p in rows)
            and len({p["id"] for p in rows}) == len(rows), "Ownership error " + key)
    require(all(min(p["scale"]) > 0 for p in rows), "Invalid scale")
    palette(rows)
    return {"triangles": sum(len(stock()[p["mesh"]]) for p in rows),
            "parts": len(rows), "types": len({p["mesh"] for p in rows})}


def contacts(report):
    """Include the individual window, even if the category already existed."""
    return {f"{opening} to {item}" for opening, blockers in report["distant_hits"].items()
            for item in blockers} | {f"{k} faces neighbor" for k in report["facing_neighbors"]}


def front_rows(record, raw, cue, kind):
    """The control gets the same finish, use and grouping cues where R11 supports them."""
    choice = {"type": kind}
    if cue.get("wall") in TILE and cue.get("wall") != "slate":
        choice["finish"] = cue["wall"]
    if kind == "house" and cue.get("group") in (2, 3) and not cue.get("group_side"):
        choice["group"] = cue["group"]
    if kind == "shop" and cue.get("bays") == 2 and raw["entry"]["levels"] == 2:
        choice["upper_count"] = 2
    original = raw["placements"]
    control, info = adapt(record, raw, original, choice)
    if "upper_count" in choice and info["fallback"]:
        del choice["upper_count"]
        control, info = adapt(record, raw, original, choice)
    # Share the color even when the older frontage rule declined a display.
    painted = adapt(record, raw, original, dict(choice, type="unknown"))[0]
    # Re-cut panels inherit their parent's texture transform when the color
    # stays the same. Restore world scale, as the normal Blender refresh does.
    control = [_paint(p,p["overrides"]["cream"][2:]) if p["mesh"] in ("wall_unit","gable")
               else p for p in control]
    seed = dict(raw, placements=painted,
                entry=dict(raw["entry"], finish=choice.get("finish", raw["entry"]["finish"])))
    # Give the control the earlier flexible R11 porch and canopy routines, too.
    # Avoid putting a full-width porch where only a doorway hood is observed.
    if kind == "house" and cue.get("porch") and cue.get("span") not in ("hood","partial"):
        control, _, info["porch"] = add_porch(record, seed, control,
            dict(porch=True, flexible_posts=True, railing=cue.get("railing", False)))
    if kind == "shop" and cue.get("awning") and info["displays"]:
        control, _, info["canopy"] = add_porch(record, seed, control, {"canopy": True})
    return control, seed, info


def pair(rec, raw, kind, cue, info, *, host=None, detail=None):
    import houses
    import shop_examples
    key = rec["plan"]["id"]
    require(key == info["id"], "Mismatched example")
    start = perf_counter()
    if host is None:
        control, seed, old = front_rows(rec, raw, cue, kind)
    else:
        control, seed, old = host, raw, {"fallback": []}
    elapsed = perf_counter() - start
    before = deepcopy(seed)
    start = perf_counter()
    if kind == "shop":
        import shops
        rows, notes = shops.apply(rec, seed, cue)
    elif kind == "house":
        rows, notes = houses.apply(rec, seed, cue)
    else:
        # Off-type or uncertain leads remain visible in the test denominator.
        rows, notes = control, {"applied": [], "declined": {"use": "no reliable building family"}}
    runtime = perf_counter() - start
    require(before == seed, "Modified input " + key)
    surface = shop_examples.flat if host is not None else exp.grade
    near = exp.shape(rec["neighbors"])
    check = inspect_fit(rows, near, surface)
    fallback = None
    if check["issues"] or not notes.get("applied"):
        fallback = ", ".join(check["issues"]) or notes.get("reason") or "no shared change"
        rows = control
    elif rows == control:
        fallback = "already supplied by the control"
    baseline = inspect_fit(control, near, surface)
    require(not baseline["issues"], "Invalid control " + key)
    data = dict(info, kind=kind, cues=cue, plan=rec["plan"],
                old=control, new=rows, stats={"old": stats(control, key), "new": stats(rows, key)},
                audit={"control":old, "control_checks":baseline, "pilot":notes,
                       "candidate_checks":check, "kept_control":fallback, "changed":rows != control,
                       "new_contacts":sorted(contacts(check)-contacts(baseline)) if not fallback else []},
                timing={"control_s": elapsed, "transfer_s": runtime})
    if detail is not None:
        data["detail"] = detail
    return data


def development(family):
    import house_examples
    import shop_examples
    if family in ("house", "all"):
        for ex in house_examples.examples():
            k = ex["id"]
            rec = load(X / ex["inputs"] / "inputs.json")[k]
            detail = [p for p in load(X / ex["detailed"] / "placements.json") if p["site"] == k]
            result = batch_fit.fit(rec)
            yield pair(rec, result, "house", ex["cues"], ex, detail=detail)
    if family in ("shop", "all"):
        for ex in shop_examples.examples():
            rec, result, host = [ex.pop(k) for k in ("record","result","cheap")]
            yield pair(rec, result, "shop", ex["cues"], ex, host=host,
                       detail={"tri":shop_examples.detailed(ex["id"])})


def check_lock():
    import house_examples
    import shop_examples
    training = {eg["id"] for eg in house_examples.examples() + shop_examples.examples()}
    cues = load(CUES)
    require(cues["observations_sha256"] == digest(OUT / "observations.json"),
            "Original evidence changed")
    selected, log = eligible(cues.get("exclusions", {}))
    require(set(selected) == cues["sites"].keys() and not training.intersection(selected),
            "Selection and observations differ or overlap development")
    require(digest(SELECT) == load(OUT/"selection/sources.json")["selection_sha256"],
            "Screening order changed")
    return dict(digests=fingerprint(), selected=selected, ledger=log, examples=sorted(training))


def test():
    lock = load(LOCK)
    require(check_lock() == lock, "Lock or building rules changed, keep the first results")
    selected = lock["selected"]
    data = load(OUT / "fits.json")
    cues = load(CUES)["sites"]
    s = load(SELECT)["sites"]
    with local_tiles({k:data[k]["record"] for k in selected}):
        for k, group in selected.items():
            d, ev = data[k], cues[k]
            require(ev["kind"] in {"house","shop","unknown"}, "Invalid use")
            meta = dict(id=k, name=s[k]["address_hints"][0], group=group,
                        source=ev["source"], notes=ev["notes"])
            yield pair(d["record"],d["result"],ev["kind"],ev["cues"],meta)


def run():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["prepare", "develop", "freeze", "test"])
    parser.add_argument("--family", choices=["house", "shop", "all"], default="all")
    a = parser.parse_args()
    if a.action == "prepare":
        require(not LOCK.exists(), "Intake already frozen")
        return prepare()
    if a.action == "freeze":
        require(not LOCK.exists(), "Already frozen")
        save(LOCK, check_lock())
        return
    cases = development(a.family) if a.action == "develop" else test()
    for item in cases:
        key = item["id"].split(":")[-1]
        path = OUT / a.action / (key + ".json")
        if path.exists() and a.action == "test":
            prev = load(path)
            require({k:v for k,v in prev.items() if k!="timing"} ==
                    loadable({k:v for k,v in item.items() if k!="timing"}), "Different replay " + key)
        else:
            save(path, item)
        print(key, item["stats"]["old"]["triangles"],item["stats"]["new"]["triangles"],
              item["audit"]["kept_control"] or item["audit"]["pilot"].get("applied"))


def loadable(item):
    import json
    return json.loads(json.dumps(item, allow_nan=False))


if __name__ == "__main__":
    run()
