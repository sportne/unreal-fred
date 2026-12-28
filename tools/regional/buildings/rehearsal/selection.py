"""M9 whole-block draw. Use --lock once before observing sites. Repeats verify only."""

import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from automatic import selection as M8
from transfer import selection as S
from transfer.selection import ROOT, read, require, sh

LOCK = HERE / "block.json"
RULE = (
    "Polygonize noded named roads. Keep complete playable city faces with 30-50 "
    "principals. Exclude protected owners, prior visual studies and M5/M8. "
    "No qualifying face free of all previous experiments. Minimize principals "
    "exposed to earlier density or mechanical trials, counting families and "
    "address aliases. Prefer >=30 addressed, then highest fraction of one-address "
    "55-230 m2 principals with no place tag. Break ties by sorted source IDs. "
    "Keep anonymous and shared sites. Protect separate unnamed unaddressed minor "
    "buildings (<40 m2) as possible accessories. Linked parts belong with their hosts. "
    "No imagery or fits inspected. Screening and unused reserves recorded separately."
)


def accessory(u):
    return u["minor"] and not u["addresses"] and not u["place_names"]


def house(u):
    return len(u["addresses"]) == 1 and 55 <= u["area_m2"] <= 230 and not u["place_names"]


def related(keys, owner, aliases, extra=()):
    """Close families and shared street numbers, including multi-address chains."""
    seen = {owner[i] for i in keys if i in owner}
    names = set(extra)
    while True:
        for k in seen:
            names.update(aliases[k])
        linked = {k for k in aliases if names & aliases[k]} - seen
        if not linked:
            return seen
        seen.update(linked)


def exclusions(units, tickets, rows):
    groups, _, _ = S.history(tickets, units)
    combined = groups.pop("R11, image links, installations and approach trials")
    reserves = groups.pop("Manhattan including reserves")
    m = "Saved/regional-rollout/Manhattan/selection/selection.json"
    groups["Manhattan selected"] = set(read(m, {m: S.sample.LOCK_SHA})["selected"])
    reserves -= groups["Manhattan selected"]
    with (S.ROLLOUT / "R11/F/exceptions.csv").open(encoding="utf-8-sig") as f:
        ledger = list(csv.DictReader(f))
    prior = {
        "R9": {r["id"] for r in ledger if r["prior"] == "R9"},
        "R11E": {r["id"] for r in ledger if r["E"] == "mechanical"},
        "approach": set(json.loads((HERE.parents[1] / "approaches/fresh_ids.json").read_bytes())),
    }
    screens = {
        "Manhattan reserve": reserves,
        "R11E screen": {r["id"] for r in ledger if r["E"] == "screen"},
    }
    # A prior trial can also have an individual image link or reference study.
    # Keep those exclusions even if its first contact was only a bulk trial.
    hard = combined - set.union(*prior.values(), *screens.values())
    crosswalk = (ROOT / "Saved/phase4c/references/crosswalk.csv").read_text("utf-8")
    hard.update(re.findall(r"VGIN:\d+", crosswalk))
    hard.update(r["id"] for r in ledger if r["prior"] not in ("", "R9") or r["D"])
    hard.update({"VGIN:2321048"} | set.union(*groups.values()))
    for path in (S.LOCK, M8.LOCK):
        hard.update(s["id"] for s in json.loads(path.read_bytes())["sites"])
    hard.update(
        k for k, row in rows.items()
        if row["status"] != "fallback" or row["reason"] in S.sample.batch.RESERVED
        or row["batch"] in S.sample.batch.PROTECTED_BATCHES
    )
    owner, families = S.families(units)
    aliases = {
        k: S.aliases(a for i in members for a in units[i]["addresses"])
        for k, members in families.items()
    }
    blocked = related(hard, owner, aliases, {"1707 princess anne street"})
    for group in (prior, screens):
        for k, keys in group.items():
            group[k] = related(keys, owner, aliases)
    return blocked, prior, screens, families


def rank(ids, units, prior):
    n = sum(bool(units[k]["addresses"]) for k in ids)
    houses = sum(house(units[k]) for k in ids)
    return (len(set(ids) & set.union(*prior.values())), n < 30, -houses / len(ids), sorted(ids))


def boundary_sources(block, roads):
    """Include partial links split by noding. An XY crossing need not be a turn."""
    edge = block.boundary
    tube = edge.buffer(1e-5)
    border = sorted(k for k, line in roads.items() if tube.intersection(line).length > 0.01)
    require(border and sh.union_all([roads[k] for k in border]).buffer(1e-5).covers(edge),
            "Open road ring")
    return border


def audit_units(units, entries, accessories, local):
    """Count each VGIN footprint once, even a strip linked to a detached shed."""
    protected = {
        k: units[k]["parent"].removeprefix("B:")
        for k in sorted(local)
        if units[k].get("parent", "").removeprefix("B:") in accessories
    }
    covered = [*accessories, *protected]
    for row in entries:
        covered += [row["id"], *row["auxiliary_ids"]]
    require(len(covered) == len(local) and set(covered) == local, "Missing or repeated unit")
    return protected


