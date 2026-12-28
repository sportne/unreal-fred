"""Reproduce the R11D pre-research lock. Run this file from the project root.

Use the local inventory.py / batch.py environment and saved inputs. Feed ids.json
to batch.py. Give observers only their tickets.json entries. The other files
contain private clues, prior work or eligibility. A hold is never an exclusion
from the block. Existing outputs must agree byte for byte.
"""

import json
import re
from collections import Counter
from hashlib import sha256
from pathlib import Path

import inventory as inv
from batch import TICKETS, TICKETS_SHA, exclusion
from experiment import np
from inventory import ROLLOUT, ROOT, require, sh

OUT = ROLLOUT / "R11/D/inventory"
SOURCES = "Saved/phase4c/references/inventory/buildings.json"
ROADS = "Saved/roads6/plan/region.json"
R9 = "Saved/regional-rollout/R9/sites/sites.json"
R9_SHA = "ba81bcc402f56e33d2c220d7fb2110cd0dd7d5a5bf18ca11281af696b3d6e95d"
TERRAIN = "Saved/regional-rollout/R3/grade/SM_WP_C2_terrain_block_xyz.npy"
TERRAIN_SHA = "d9b5fefddae0494d15b2754bd607338890efa5005781930298476ba173509405"
# Recorded before any D research or screening by fit. Never reselect after a hold.
IDS_SHA = "073240c99da4d0b72086db38f5a2ce3617297b482af379d92135405781b844d0"
BOUNDARY_SHA = "953a5cdd7905cee12ed626aa6d0b501f6c70ee68d7e53beefcf645329d6cb203"
RULE = (
    "Nearest closed named road block to William and Caroline by local centroid distance, "
    "wholly play-zone sources, 30-50 primary building IDs and 30-50 total VGIN source IDs, "
    ">=15 primary buildings with one NAD address clue and 60-320 m2. Source centroids inside "
    "or on centerline ring. Include all small parts and non-candidates."
)
PRIOR = (
    "amelia_observations.json",
    "decisions.json",
    "facade_evidence.json",
    "frontage_sources.md",
    "fresh_evidence.json",
    "holdout_evidence.json",
    "one_shot.json",
    "porch_evidence.json",
    "validation_observations.json",
)


def encode(data, *, sort=True):
    return (json.dumps(data, indent=2, sort_keys=sort, allow_nan=False) + "\n").encode()


def addressed_scale(u):
    """Sampling clue only. A matching area and address do not establish occupancy."""
    return (
        u["kind"] == "building"
        and len(u["addresses"]) == 1
        and 60 <= u["area_m2"] <= 320
    )


def select_block(links, units):
    """Only the complete reference inventory and road geometry enter the selection."""
    roads = {
        k: sh.LineString(r["xy"])
        for k, r in links.items()
        if r["name"] not in ("", "Unnamed", "Crossover", "Dedicated Left Turn Lane")
    }
    # Storefront hypotheses repeat the source ID. Authored replacements have their
    # own IDs. Check both for overlap below but never count them as new VGIN records.
    sources = [
        u for u in units if u.get("source_feature") and u["kind"] != "storefront"
    ]
    require(
        len({u["source_feature"] for u in sources}) == len(sources),
        "Repeated VGIN source",
    )
    points = sh.STRtree([sh.Point(u["centroid"]) for u in sources])
    origin = sh.Point(0, 0)
    faces = sh.get_parts(sh.polygonize(list(roads.values())))
    ranked = sorted(faces, key=lambda p: (p.centroid.distance(origin), p.bounds))
    for rank, block in enumerate(ranked, 1):
        local = [sources[j] for j in points.query(block, predicate="covers")]
        if not (
            30 <= len(local) <= 50
            and sum(u["kind"] == "building" for u in local) >= 30
            and all(u["zone"] == "play" for u in local)
            and sum(map(addressed_scale, local)) >= 15
        ):
            continue
        require(block.is_valid and not block.interiors, "Check road block topology")
        border = sorted(k for k, line in roads.items() if block.boundary.covers(line))
        require(
            block.boundary.equals(sh.union_all([roads[k] for k in border])),
            "Open border",
        )
        # Canonical clockwise ring from the northernmost vertex, independent of link order.
        ring = list(sh.orient_polygons(block, exterior_cw=True).exterior.coords)[:-1]
        i = max(range(len(ring)), key=lambda j: ring[j][::-1])
        selected = {u["source_feature"]: u for u in local}
        boundary = {
            "rule": RULE,
            "roads": [[k, links[k]["name"]] for k in border],
            "ring_en_m": ring[i:] + ring[: i + 1],
            "ids": sorted(selected),
        }
        return boundary, selected, rank
    raise ValueError("No qualifying road block")


