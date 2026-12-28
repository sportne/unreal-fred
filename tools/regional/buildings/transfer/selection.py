"""Verify the fixed M5 sample against the local, pre-trial source records.

Run python -B tools/regional/buildings/transfer/selection.py from the root.
Only the initial --lock may create sample.json. A repeat compares it without
writing. The local audit includes held streets, exclusions and input hashes.
No fit, image observation, model generation or publication takes place here.
"""

import argparse
import json
import re
import sys
from collections import defaultdict
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parent / "r11"))

import inventory
from inventory import BASE, INVENTORY, INVENTORY_SHA, ROLLOUT, ROOT, read, require, sh
from manhattan import sample

OUT = ROLLOUT / "Transfer5/selection"
LOCK = HERE / "sample.json"
HELD = re.compile(
    r"^(?:10\d\d Winchester|5\d\d Sophia|3\d\d Wolfe) Street\b", re.IGNORECASE
)
INDEX = "Saved/regional-rollout/R3a/index.json"
BATCHES = "tools/phase4b/streaming/source/batches.json"
ROADS = "Saved/roads6/plan/region.json"
# Purposeful contrasts, set before the trial. Do not advance a reserve on a poor fit.
ROSTER = (
    (2312556, "Tall Winchester row end with several small associated outlines"),
    (2312535, "Narrow Winchester frontage beside a different group of projections"),
    (2317008, "Sophia row end with an earlier entrance toward Mia"),
    (2316871, "Simple Wolfe outline with an unresolved access classification"),
    (2316941, "Small, lower Sophia frontage"),
    (2316788, "Six-edge Wolfe plan with an exposed side"),
    (2316844, "Irregular Wolfe plan with a unit alias"),
    (2316799, "Minimum Wolfe shell without indexed walls"),
    (2316931, "Small commercial lead on Caroline with a workshop proxy"),
    (2321872, "Broader commercial lead with a previous entrance toward Bunker Hill"),
)


def aliases(addresses):
    """Compare every street number, including alternate streets and unit hints."""
    suffix = {"st": "street", "ave": "avenue", "blvd": "boulevard", "rd": "road"}
    keys = set()
    for address in sample.address_keys(addresses):
        words = address.rstrip(".").split()
        if words:
            words[-1] = suffix.get(words[-1], words[-1])
            keys.add(" ".join(words))
    return keys


def history(tickets, units):
    """Extend the original Manhattan exclusions through all pre-M5 studies."""
    primary = {k: u for k, u in units.items() if u["kind"] == "building"}
    pins = {}
    prior, addresses = sample.exclusions(tickets, primary, pins)
    path = "Saved/regional-rollout/Manhattan/selection/selection.json"
    previous = read(path, {path: sample.LOCK_SHA})
    require(
        all(previous["pins"][p] == digest for p, digest in pins.items()),
        "Original Manhattan screening inputs changed",
    )
    pins[path] = sample.LOCK_SHA
    groups = {
        "R11, image links, installations and approach trials": prior,
        "Manhattan including reserves": set(previous["sites"]),
    }
    # Only the individual evidence files count here. rollout_queue.json is an
    # inventory of the whole priority zone, including unstudied buildings.
    for folder in (
        "catalog",
        "r11",
        "manhattan",
        "manhattan2",
        "manhattan3",
        "vision",
        "storefronts",
        "residential",
        "urban",
    ):
        sources = sorted(
            p
            for p in (HERE.parent / folder).iterdir()
            if p.suffix in (".json", ".py", ".md")
            and p.name != "rollout_queue.json"
            and not p.name.startswith("test")
        )
        require(sources, f"Missing prior study {folder}")
        groups[folder] = set()
        for source in sources:
            data = source.read_bytes().replace(b"\r\n", b"\n")
            pins[source.relative_to(ROOT).as_posix()] = sha256(data).hexdigest()
            groups[folder].update(re.findall(r"VGIN:\d{7}\b", data.decode("utf8")))
    divisions = ROOT / "tools/phase4c/c2_divisions_review.py"
    raw = divisions.read_bytes().replace(b"\r\n", b"\n")
    pins[divisions.relative_to(ROOT).as_posix()] = sha256(raw).hexdigest()
    groups["C2 reviewed and held"] = {
        "VGIN:" + n for n in re.findall(r"\b23\d{5}\b", raw.decode())
    }
    catalog = [
        r
        for f in ("houses", "urban")
        for r in json.loads((HERE.parent / "catalog" / (f + ".json")).read_bytes())
    ]
    require(len(catalog) == 48, "Development set changed")
    groups["catalog"].update(r["id"].removeprefix("B:") for r in catalog)
    addresses.update(aliases(r["address"] for r in catalog))
    groups["associated outlines"] = {
        f"VGIN:{n}" for n in (2317153, 2321588, 2317225, 2317232, 2317270, 2317275)
    }
    require(
        {"VGIN:2312508", "VGIN:2316883"} <= set.union(*groups.values()),
        "Missing prior Winchester or Wolfe studies",
    )
    return groups, aliases(addresses), pins


