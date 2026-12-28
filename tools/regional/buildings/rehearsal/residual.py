"""Cut only the accepted M9 owners out of the R8i near batches.

Run with desktop Python after geometry.py. All writes are local transfers.
Earlier authored actors, R3a assemblies and distant proxies are preserved.
"""

import json
import re
import sys
from collections import Counter
from functools import cache
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from manhattan.sites import ROOT, ROLLOUT, batch, np, read, require, sh
from rehearsal import describe
from residential.site_evidence import _heights
from r11 import trial_transfer as transfer
from transfer import context
from wolfe import residual as wolfe

WORK = ROLLOUT / "M9"
GEO = WORK / "geometry"
OUT = WORK / "residual"
INPUTS = (HERE / "block.json", WORK / "sites.json", WORK / "descriptions.json",
          WORK / "report.json", WORK / "run.json", describe.OBSERVATIONS)
R1 = "5303046b70dbd0c06de8d064323f1783989e9fdd93115a955b7272bda1f58dc9"
R3A = "6e09fe50667b2ba0bebe136ca6fc10bb322f6d2ae55142b86b5589e0369f07ad"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def write(path, value):
    raw = value if isinstance(value, bytes) else (
        json.dumps(value, indent=2, allow_nan=False) + "\n"
    ).encode("utf8")
    if not path.exists() or path.read_bytes() != raw:
        path.parent.mkdir(parents=True, exist_ok=True)
        temp = path.with_name(path.name + ".tmp")
        temp.write_bytes(raw)
        temp.replace(path)


def inputs():
    describe.verify()
    lock, sites, descriptions, report, run = map(batch.load, INPUTS[:5])
    require(run["autogen"] == describe.FROZEN
            and run["inputs"] == {p.name: describe.digest(p) for p in (INPUTS[0], INPUTS[5])}
            and run["outputs"] == {p.name: describe.digest(p) for p in INPUTS[1:4]},
            "Survey, descriptions or observations differ from the frozen M9 run")
    rows = lock["sites"]
    keys = {r["id"] for r in rows}
    refs = {r["ref"] for r in rows}
    require(len(keys) == len(rows) == len(refs)
            and keys == sites.keys() == descriptions.keys() == report.keys(),
            "Missing or duplicate M9 outcome")
    require(all(re.fullmatch(r"[A-Za-z0-9_-]+", ref) for ref in refs), "Unsafe M9 ref")
    for row in rows:
        site, item = sites[row["id"]], report[row["id"]]
        require(all(site[k] == row[k] == item[k] for k in ("id", "ref", "address")),
                "Moved site identity")
        require(item["hold"] == descriptions[row["id"]].get("hold"), "Lost description hold")
    return rows, sites, descriptions


def _duplicate_addresses(units):
    """Retain exact single-address parent/part pairs without erasing address flags."""
    houses = {u["id"]: u["addresses"] for u in units if u["kind"] == "building"
              and len(u.get("addresses", [])) == 1}
    return {u["source_feature"]: u["addresses"][0] for u in units
            if u["kind"] == "part" and u.get("addresses")
            and u["addresses"] == houses.get(u.get("parent"))
            and u.get("mass", {}).get("provisional") is False}


@cache
def _inventory_links():
    pins = batch.load(ROOT / "Art/World/R3a/evidence.json")["pins"]
    units = read("Saved/phase4c/references/inventory/buildings.json", pins)["units"]
    links = {unit["source_feature"]: ((unit.get("parent") or "").removeprefix("B:"),
                                       bool(unit.get("addresses")))
             for unit in units if unit["kind"] in ("part", "building")}
    return links, _duplicate_addresses(units)


@cache
def evidence():
    return (context._sources()[0],
            transfer.pinned(transfer.INVENTORY, transfer.INVENTORY_SHA), _inventory_links()[0])


