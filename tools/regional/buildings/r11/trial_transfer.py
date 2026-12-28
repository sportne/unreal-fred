"""Transfer the verified R11E selection to the isolated near-only trial.

Run python -B tools/regional/buildings/r11/trial_transfer.py after trial.py
verify --batch Saved/regional-rollout/R11/E/selected. Requires the local
R3a owner index, original Regional02 buffers and R9 kit. Never edits assets.
"""

import argparse
import json
import sys
from collections import Counter, defaultdict
from hashlib import sha256

from batch import SINGLETON, STUDIES, exclusion, load, np
from inventory import INVENTORY, INVENTORY_SHA, ROLLOUT, ROOT, read, require

sys.path.append(str(ROOT / "tools/phase4b/residential"))
from finishes import materials

OUT = STUDIES / "E"
WORK = ROLLOUT / "R3a/work"
EXPORT = ROOT / "Saved/phase4b/procedural/ue02/export"
STOCK_SHA = "9d51e43898055d6ad4041496197c4e7ed567be5d389b82d845c8e597a3c39ea6"
PREPARED_SHA = "f453f586006be1ad9315a999818380ea8f604989bdf34fcebbd5eb26559fa1e4"
SOURCES = (
    (
        "E/fitted",
        "E/cohort.json",
        "b37b730faa6f36853300108a2465f1753a1b4fdb5525e1ba8c69e486a4dc9873",
    ),
    (
        "D/final",
        "D/inventory/ids.json",
        "073240c99da4d0b72086db38f5a2ce3617297b482af379d92135405781b844d0",
    ),
)


def pinned(path, expected):
    return read(path, {path: expected})


def digest(raw):
    return sha256(raw).hexdigest()


def receipt(selected):
    require(not (selected / "blocked.json").exists(), "Blocked Blender selection")
    names = (
        "Automatic.blend",
        "inputs.json",
        "results.json",
        "placements.json",
        "checks.json",
    )
    files = [selected / f for f in names] + list((selected / "finishes").glob("*.png"))
    actual = {p.relative_to(selected).as_posix(): digest(p.read_bytes()) for p in files}
    require(
        actual == load(selected / "verified.json"),
        "Changed or unverified Blender selection",
    )
    return actual


def by_site(placements):
    sites = defaultdict(list)
    seen = set()
    for obj in placements:
        key, site = obj["id"], obj["site"]
        require(
            key.startswith(site + "/") and key not in seen,
            f"Invalid placement owner {key}",
        )
        seen.add(key)
        sites[site].append(obj)
    return sites


def checked_sources(inputs, results, placed):
    """Require each whole assembly to match one eligible revised draft."""
    inventory = pinned(INVENTORY, INVENTORY_SHA)
    queue = load(STUDIES / "queue/private.json")
    owners = {}
    for origin, lock, expected in SOURCES:
        ids = pinned(STUDIES / lock, expected)
        subset = inputs.keys() & set(ids)
        if not subset:
            continue
        folder = STUDIES / origin
        review = load(folder / "review.json")
        require(
            list(review) == ids and not subset.intersection(owners),
            f"Changed owners in {origin}",
        )
        drafts = folder / "revised"
        source = load(drafts / "inputs.json")
        reports = load(drafts / "results.json")
        rows = by_site(load(drafts / "placements.json"))
        for site in subset:
            old, row, plan = inventory[site], review[site], inputs[site]["plan"]
            label = old["batch"]
            require(not exclusion(old) and label != SINGLETON, f"Protected ID {site}")
            require(
                row["id"] == plan["id"] == site
                and row["batch"] == queue[site]["batch"] == label
                and row["center"] == queue[site]["center"] == old["center"]
                and row["source"] == old["source"] == plan["context"]["source"]
                and row["old_reason"] == old["reason"]
                and row["disposition"] == "review"
                and row["integration_hold"] is None,
                f"Held or mismatched draft {site}",
            )
            require(
                inputs[site] == source[site]
                and results[site] == reports[site]
                and placed[site] == rows[site]
                and row["placements"] == len(placed[site])
                and row["triangles"] == reports[site]["checks"]["triangles"],
                f"Changed draft {site}",
            )
            owners[site] = label
    require(
        owners.keys() == inputs.keys(), "Unknown selection outside locked D/E sources"
    )
    return {key: owners[key] for key in inputs}