def audit_block(block, units, selected):
    """An independent polygon pass catches straddlers, omitted parts and authored overlaps."""
    sh.prepare(block)
    hits = set()
    for u in units:
        poly = sh.Polygon(u["footprint_local"])
        if not block.intersects(poly):
            continue
        require(
            poly.is_valid and block.contains_properly(poly),
            f"Check street crossing: {u['id']}",
        )
        hits.add(u["id"])
    require(
        hits == {u["id"] for u in selected.values()},
        "Unaccounted source or authored overlap",
    )
    for u in selected.values():
        if u["kind"] == "part":
            require(
                u["parent"].removeprefix("B:") in selected,
                f"Parent outside block: {u['id']}",
            )


def terrain_check(block, selected):
    """Check actual C2 triangles beneath every source, not just the tile bounds."""
    path = ROOT / TERRAIN
    require(sha256(path.read_bytes()).hexdigest() == TERRAIN_SHA, "Changed C2 terrain")
    triangles = sh.polygons(np.load(path)[:, :, :2])
    ground = sh.union_all(triangles[sh.intersects(triangles, block)])
    for k, u in selected.items():
        require(ground.covers(sh.Polygon(u["footprint_local"])), f"Terrain gap: {k}")


def prior_evidence():
    # Search the frozen list of earlier R11 records only. D results never feed the selection.
    return {
        name: set(
            re.findall(r"\b\d{7}\b", Path(__file__).with_name(name).read_text("utf-8"))
        )
        for name in PRIOR
    }


def describe(u, old, plan, ticket, prior, r9):
    k = u["source_feature"]
    hold = exclusion(old)
    if not hold and not ticket:
        hold = "missing R11 ticket"
    if not hold and not plan:
        hold = "missing regional02 plan"
    return {
        "id": k,
        "reference_id": u["id"],
        "kind": u["kind"],
        "source": u["source"],
        "zone": u["zone"],
        "parent": u.get("parent", "").removeprefix("B:") or None,
        "area_m2": u["area_m2"],
        "centroid_en_m": u["centroid"],
        "centroid_lonlat": u["lonlat"],
        "footprint_en_m": u["footprint_local"],
        "address_hints": u["addresses"],
        "street_hint": (u.get("frontage") or {}).get("street"),
        "sampling_clue": addressed_scale(u),
        "regional02_tile": plan["context"]["tile"] if plan else None,
        "r3a": {
            name: old.get(name)
            for name in ("batch", "candidate", "status", "reason", "tier")
        },
        "in_queue": bool(ticket),
        "eligible": hold is None,
        "hold_reason": hold,
        "prior_r9": r9.get(k),
        "prior_r11": [name for name, seen in prior.items() if k[5:] in seen],
    }


