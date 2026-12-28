"""Replay the frozen 12. Keep additional source studies separate from that set."""

from argparse import ArgumentParser

import pilot3
from pilot3 import OUT, compare
from sites import (
    BASE,
    INVENTORY,
    INVENTORY_SHA,
    ROOT,
    batch,
    batch_fit,
    digest,
    load,
    local_tiles,
    prescreen,
    read,
    require,
    save,
)

ROLL = OUT.parent
PIN = OUT / "controls.json"


def pin():
    ordered = compare.pinned()
    files = {
        uid: digest(compare.OUT / "test" / (compare.stem(uid) + ".json"))
        for uid in ordered
    }
    return {"ordered_ids": ordered, "files": files}


def existing():
    frozen = load(PIN)
    require(pin() == frozen, "Previous results have drifted")
    intake = load(compare.first.OUT / "fits.json")
    obs = load(compare.first.OUT / "observations.json")
    ids = frozen["ordered_ids"]
    with local_tiles({uid: intake[uid]["record"] for uid in ids}):
        for uid in ids:
            old = load(compare.OUT / "test" / (compare.stem(uid) + ".json"))
            require(
                old["id"] == uid and old["plan"] == intake[uid]["record"]["plan"],
                "Host mismatch",
            )
            yield pilot3.proposal(
                intake[uid], compare.control(uid), obs[uid], old["new"], transfer=True
            )


def source_hosts():
    """Re-use prior street orientations on both sides when the raw fit faces a yard."""
    inventory = read(INVENTORY, {INVENTORY: INVENTORY_SHA})
    plans = {
        r["id"]: r
        for r in read(
            BASE + "plan.json", load(ROOT / "Art/World/R3a/evidence.json")["pins"]
        )["buildings"]
    }
    omit, ids = {}, []
    for item in pilot3.library():
        uid = item["id"]
        why = batch.exclusion(inventory[uid])
        if not pilot3.single(item["cues"]):
            why = "Street passage or more than one entrance"
        if not why and not plans.get(uid, {}).get("footprint"):
            why = "No indexed street wall"
        if why:
            omit[uid] = why
        else:
            ids.append(uid)
    log, all_fits = prescreen(ids)
    omit.update({k: v for k, v in log.items() if k not in all_fits})
    require(not set(all_fits).intersection(load(PIN)["ordered_ids"]), "Source overlap")
    notes = {}
    for group in ("porchretry/before", "split/revised"):
        inputs = load(ROLL / "R11" / group / "inputs.json")
        for uid, site in all_fits.items():
            if (
                site["record"]["plan"]["access"]["mode"] == "yard"
                and uid in inputs
                and inputs[uid]["plan"]["access"]["mode"] == "road"
            ):
                require(inputs[uid]["plan"]["id"] == uid, "Different street record")
                site["record"] = inputs[uid]
                notes[uid] = (
                    "R11 " + group + " street projection, applied to both sides"
                )
    records = {k: v["record"] for k, v in all_fits.items()}
    cases = {}
    with local_tiles(records):
        for item in pilot3.library():
            uid = item["id"]
            if uid not in records:
                continue
            rec = records[uid]
            acc = rec["plan"]["access"]
            if acc["mode"] != "road" or not item["name"].startswith(
                item["name"].split()[0] + " " + acc["road"].rsplit(" ", 1)[0] + " "
            ):
                omit[uid] = "Unresolved street edge"
                continue
            raw = batch_fit.fit(rec)
            if raw["issues"]:
                omit[uid] = ", ".join(raw["issues"])
                continue
            cases[uid] = {
                "record": rec,
                "result": raw,
                "projection": notes.get(uid, "Original street projection"),
            }
    require(
        len(cases) + len(omit) == len(pilot3.library()), "Incomplete site accounting"
    )
    save(
        OUT / "source_hosts.json",
        compare.first.loadable({"ready": cases, "held": omit}),
    )


def source_studies():
    hosts = load(OUT / "source_hosts.json")["ready"]
    with local_tiles({k: v["record"] for k, v in hosts.items()}):
        for ex in pilot3.library():
            uid = ex["id"]
            if uid not in hosts:
                continue
            case = hosts[uid]
            rec, raw = case["record"], case["result"]
            obs = dict(ex["obs"], id=uid)
            # A single paint scheme on both sides to isolate the geometry.
            cues = dict(
                ex["cues"], wall=ex.get("wall", raw["entry"]["finish"]), trim="trim"
            )
            if ex.get("estimates", {}).get("depth_m"):
                cues["porch_depth_m"] = ex["estimates"]["depth_m"]
            version = {
                "id": uid,
                "kind": "house",
                "group": "source",
                "name": ex["name"],
                "notes": obs["note"],
                "source": ex["source"],
                "plan": rec["plan"],
                "cues": cues,
                "new": raw["placements"],
            }
            baseline = compare.compare(rec, raw, version, obs)
            out = pilot3.proposal(case, version, obs, baseline["new"])
            out.update(projection=case["projection"], prior=baseline["audit"])
            yield out


def write(group, samples, verify=False):
    seen = set()
    for data in samples:
        name = compare.stem(data["id"])
        path = OUT / group / (name + ".json")
        require(name not in seen, "Duplicate case")
        seen.add(name)
        if verify:
            require(load(path) == data, "Replay mismatch " + name)
        else:
            save(path, data)
        log = data["audit"]
        model = log.get("frontage", {}).get("porch_form", {})
        axes = log.get("axes", {})
        print(
            data["name"],
            "*" if log["changed"] else "=",
            axes.get("applied", ""),
            axes.get("declined", ""),
            model.get("family", model.get("reason", "")),
            log.get("hold", ""),
            flush=True,
        )
    require(seen == {p.stem for p in (OUT / group).glob("*.json")}, "Stale trial")


if __name__ == "__main__":
    parser = ArgumentParser()
    parser.add_argument("action", choices=("pin", "prepare", "run", "verify"))
    command = parser.parse_args().action
    if command == "pin":
        if not PIN.exists():
            save(PIN, pin())
        require(pin() == load(PIN), "Review baseline has changed")
    elif command == "prepare":
        source_hosts()
    else:
        write("test", existing(), command == "verify")
        write("extra", source_studies(), command == "verify")
