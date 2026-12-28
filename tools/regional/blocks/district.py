"""Bound the three street loops and count owners once, independent of their addresses."""

import itertools
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SAVED = ROOT / "Saved"
STREETS = {
    "A": (353506, 353255, -353502, -353165),
    "B": (-353509, 353400, 353064, -353165),
    "C": (-353509, -353503, 353432, 353450),
}


def read(path):
    return json.loads(path.read_bytes())


def loops():
    links = read(SAVED / "roads6/plan/region.json")["links"]
    for block, ids in STREETS.items():
        ring = []
        for lid in ids:
            points = links[str(abs(lid))]["xy"][:: 1 if lid > 0 else -1]
            if ring and ring[-1] != points[0]:
                raise ValueError((block, lid, "break"))
            ring.extend(points[1:] if ring else points)
        if ring[0] != ring[-1]:
            raise ValueError((block, "open perimeter"))
        yield block, ring


def inside(ring, point):
    x, y = point
    return (
        sum(
            1
            for (a, b), (c, d) in itertools.pairwise(ring)
            if (b > y) != (d > y) and x < a + (y - b) * (c - a) / (d - b)
        )
        % 2
        == 1
    )


def check(inputs):
    """Use the actual RCL segments so nearby owners from shared batches do not inflate counts."""
    from buildings import BLOCKS

    inventory = read(SAVED / "regional-rollout/R3a/buildings/inventory.json")
    rows = read(SAVED / "phase4c/references/inventory/buildings.json")["units"]
    fixtures = {row["id"][:2] for row in read(HERE / "street.json")["fixtures"]}
    if fixtures != {
        "AW",
        "AP",
        "AA",
        "AC",
        "BW",
        "BS",
        "BA",
        "BC",
        "CW",
        "CS",
        "CG",
        "CC",
    }:
        raise ValueError("Missing street face")
    new = {
        int(k.split("_")[-1])
        for k, v in inputs["placements"].items()
        if k.startswith("Building_") and v["role"] == "exterior"
    }
    by_block = {}
    all_addresses = set()
    for key, ring in loops():
        catalog = {k: v for k, v in inventory.items() if inside(ring, v["center"])}
        sources = {
            v["source_feature"]: v
            for v in rows
            if v["kind"] in ("building", "part") and inside(ring, v["centroid"])
        }
        if set(catalog) != set(sources):
            raise ValueError(
                (key, "Footprint discrepancy", set(catalog) ^ set(sources))
            )
        pilots = set(BLOCKS[key])
        retained = {int(k[5:]) for k, r in catalog.items() if r["status"] == "retained"}
        if pilots != retained or not pilots.issubset(new):
            raise ValueError((key, "Missing target exteriors"))
        new -= pilots
        others = sorted(
            int(k[5:]) for k, r in catalog.items() if r["status"] != "retained"
        )
        empty = sorted(
            v["source_feature"]
            for v in rows
            if v["kind"] == "source_no_mass" and inside(ring, v["centroid"])
        )
        addresses = {a for v in sources.values() for a in v.get("addresses", [])}
        if addresses & all_addresses:
            raise ValueError("Overlapping address counts")
        all_addresses.update(addresses)
        by_block[key] = {
            "footprints": len(sources),
            "exteriors": len(pilots),
            "other": others,
            "absent": empty,
            "addresses": len(addresses),
            "storefront_locators": sum(
                len(v.get("storefronts", [])) for v in sources.values()
            ),
        }
    if new:
        raise ValueError(("Neighbor changed", new))
    return by_block


if __name__ == "__main__":
    import sys

    print(json.dumps(check(read(Path(sys.argv[1]) / "inputs.json")), indent=2))