def build():
    pins = json.loads((ROOT / "Art/World/R3a/evidence.json").read_bytes())["pins"]
    pins.update({inv.INVENTORY: inv.INVENTORY_SHA, TICKETS: TICKETS_SHA, R9: R9_SHA})
    refs = inv.read(SOURCES, pins)
    links = inv.read(ROADS, pins)["links"]
    boundary, selected, rank = select_block(links, refs["units"])
    ids = boundary["ids"]
    require(sha256(encode(ids)).hexdigest() == IDS_SHA, "Changed D lock")
    require(
        sha256(encode(boundary, sort=False)).hexdigest() == BOUNDARY_SHA,
        "Changed boundary",
    )
    block = sh.Polygon(boundary["ring_en_m"])
    audit_block(block, refs["units"], selected)
    terrain_check(block, selected)

    raw = inv.read(inv.INVENTORY, pins)
    plans = inv.read(inv.BASE + "plan.json", pins)["buildings"]
    plans = inv.index(plans, "id", selected.keys() & raw.keys())
    require(
        all(p["context"]["tile"] == "T_C2" for p in plans.values()),
        "Unexpected plan tile",
    )
    inside = {k for k, row in raw.items() if block.covers(sh.Point(row["center"]))}
    require(inside == plans.keys(), "R3a centre and source block disagree")
    tickets = inv.read(TICKETS, pins)
    prior = prior_evidence()
    r9 = {
        r["id"]: "editable example" if r["sample"] else "temporary density test"
        for r in inv.read(R9, pins)
    }
    records = {
        k: describe(
            selected[k], raw.get(k, {}), plans.get(k), tickets.get(k), prior, r9
        )
        for k in ids
    }
    eligible = [k for k, row in records.items() if row["eligible"]]
    addresses = {
        k: r["address_hints"]
        for k, r in records.items()
        if r["kind"] == "building"
        and r["address_hints"]
        and r["r3a"]["status"] == "fallback"
    }
    streets = inv.street_index(links)
    research = {}
    for k in ids:
        if k in tickets or k in addresses:
            generated = inv.ticket(k, selected[k], plans[k], streets)
            if k in tickets:
                require(generated == tickets[k], f"Queue edge or pin mismatch: {k}")
            if k in addresses or k in eligible:
                research[k] = generated
    require(
        (len(records), len(eligible), len(research)) == (47, 11, 21),
        "Changed D research scope",
    )
    summary = {
        "block_rank": rank,
        "area_m2": round(block.area, 2),
        "distance_m": round(block.centroid.distance(sh.Point(0, 0)), 2),
        "ids_sha256": IDS_SHA,
        "boundary_sha256": BOUNDARY_SHA,
        "source_count": len(ids),
        "kinds": Counter(r["kind"] for r in records.values()),
        "sampling_clues": sum(map(addressed_scale, selected.values())),
        "queue": sum(r["in_queue"] for r in records.values()),
        "eligible": len(eligible),
        "holds": Counter(
            r["hold_reason"] for r in records.values() if not r["eligible"]
        ),
        "research": len(research),
        "address_clues": sum(map(len, addresses.values())),
        "prior_r11_checked": PRIOR,
        "prior_r9": sum(bool(r["prior_r9"]) for r in records.values()),
        "provenance": {
            "inventory": SOURCES,
            "generated": refs["generated"],
            "frame": refs["frame"],
            "footprints": refs["sources"]["footprints"],
            "addresses": refs["sources"]["addresses"],
            "roads": "VGIN 2026 Q3 CC0, retrieved 2026-12-13 via Roads 06",
            "dates": "City footprint files dated 2026-12-12. Retrieval not logged.",
            "terrain": "R3 C2 LOD0 coverage checked under all source polygons",
            "inputs": {
                p: pins[p]
                for p in (
                    SOURCES,
                    ROADS,
                    inv.BASE + "plan.json",
                    inv.INVENTORY,
                    TICKETS,
                    R9,
                )
            }
            | {TERRAIN: TERRAIN_SHA},
        },
        "uncertainty": "Addresses, part links and R3a reasons are clues only. Use ticket pins for identification. "
        "R9 trials give no occupancy evidence. Supplementary research never releases holds.",
    }
    return {
        "ids": ids,
        "boundary": boundary,
        "records": records,
        "summary": summary,
        "eligible_ids": eligible,
        "addresses": addresses,
        "tickets": research,
        "eligible_tickets": {k: research[k] for k in eligible},
        "supplementary_tickets": {
            k: v for k, v in research.items() if k not in eligible
        },
    }


def write(data, out=OUT):
    outputs = {
        out / f"{k}.json": encode(v, sort=k != "boundary") for k, v in data.items()
    }
    for path, payload in outputs.items():
        require(
            not path.exists() or path.read_bytes() == payload,
            f"Refusing to replace {path}",
        )
    out.mkdir(parents=True, exist_ok=True)
    for path, payload in outputs.items():
        if not path.exists():
            with path.open("xb") as stream:
                stream.write(payload)


if __name__ == "__main__":
    result = build()
    write(result)
    print(json.dumps(result["summary"], indent=2))