def checked_kit(selected):
    receipt(selected)
    inputs = load(selected / "inputs.json")
    results = load(selected / "results.json")
    placements = load(selected / "placements.json")
    checks = load(selected / "checks.json")
    sites = by_site(placements)
    require(
        sites and sites.keys() == results.keys() == inputs.keys() == checks.keys(),
        "Missing or extra checked IDs",
    )
    owners = checked_sources(inputs, results, sites)
    stock = pinned(ROLLOUT / "R9/kit/transfer.json", STOCK_SHA)["meshes"]
    meshes = {key: stock[key] for key in sorted({p["mesh"] for p in placements})}
    slots = {key: {t[0] for t in mesh["tri"]} for key, mesh in meshes.items()}
    used = set().union(*slots.values())
    for site, objects in sites.items():
        fit = results[site]
        report = fit["checks"]
        count = Counter(p["mesh"] for p in objects)
        actual = {
            "placements": len(objects),
            "triangles": sum(n * len(meshes[k]["tri"]) for k, n in count.items()),
            "panels": count["wall_unit"] + count["gable"],
            "doors": count["fitted_door"],
            "windows": count["fitted_window"] + count["r9_sash"] + count["r9_display"],
        }
        require(
            fit["stage"] == "visual review"
            and not fit["issues"]
            and not report["issues"]
            and actual == checks[site]
            and actual["doors"] == 1
            and actual["windows"] > 0
            and all(actual[k] == report[k] for k in ("triangles", "doors", "windows"))
            and any(p["solid"] for p in objects),
            f"Failed or stale site checks {site}",
        )
        for p in objects:
            panel = p["mesh"] in ("wall_unit", "gable")
            require(
                type(p["solid"]) is bool
                and p["overrides"].keys() <= slots[p["mesh"]]
                and len(p["loc"]) == len(p["scale"]) == 3
                and min(p["scale"]) > 0
                and ("wall_uv" in p) == panel
                and len(p.get("wall_uv", [])) == (4 if panel else 0),
                f"Invalid placement {p['id']}",
            )
            used.update(p["overrides"].values())
    palette = materials(selected / "finishes")
    colors = {key: palette[key] for key in sorted(used)}
    for m in colors.values():
        for attr in ("texture", "normal"):
            if attr in m:
                require((ROOT / m[attr]).is_file(), f"Missing finish {m[attr]}")
    return {
        "materials": colors,
        "meshes": meshes,
        "scenes": [{"id": "block_D", "placements": placements}],
    }, owners


def filter_triangles(raw, keep):
    """Regional02 stores three contiguous streams. Copy untouched bytes in source order."""
    n = len(keep)
    require(64 * n == len(raw) and keep.any(), "Invalid or empty residual near mesh")
    return b"".join(
        np.frombuffer(raw, dtype=f"V{width}", offset=n * offset, count=n)[
            keep
        ].tobytes()
        for offset, width in ((0, 36), (36, 24), (60, 4))
    )


def validate_owners(names, batch, index):
    """Compare the entire owner array to independently pinned per-ID spans."""
    label = batch["name"]
    require(names.shape == (batch["count"],), f"Owner count mismatch {label}")
    spans = []
    for key in batch["ids"]:
        record = index[key]
        require(record["batch"] == label and record["near"], f"Incorrect owner {key}")
        spans.extend((a, b, key) for a, b in record["near"])
    cursor = 0
    for a, b, key in sorted(spans):
        require(
            a == cursor < b <= len(names) and (names[a:b] == key).all(),
            f"Bad owner span {key}",
        )
        cursor = b
    require(cursor == len(names), f"Missing triangle owners {label}")