def duplicate_porch(site, cues, principals, sources):
    """Only one low, nearly rectangular strip against the observed two-storey front."""
    if (cues.get("porch") != "full" or cues.get("floors") != 2 or cues.get("entry") == "paired"
            or not site.get("address") or site.get("hold")):
        return None
    front = [p for p in site["auxiliary"] + site["neighbors"]
             if p.get("linked") and min(y for _, y in p["footprint"]) < -0.25]
    if len(front) != 1:
        return None
    part, = front
    owner, key = part["id"], site["id"]
    index, _, links = sources
    if (part not in site["auxiliary"] or owner in principals or owner == key
            or part.get("addressed") is not True or part.get("inventory_parent") != key
            or not part.get("has_owner") or not index.get(owner, {}).get("near")
            or links.get(owner) != (key, True)
            or _inventory_links()[1].get(owner) != site["address"]
            or not 2.3 <= (part.get("eave") or 0) <= min(4.0, site["eave"] - 1.0)):
        return None
    shape = sh.Polygon(part["footprint"])
    left, face, right, back = shape.bounds
    width = site["width"]
    if (shape.is_valid and 0 <= left < right <= width and right - left >= 0.75 * width
            and 1.15 <= -face <= 2.6 and abs(back) <= 0.04
            and shape.area >= 0.94 * shape.envelope.area
            and shape.distance(sh.Polygon(site["envelope"])) <= 0.04):
        return part


def matches_porch(record, part):
    """Recheck the actual wall, single entrance and canopy before removing an owner."""
    d = record["decisions"]
    cover = record.get("attachments", {}).get("porch", {})
    doors = [(v, side, row) for v in record.get("volumes", [])
             for side, rows in v["walls"].items() for row in rows if row["use"] == "entry"]
    if (d.get("porch_id") != part["id"] or d.get("porch") != "full"
            or d.get("paths") != ["walk"] or len(doors) != 1 or cover.get("kind") != "canopy"):
        return False
    (room, side, row), = doors
    left, wall, right, _ = room["box"]
    x, y = cover["at"]
    end = x + cover["width"]
    roof = sh.box(x, y - cover["depth"], end, y)
    shape = sh.Polygon(part["footprint"])
    return (room["id"] == "house" and side == "front" and y == wall == 0
            and left <= x < end <= right and len(row["at"]) == 1 and x < row["at"][0] < end
            and roof.intersection(shape).area >= 0.8 * roof.union(shape).area)


def ownership(site, record, principals, sources):
    """A linked strip can have its own batch. An unmodeled stoop has no faces to cut."""
    index, inventory, links = sources
    key = site["id"]
    require(key in principals and site["owner"] == index[key], "Wrong main owner " + key)
    decisions = record["decisions"]
    claimed = decisions.get("porch_id")
    parts = {p["id"]: p for p in site["auxiliary"] + site["neighbors"]}
    owners = [key]
    for part in set(decisions.get("consumed_ids", [])) | ({claimed} if claimed else set()):
        duplicate = links.get(part) == (key, True)
        if duplicate:
            candidate = duplicate_porch(site, record.get("evidence", {}).get("observed", {}),
                                        principals, sources)
            require(candidate and candidate["id"] == part and matches_porch(record, candidate),
                    "Unrelated or independently addressed part " + part)
        require(part in parts and part not in principals and links.get(part) == (key, duplicate),
                "Unrelated or independently addressed part " + part)
        raw = parts[part]
        owned = bool(index.get(part, {}).get("near"))
        require(raw["linked"] and raw["addressed"] is duplicate and raw["inventory_parent"] == key
                and raw["has_owner"] == owned and owned == (part == claimed),
                "Conflicting part ownership " + part)
        if owned:
            owners.append(part)
    result = {}
    for owner in owners:
        row, source = inventory[owner], index[owner]
        label = source["batch"]
        require(source["near"] and row["batch"] == label and row["status"] == "fallback"
                and row["reason"] not in batch.RESERVED and label != batch.SINGLETON
                and label not in batch.PROTECTED_BATCHES, "Protected near owner " + owner)
        result[owner] = label
    return result


def checked_owners(manifest, audit, rows, sites, descriptions, sources, *,
                   owners_for=ownership, folder=GEO):
    require(set(audit) == {r["ref"] for r in rows}, "Missing result in M9 audit")
    require(manifest.keys() == {ref for ref, row in audit.items() if not row.get("hold")},
            "Lost draft or unexpected held site")
    owners = {}
    for row in rows:
        key, ref = row["id"], row["ref"]
        require(audit[ref]["id"] == key, "Mismatched result " + ref)
        if ref not in manifest:
            continue
        site, record = sites[key], descriptions[key]
        require(not site.get("hold") and not record.get("hold"), "Held source " + ref)
        expected = owners_for(site, record, sites, sources)
        baked = manifest[ref]
        require(baked["id"] == key and baked["owners"] == list(expected)
                and baked["batch"] == expected[key] and not owners.keys() & expected.keys(),
                "Conflicting replacement " + ref)
        require(baked["sha"] == digest(folder / (ref + ".bin")), "Changed baked mesh " + ref)
        owners.update(expected)
    return owners