def families(units):
    """Keep parents, ancillary footprints and unit aliases in one exclusion group."""
    owner, members = {}, defaultdict(set)
    for key in units:
        root = key
        seen = set()
        while units[root].get("parent"):
            require(root not in seen, f"Family cycle {root}")
            seen.add(root)
            root = units[root]["parent"].removeprefix("B:")
        owner[key] = root
        members[root].add(key)
    return owner, members


def outlines(unit, plan):
    """Test the reference ring and the simplified walls independently."""
    mapped = sh.Polygon(unit["footprint_local"])
    if not mapped.is_valid:
        mapped = sh.make_valid(mapped)
    if plan.get("footprint"):
        fitted = sh.Polygon(plan["footprint"])
    elif plan.get("seed_triangles"):
        # Preserve any concavity when the earlier model has no ordered edges.
        faces = [sh.Polygon([p[:2] for p in tri]) for tri in plan["seed_triangles"]]
        fitted = sh.union_all([f for f in faces if f.area > 0])
    else:
        fitted = mapped
    return mapped, fitted


def overlap(keys, shapes, blocked):
    """Positive area only, in like-for-like representations. A party edge is allowed."""
    hits = []
    for version, (ids, tree) in enumerate(blocked):
        for key in sorted(keys):
            polygon = shapes[key][version]
            for i in sorted(tree.query(polygon)):
                area = polygon.intersection(tree.geometries[i]).area
                if area > 0:
                    hits.append(
                        {
                            "id": key,
                            "other": ids[i],
                            "area_m2": area,
                            "layer": ("inventory", "regional02")[version],
                        }
                    )
    return hits


def spatial_index(keys, shapes):
    ids = sorted(keys & shapes.keys())
    return [(ids, sh.STRtree([shapes[k][i] for k in ids])) for i in (0, 1)]


def earlier(key, row, plan, stats, index, batches):
    """Verify the previous body by stable owner, near triangle spans and export digest."""
    batch = row["batch"]
    source = batches[batch]
    body = ROOT / "Saved/phase4b/procedural/ue02/export" / source["file"]
    raw = body.read_bytes()
    require(
        sha256(raw).hexdigest() == source["digest"]
        and len(raw) == source["triangles"] * 64,
        f"Regional export changed {batch}",
    )
    spans = index[key]["near"]
    require(
        index[key]["batch"] == batch
        and key in source["ids"]
        and stats["object"] == key
        and spans
        and all(0 <= a < b <= source["triangles"] for a, b in spans)
        and sum(b - a for a, b in spans) == stats["triangles"],
        f"Missing earlier body {key}",
    )
    return {
        "batch": batch,
        "tier": stats["tier"],
        "style": plan.get("style"),
        "road": (plan.get("access") or {}).get("road"),
        "triangles": stats["triangles"],
        "windows": stats["windows"],
        "doors": stats["doors"],
    }


def screen(units, plans, rows, groups, addresses, targets, extra=()):
    owner, members = families(units)
    names = {
        k: aliases(a for i in family for a in units[i].get("addresses", ()))
        for k, family in members.items()
    }
    previous = defaultdict(set)
    for group, keys in groups.items():
        for key in keys:
            if key in owner:
                previous[owner[key]].add(group)
    # Follow aliases across multi-address buildings before testing the candidates.
    prior_names = set(addresses)
    for root in previous:
        prior_names.update(names[root])
    while True:
        linked = {
            k for k, ns in names.items() if k not in previous and ns & prior_names
        }
        if not linked:
            break
        for root in linked:
            previous[root].add("shared address")
            prior_names.update(names[root])
    blocked = {key for root in previous for key in members[root]}
    held = {
        k
        for k, u in units.items()
        if u["kind"] == "building" and any(HELD.match(a) for a in u["addresses"])
    }
    pool = held | targets | set(extra)
    scope = blocked | {key for root in pool for key in members[root]}
    shapes = {k: outlines(units[k], plans.get(k, {})) for k in scope}
    prior_index = spatial_index(blocked, shapes)
    report = {}
    for key in sorted(pool):
        family = members[key]
        conflicts = sorted(previous.get(key, ()))
        row = rows[key]
        if (
            row["zone"] != "playable"
            or row["status"] != "fallback"
            or row["reason"] in sample.batch.RESERVED
            or row["batch"] in sample.batch.PROTECTED_BATCHES
        ):
            conflicts.append("outside the playable fallback set")
        if not conflicts:
            hits = overlap(family, shapes, prior_index)
            if hits:
                conflicts.append("prior footprint")
        else:
            hits = []
        report[key] = {
            "addresses": units[key]["addresses"],
            "auxiliary_ids": sorted(family - {key}),
            "held_street": key in held,
            "selected": key in targets,
            "exclusions": conflicts,
            "overlaps": hits,
        }
    seen, seen_names = set(), set()
    for key in sorted(targets):
        require(
            owner[key] == key and units[key]["kind"] == "building",
            f"Not a primary host {key}",
        )
        require(
            not report[key]["exclusions"],
            f"Prior use or protected site {key}: {report[key]}",
        )
        require(
            names[key]
            and not seen_names.intersection(names[key])
            and not seen.intersection(members[key]),
            f"Repeated address or family {key}",
        )
        require(
            not overlap(members[key], shapes, spatial_index(seen, shapes)),
            f"Overlap within sample {key}",
        )
        seen.update(members[key])
        seen_names.update(names[key])
    return report, len(held), len(blocked)