def residual(batch, cut, original, index, previous):
    label = batch["name"]
    number = label[-4:]
    folder = WORK / number
    require(all(v == original[k] for k, v in batch.items()), f"Changed source {label}")
    with np.load(folder / "owners.npz", allow_pickle=False) as data:
        names = data["near"]
    validate_owners(names, batch, index)
    raw = (EXPORT / batch["file"]).read_bytes()
    require(digest(raw) == original["digest"], f"Changed source buffer {label}")
    asset = "/Game/World/Regional/Source/Meshes/" + label
    if previous:
        mask = ~np.isin(names, previous["removed"])
        require(
            previous["near_sha"] == original["digest"]
            and previous["ids"] == batch["ids"]
            and previous["materials"] == batch["materials"]
            and previous["pivot"] == batch["pivot"]
            and mask.astype("B").tobytes() == (folder / "beforeNear.mask").read_bytes(),
            f"Changed R3a mask {label}",
        )
        saved = (folder / "neighbor.bin").read_bytes()
        require(
            digest(saved) == previous["new_near_sha"]
            and saved == filter_triangles(raw, mask),
            f"Changed R3a buffer {label}",
        )
        names, raw = names[mask], saved
        asset = "/Game/R3a/SM_Neighbors_" + number
    keep = ~np.isin(names, cut)
    require(set(names[~keep]) == set(cut), f"Missing cut owners {label}")
    output = filter_triangles(raw, keep)
    plan = {
        "pivot": batch["pivot"],
        "removed": cut,
        "near_sha": digest(raw),
        "new_near_sha": digest(output),
        "near_before": len(names),
        "near_after": int(keep.sum()),
        "near_asset": asset,
        "materials": batch["materials"],
    }
    return plan, output


def prepare(owners):
    pins = load(ROOT / "Art/World/R3a/evidence.json")["pins"]
    index = read("Saved/regional-rollout/R3a/index.json", pins)
    original = read("tools/phase4b/streaming/source/batches.json", pins)["rows"]
    previous = pinned(WORK / "prepared.json", PREPARED_SHA)
    installed = [s for p in previous.values() for s in p["removed"]]
    require(
        len(installed) == 240
        and set(installed) == load(ROOT / "Art/World/R3a/recipes.json").keys()
        and not set(installed).intersection(owners),
        "Changed or double-owned R3a installations",
    )
    batches = load(EXPORT / "manifest.json")["batches"]
    membership = Counter(k for b in batches for k in b["ids"])
    cuts = defaultdict(list)
    for site, label in owners.items():
        require(
            membership[site] == 1 and index[site]["batch"] == label,
            f"Ambiguous owner {site}",
        )
        cuts[label].append(site)
    plans, buffers = {}, {}
    for label, cut in sorted(cuts.items()):
        no = label[-4:]
        batch = batches[int(no)]
        require(batch["name"] == label, f"Changed batch {label}")
        plans[label], buffers[no] = residual(
            batch, cut, original[label], index, previous.get(label)
        )
    return plans, buffers


def write(path, data):
    with path.open("xb") as stream:
        stream.write(
            data
            if isinstance(data, bytes)
            else json.dumps(data, allow_nan=False).encode()
        )


def transfer():
    selected, kit, sites = OUT / "selected", OUT / "kit", OUT / "sites/full"
    require(not kit.exists() and not sites.exists(), "Preserve existing trial transfer")
    verified = load(selected / "verified.json")
    data, owners = checked_kit(selected)
    plans, buffers = prepare(owners)
    require(receipt(selected) == verified, "Selection changed during transfer")
    kit.mkdir()
    sites.mkdir(parents=True)
    for number, raw in buffers.items():
        (sites / number).mkdir()
        write(sites / number / "neighbor.bin", raw)
    write(kit / "transfer.json", data)
    write(sites / "prepared.json", plans)
    removed = sum(p["near_before"] - p["near_after"] for p in plans.values())
    print(
        f"{len(owners)} sites, {len(plans)} batches, {removed} old near triangles removed"
    )


if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__).parse_args()
    transfer()
