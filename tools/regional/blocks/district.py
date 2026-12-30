"""Bound street loops and count owners once, independent of their addresses."""

import itertools
import json
import math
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


def _close_boundary(block, ring, spec):
    """Close an RCL chain across a non-street edge in local east/north metres."""
    extra = spec.get("close_xy")
    if not ring or len(spec) != 1 or not isinstance(extra, list):
        raise ValueError((block, "expected roads followed by one close_xy list"))
    for point in itertools.chain(ring, extra):
        if (
            not isinstance(point, (tuple, list))
            or len(point) != 2
            or not all(type(x) in (int, float) and math.isfinite(x) for x in point)
        ):
            raise ValueError((block, "invalid boundary coordinates"))
    for point in extra:
        if point == ring[-1] or point == ring[0]:
            raise ValueError((block, "redundant closing vertex"))
        ring.append(point)
    if ring[-1] != ring[0]:
        ring.append(ring[0])
    if len(ring) < 4:
        raise ValueError((block, "degenerate perimeter"))

    # Road-only coverage jobs do not need the spatial package.
    try:
        from shapely.geometry import Polygon
    except ModuleNotFoundError:
        import sys

        sys.path.append(str(SAVED / "regional-rollout/R9/sites/lib"))
        from shapely.geometry import Polygon
    shape = Polygon(ring)
    if not shape.is_valid or not math.isfinite(shape.area) or shape.area <= 0:
        raise ValueError((block, "invalid closed perimeter"))


def loops(streets=STREETS):
    """Optional final {"close_xy": [[east, north], ...]} gives intermediate
    vertices between the last and first road endpoints. [] is a direct join.
    These edges bound ownership only and have no carriageway or sidewalk.
    """
    links = read(SAVED / "roads6/plan/region.json")["links"]
    for block, ids in streets.items():
        ring = []
        for i, lid in enumerate(ids):
            if isinstance(lid, dict):
                if i != len(ids) - 1:
                    raise ValueError((block, "non-final closing boundary"))
                _close_boundary(block, ring, lid)
                break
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
    return coverage(inputs, STREETS, BLOCKS)


def coverage(inputs, streets, blocks):
    inventory = read(SAVED / "regional-rollout/R3a/buildings/inventory.json")
    rows = read(SAVED / "phase4c/references/inventory/buildings.json")["units"]
    new = {
        int(k.split("_")[-1])
        for k, v in inputs["placements"].items()
        if k.startswith("Building_") and v["role"] == "exterior"
    }
    by_block = {}
    all_addresses = set()
    for key, ring in loops(streets):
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
        pilots = set(blocks[key])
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