def verify():
    pins = json.loads((ROOT / "Art/World/R3a/evidence.json").read_bytes())["pins"]
    pins.update(
        {INVENTORY: INVENTORY_SHA, sample.batch.TICKETS: sample.batch.TICKETS_SHA}
    )
    refs = read(sample.REFS, pins)
    units = {u["id"].removeprefix("B:"): u for u in refs["units"]}
    rows = read(INVENTORY, pins)
    plans = {p["id"]: p for p in read(BASE + "plan.json", pins)["buildings"]}
    stats = read(BASE + "preview/stats.json", pins)["buildings"]
    tickets = read(sample.batch.TICKETS, pins)
    groups, addresses, sources = history(tickets, units)
    targets = {f"VGIN:{n}" for n, _ in ROSTER}
    require(len(targets) == len(ROSTER) == 10, "Repeated or missing sample ID")
    # Also audit the rejected retail lead (an earlier R11 screen).
    report, held, blocked = screen(
        units, plans, rows, groups, addresses, targets, ["VGIN:2321048"]
    )
    require(
        held == 48 and sum(report[k]["held_street"] for k in targets) == 8,
        "Held-street coverage changed",
    )
    index = read(INDEX, pins)
    batches = read(BATCHES, pins)["rows"]
    streets = inventory.street_index(read(ROADS, pins)["links"])
    sites = []
    for i, (n, purpose) in enumerate(ROSTER, 1):
        key = f"VGIN:{n}"
        u, p, row = units[key], plans[key], rows[key]
        require(
            u["source"] == p["context"]["source"] == row["source"] == "vgin_city"
            and u["mass"]["id"] == key
            and row.get("parent", key) == key,
            f"Source identity mismatch {key}",
        )
        ticket = inventory.ticket(key, u, p, streets)
        if key in tickets:
            require(
                ticket["pin_latlon"] == tickets[key]["pin_latlon"], f"Pin changed {key}"
            )
        else:
            require(
                i > 8 and row["reason"] == "workshop proxy" and u["place_names"],
                f"Missing ticket {key}",
            )
        previous = earlier(key, row, p, stats[key], index, batches)
        site = {
            "ref": f"T{i:02d}",
            "id": key,
            "address": u["addresses"][0],
            "pin_latlon": ticket["pin_latlon"],
            "purpose": purpose,
            "auxiliary_ids": report[key]["auxiliary_ids"],
            "earlier": previous,
        }
        if len(u["addresses"]) > 1:
            site["aliases"] = u["addresses"][1:]
        sites.append(site)
    lock = {
        "date_utc": "2026-12-28",
        "scope": "Eight held-street cases and two separate commercial leads, chosen before visual review. "
        "Keep failed fits and uncertain identities in the sample.",
        "screening": "Exclude prior trials, screens, linked imagery, development sites and reviewed divisions. "
        "Compare street and unit aliases, parent groups, mapped parts and positive-area overlaps "
        "in the source inventory and regional02. Verify each earlier body using its owner spans.",
        "evidence": {
            "inventory_sha256": pins[sample.REFS],
            "plan_sha256": pins[BASE + "plan.json"],
            "owners_sha256": pins[INDEX],
            "batches_sha256": pins[BATCHES],
            "prior_selection_sha256": sample.LOCK_SHA,
        },
        "sources": "VGIN 2026 Q4 outlines and Q3 roads (CC0), USGS 3DEP 2022-12-27 (public domain), "
        "US NAD 2026-09-30 via Overture (public domain). Overture Places 2026-11-18 used "
        "only for local screening. Addresses and uses are hints. No imagery used for selection.",
        "sites": sites,
    }
    clean = sum(r["held_street"] and not r["exclusions"] for r in report.values())
    audit = {
        "held_street_hosts": held,
        "clear_held_street_hosts": clean,
        "excluded_family_members": blocked,
        "candidates": report,
        "prior_sources": sources,
        "batches": {
            s["earlier"]["batch"]: batches[s["earlier"]["batch"]]["digest"]
            for s in sites
        },
    }
    return lock, audit


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--lock", action="store_true", help="Create the ten-site lock if absent"
    )
    args = parser.parse_args()
    lock, audit = verify()
    if args.lock and not LOCK.exists():
        with LOCK.open("x", encoding="utf8", newline="\n") as handle:
            json.dump(lock, handle, indent=2, allow_nan=False)
            handle.write("\n")
    require(
        json.loads(LOCK.read_bytes()) == lock,
        "Sample differs from the fixed comparison",
    )
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "audit.json").write_text(
        json.dumps(audit, indent=2, allow_nan=False) + "\n", encoding="utf8"
    )
    print(
        f"Verified {len(lock['sites'])} owners, {audit['held_street_hosts']} held-street hosts"
    )


if __name__ == "__main__":
    main()
