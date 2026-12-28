"""Repeat the fixed Fredericksburg sample. Run 'pin' before authoring the new comparison."""

import argparse
import sys
from copy import deepcopy
from pathlib import Path
from time import perf_counter

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "manhattan"), str(HERE.parent / "r11")]

import pilot as first
from sites import digest, load, local_tiles, require, save

OUT = first.OUT.parent / "Manhattan2"
PIN = OUT / "control.json"
ORIGINAL = "7b17408e887a7162393c9a05b88e79c70ef0a3fe011678b466e785fe9a77ee8d"


def stem(uid):
    return uid.rsplit(":", 1)[-1]


def snapshot():
    require(digest(first.LOCK) == ORIGINAL, "Unexpected first pilot")
    lock = load(first.LOCK)
    require(first.check_lock() == lock, "Pilot 1 inputs have drifted")
    sites = list(lock["selected"])
    require(len(sites) == 12 and len(set(sites)) == 12, "Incomplete sample")
    files = {k: digest(first.OUT / "test" / (stem(k) + ".json")) for k in sites}
    return {"frozen": ORIGINAL, "controls": files, "ordered_ids": sites}


def pinned():
    base = load(PIN)
    require(base == snapshot(), "Different comparison, keep original drafts")
    return base["ordered_ids"]


def control(uid):
    source = load(first.OUT / "test" / (stem(uid) + ".json"))
    require(source["id"] == uid and source["plan"]["id"] == uid, "Wrong control")
    require(
        first.stats(source["new"], uid) == source["stats"]["new"], "Control count drift"
    )
    return source


def audit(record, rows):
    return first.inspect_fit(
        rows, first.exp.shape(record["neighbors"]), first.exp.grade
    )


def summary(rows, site):
    from collections import Counter

    by_mesh = Counter(p["mesh"] for p in rows)
    return dict(**first.stats(rows, site), meshes=dict(sorted(by_mesh.items())))


def finish(record, revised, version, obs):
    """Give revised assemblies the same finishes, observed cover and stock porch decisions."""
    import houses
    import storefronts

    cues, kind = version["cues"], version["kind"]
    stock, seed, _ = first.front_rows(record, revised, cues, kind)
    if kind == "shop":
        rows, info = storefronts.apply(record, seed, cues, obs, seed=0)
        if not info.get("applied"):
            # Preserve the earlier commercial treatment if compatible with a revised shell.
            import shops

            rows, old = shops.apply(record, seed, cues)
            if not old.get("applied"):
                rows = stock
            info["used_original_rule"] = bool(old.get("applied"))
    elif kind == "house":
        rows, info = houses.apply(record, seed, cues)
    else:
        rows, info = stock, {"applied": False, "reason": "No confirmed shopfront"}
    return rows, info


def compare(record, raw, version, obs):
    import roof_forms
    import storeys

    uid = record["plan"]["id"]
    require(
        uid == obs["id"] == version["id"] and obs["identified"],
        "Unmatched observations",
    )
    old = version["new"]
    require(not audit(record, old)["issues"], "Rejected original input")
    keep = deepcopy((record, raw, version, obs))
    start = perf_counter()
    levels, floor_note = storeys.apply(record, raw, obs)
    split = perf_counter()
    body, roof_note = roof_forms.apply(record, levels, obs)
    built = perf_counter()
    rows, frontage = finish(record, body, version, obs)
    end = perf_counter()
    require(keep == (record, raw, version, obs), "Generator mutated input")
    check = audit(record, rows)
    issues = check["issues"]
    require(not issues, f"{uid} geometry {issues}")
    contacts = first.contacts(check) - first.contacts(audit(record, old))
    report = {
        "floors": floor_note,
        "roof": roof_note,
        "frontage": frontage,
        "checks": check,
        "new_contacts": sorted(contacts),
        "changed": rows != old,
        "prior_mass": raw["mass"],
        "proposed_mass": body["mass"],
        "prior_entry": raw["entry"],
        "proposed_entry": body["entry"],
    }
    return {
        "id": uid,
        "name": version["name"],
        "kind": version["kind"],
        "group": version["group"],
        "notes": version["notes"],
        "source": version["source"],
        "plan": version["plan"],
        "old": old,
        "new": rows,
        "stats": {"old": summary(old, uid), "new": summary(rows, uid)},
        "audit": report,
        "timing": {
            "floors": split - start,
            "roof": built - split,
            "front": end - built,
        },
    }


def run(ids, verify=False):
    selected = pinned()
    batch = {k: v for k, v in load(first.OUT / "fits.json").items() if k in selected}
    notes = load(first.OUT / "observations.json")
    require(len(batch) == 12 and set(notes) == set(batch), "Intake drift")
    require(set(ids) <= {stem(k) for k in selected}, "Unknown address")
    with local_tiles({k: d["record"] for k, d in batch.items()}):
        for uid in selected:
            if ids and stem(uid) not in ids:
                continue
            case = batch[uid]
            out = compare(case["record"], case["result"], control(uid), notes[uid])
            path = OUT / "test" / (stem(uid) + ".json")
            if verify:
                prior = load(path)
                prior.pop("timing")
                require(
                    prior
                    == first.loadable({k: v for k, v in out.items() if k != "timing"}),
                    "Different replay " + uid,
                )
            else:
                save(path, first.loadable(out))
            info = out["audit"]
            print(
                stem(uid),
                out["name"],
                *(info[k].get("family") for k in ("floors", "roof", "frontage")),
                out["stats"]["new"]["triangles"] - out["stats"]["old"]["triangles"],
                info["checks"]["warnings"],
                info["new_contacts"],
                flush=True,
            )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("action", choices=["pin", "run", "verify"])
    p.add_argument("ids", nargs="*")
    args = p.parse_args()
    if args.action == "pin":
        if not PIN.exists():
            save(PIN, snapshot())
        print(len(pinned()), "originals checked")
    else:
        run(args.ids, verify=args.action == "verify")