def roof_probes(raw, pivot, retained, index):
    """Pick a broad triangle near each untouched owner's roof in world UE cm."""
    xyz = np.frombuffer(raw, "<f4", len(raw) // 64 * 9).reshape(-1, 3, 3) + pivot
    points = {}
    for key in retained:
        tri = np.concatenate([xyz[a:b] for a, b in index[key]["near"]])
        area = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])[:, 2]
        center = tri.mean(1)
        # Reflection across Y reverses winding. Ignore floors and narrow details.
        high = (area < -800) & (center[:, 2] >= tri[:, :, 2].max() - 230)
        choices = center[high][np.argsort(area[high])[:8]]
        if not len(choices):
            continue
        seen = _heights(tri, choices[:, :2])
        visible = choices[abs(choices[:, 2] - seen) < 0.01]
        if len(visible):
            points[key] = visible[0].tolist()
    return points


def prepare(owners):
    """Use R11's full owner-array guard and independently replay M6's span filter."""
    plans, buffers = transfer.prepare(owners)
    index, records, batches = context._sources()
    sources = {b["name"]: b for b in batches}
    r1 = transfer.pinned(ROLLOUT / "R1/actors.json", R1)
    r3a = transfer.pinned(ROLLOUT / "R3a/verify.json", R3A)["batches"]
    require(Counter(k for p in plans.values() for k in p["removed"]) == Counter(owners.keys()),
            "Owner set changed during batch export")
    for label, plan in plans.items():
        number = label[-4:]
        original = sources[label]
        actor = r1[label]
        prior = r3a.get(number)
        prior_ids = prior["removed"] if prior else []
        slots = actor["materials"]
        check = prior["near_check"] if prior else {
            "mesh": actor["mesh"], "sha": records[label]["digest"], "n": actor["tri"]
        }
        require(plan["pivot"] == actor["pos"] and plan["near_sha"] == check["sha"]
                and plan["near_before"] == check["n"]
                and plan["near_asset"] == check["mesh"].split(".")[0]
                and len(slots) == len(plan["materials"])
                and (not prior or (prior["slots"] == slots and prior["pivot"] == plan["pivot"])),
                "Different prior actor " + label)
        raw = context.urban._checked(context.urban.PHASE2 / original["file"], records[label]["digest"])
        counts = {k: sum(b - a for a, b in index[k]["near"]) for k in plan["removed"]}
        before, after = wolfe.residual(raw, index, original, prior_ids, counts)
        require(sha256(before).hexdigest() == plan["near_sha"] and after == buffers[number]
                and len(after) == 64 * (plan["near_before"] - sum(counts.values())),
                "Retained faces, materials or UVs changed " + label)
        plan.update(near_asset=check["mesh"], slots=slots,
                    actor_package=prior["near"] if prior else None,
                    preserved_assemblies=prior_ids, triangles_by_site=counts,
                    retained=[k for k in original["ids"] if k not in counts and k not in prior_ids])
        plan["roof_probes"] = roof_probes(raw, plan["pivot"], plan["retained"], index)
    return plans, buffers


def main():
    audit = batch.load(GEO / "audit.json")
    require(audit["inputs"] == {p.name: digest(p) for p in INPUTS}, "Re-export changed sources")
    for name in ("manifest.json", "entries.json", "contacts.json"):
        require(audit["files"][name] == digest(GEO / name), "Re-export changed " + name)
    manifest = batch.load(GEO / "manifest.json")
    owners = checked_owners(manifest, audit["outcomes"], *inputs(), evidence())
    plans, buffers = prepare(owners)
    for label, plan in plans.items():
        write(OUT / (label + ".bin"), buffers[label[-4:]])
        print(label, plan["near_before"], "->", plan["near_after"],
              "retained", len(plan["retained"]), "earlier upgrades", len(plan["preserved_assemblies"]))
    write(OUT / "plans.json", plans)


if __name__ == "__main__":
    main()