def ticket(k, units, families, streets, prior, screens):
    u = units[k]
    poly = sh.Polygon(u["footprint_local"])
    center = sh.maximum_inscribed_circle(poly, tolerance=.05).coords[0]
    lon, lat = [round(c, 8) for c in S.inventory.WGS.transform(*center)]
    pin = S.inventory.WGS.transform(lon, lat, direction="INVERSE")
    require(poly.contains(sh.Point(pin)), "Pin outside " + k)
    addresses = u["addresses"]
    view = M8.view({"pin_en_m": pin}, (addresses or ["? Unknown"])[0], streets)
    return dict(
        id=k, address=addresses[0] if addresses else None, aliases=addresses[1:],
        pin_latlon=[lat, lon], view=view, house_proxy=house(u),
        area_m2=u["area_m2"], prior=[g for g in prior if k in prior[g]],
        screened=[g for g in screens if k in screens[g]],
        auxiliary_ids=sorted(i for i in families[k] if units[i]["kind"] == "part"),
    )


def draw():
    pins = json.loads((ROOT / "Art/World/R3a/evidence.json").read_bytes())["pins"]
    pins.update({S.INVENTORY: S.INVENTORY_SHA, S.sample.batch.TICKETS: S.sample.batch.TICKETS_SHA})
    units = {u["id"].removeprefix("B:"): u for u in read(S.sample.REFS, pins)["units"]}
    links = read(S.ROADS, pins)["links"]
    rows = read(S.INVENTORY, pins)
    blocked, prior, screens, families = exclusions(units, read(S.sample.batch.TICKETS, pins), rows)
    roads = {
        k: sh.LineString(r["xy"]) for k, r in links.items()
        if r["name"] not in ("", "Unnamed", "Crossover", "Dedicated Left Turn Lane")
    }
    noded = sh.node(sh.MultiLineString(list(roads.values())))
    faces = sh.get_parts(sh.polygonize(sh.get_parts(noded)))
    keys = list(units)
    points = sh.STRtree([sh.Point(u["centroid"]) for u in units.values()])
    count = Counter()
    eligible = []
    for block in faces:
        local = {keys[j] for j in points.query(block, predicate="covers")}
        whole = sorted(k for k in local if units[k]["kind"] == "building")
        ids = [k for k in whole if not accessory(units[k])]
        if not 30 <= len(ids) <= 50:
            continue
        count["size"] += 1
        if any(units[k].get("source") != "vgin_city" or units[k]["zone"] != "play"
               for k in local if units[k]["kind"] != "storefront"):
            continue
        count["city_play"] += 1
        if any(rows[k]["zone"] != "playable" for k in local if k in rows):
            continue
        count["regional_play"] += 1
        if blocked & local:
            count["excluded"] += 1
            continue
        if not block.is_valid or block.interiors:
            continue
        if local != {i for k in whole for i in families[k]}:
            continue
        eligible.append((rank(ids, units, prior), block, whole, local))
    require(eligible, "No complete, unprotected residential face in the required range")
    score, block, whole, local = min(eligible, key=lambda row: row[0])
    ids = score[-1]
    sh.prepare(block)
    hits = {k for k, u in units.items() if block.intersects(sh.Polygon(u["footprint_local"]))}
    require(hits == local, "Unaccounted boundary source")
    require(all(block.contains_properly(sh.Polygon(units[k]["footprint_local"])) for k in local),
            "Footprint crosses centerline")
    border = boundary_sources(block, roads)
    streets = S.inventory.street_index({k: links[k] for k in border})
    entries = [ticket(k, units, families, streets, prior, screens) for k in ids]
    ring = list(sh.orient_polygons(block, exterior_cw=True).exterior.coords)[:-1]
    i = max(range(len(ring)), key=lambda j: ring[j][::-1])
    ring = ring[i:] + ring[: i + 1]
    line = sh.LineString(ring)
    entries.sort(key=lambda item: (line.project(sh.Point(units[item["id"]]["centroid"])), item["id"]))
    accessories = sorted(set(whole) - set(ids))
    protected = audit_units(units, entries, accessories, local)
    return dict(
        date_utc="2026-12-28", method=RULE, counts=dict(count),
        sources="VGIN 2026 Q4 footprints and Q3 roads (CC0), US NAD 2026-09-30 via "
                "Overture (public domain). Overture Places 2026-11-18 for local screening only.",
        pins={key: pins[key] for key in (S.sample.REFS, S.ROADS, S.INVENTORY)},
        roads=[[k, links[k]["name"]] for k in border],
        grade_separated_links=[k for k in border if links[k]["reason"] == "grade separation"],
        ring_en_m=[list(p) for p in ring],
        accessories=accessories, accessory_parts=protected, all_units=sorted(local),
        sites=[dict(ref=f"B{n:02d}", **row) for n, row in enumerate(entries, 1)],
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lock", action="store_true")
    chosen = draw()
    if parser.parse_args().lock:
        with LOCK.open("x", encoding="utf8", newline="\n") as f:
            json.dump(chosen, f, indent=2, allow_nan=False)
            f.write("\n")
    require(chosen == json.loads(LOCK.read_bytes()), "M9 selection changed")
    print("Verified", len(chosen["sites"]), "principals and", len(chosen["all_units"]), "units")
