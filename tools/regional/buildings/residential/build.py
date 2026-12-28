"""Compile a surveyed house, including roof and entrance, into the storefront Fit format.

All choices live in the two records keyed by VGIN ID. X runs along the frontage,
Y away from the street and Z up from the estimated sill, in metres.
"""

import argparse
import json
import sys
from copy import deepcopy
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from residential import fronts, house_porch, house_roofs, house_sites
from storefronts import build as shared
from storefronts.form import Assembly, require

OUT = HERE.parents[3] / "Saved/regional-rollout/Residential/models"


def reading(site, cues):
    """Keep the aerial identification. Resolve an obscured row using dated evidence."""
    obs = deepcopy(shared.observations(site["id"], cues))
    require(obs["use"] == "house", "Non-residential observation")
    if cues.get("street_rows"):
        key = cues["vision"]
        doc = shared.read(HERE.parent / "vision/sources.json")
        require(
            any(v["view"] == key and v["id"] == site["id"] for v in doc["views"]),
            "Street observation mismatch",
        )
        street = shared.read(HERE.parent / "vision/readings.json")["direct"][key]
        for i in cues["street_rows"]:
            obs["rows"][i] = street["rows"][i]
    # The perspective of a street view influences the apparent horizontal stations.
    for i, positions in enumerate(cues.get("positions", [])):
        obs["rows"][i] = [
            [kind, x] for (kind, _), x in zip(obs["rows"][i], positions, strict=True)
        ]
    require(len(obs["rows"]) == obs["floors"], "Missing observed floor")
    for row in obs["rows"]:
        centers = [x for _, x in row]
        require(
            centers
            and all(0 < x < 1 for x in centers)
            and centers == sorted(set(centers)),
            "Openings must run left to right",
        )
    return obs


def profile(site, record):
    """Resolve dimensions, room setbacks and paths once, before choosing a detail level."""
    require(site["ref"] == record["evidence"]["ref"], "Reference mismatch")
    obs = reading(site, record["observations"])
    plan, cfg = deepcopy(site), deepcopy(record["house"])
    finish = cfg["finishes"]
    for side in ("left", "right", "rear"):
        finish.setdefault(side, finish["front"])
    w, rows = site["frontage"], obs["rows"]
    floors = cfg["levels"]
    require(
        len(floors) + int("dormer" in cfg["roof"]) == len(rows),
        "Resolve conflicting floors",
    )
    for spec, row in zip(floors, rows[: len(floors)], strict=True):
        spec["row"] = [(kind, round(x * w, 4)) for kind, x in row]
    doors = [x for kind, x in floors[0]["row"] if kind == "door"]
    require(len(doors) == 1, "House needs a primary entrance")
    entry, porch = cfg["door"], cfg["porch"]
    porch.update(
        x=doors[0],
        width=entry["width"],
        top=entry["top"],
        walk_y=site["walk"][1] - 0.35,
    )
    if "inset_left" in porch:
        # The small mapped projection belongs to the porch. The main roof spans
        # the recessed room, so one straight edge supports the eave above it.
        ring = site["envelope"]
        front = next(i for i, (x, _) in enumerate(ring) if abs(x - w) < 0.001)
        require(
            front >= 5 and min(y for _, y in ring[:front]) < -0.2,
            "Missing porch outline",
        )
        plan.update(envelope=[[0, 0], [w, 0], *ring[front + 1 :]], width=w)
        porch.update(inset_eave=cfg["eave"])
    if "porch" in site:
        wing = site["porch"]
        porch.update(owner=wing["id"])
        outline = wing["footprint"]
        if porch["kind"] == "wrap":
            require(len(outline) == 8, "Unexpected wraparound plan")
            # Square short skews at the return, keeping the front and rear edges.
            x, a, l, r = (round(outline[i][0], 2) for i in (0, 6, 2, 3))
            y, b, c = (round(outline[i][1], 2) for i in (2, 4, 6))
            porch.update(
                outline=[[x, 0], [l, 0], [l, y], [r, y], [r, b], [a, b], [a, c], [x, c]]
            )
        else:
            require(
                porch.get("side") == "left" and len(outline) == 4,
                "Unassigned second cover",
            )
            xs, ys = zip(*outline)
            porch.update(
                side_start=min(ys), reach=max(ys) - min(ys), return_depth=-min(xs)
            )
    if "dormer" in cfg["roof"]:
        win = cfg["roof"]["dormer"]["windows"]
        spacing = win.pop("spacing")
        require(all(k == "paired" for k, x in rows[-1]), "Resolve upper dormer groups")
        win["centers"] = [
            round(w * x + s * spacing / 2, 4) for _, x in rows[-1] for s in (-1, 1)
        ]
    return plan, cfg


def assemble(site, record, previous=None):
    plan, cfg = profile(site, record)
    out = {"site": plan, "evidence": record["evidence"], "definitions": {}}
    if previous is not None:
        require(
            previous and all(p["site"] == site["id"] for p in previous),
            "Wrong comparator",
        )
        out["previous"] = previous
    for detail in ("economy", "detailed"):
        f = Assembly(plan, cfg, detail)
        fronts.add(f, cfg)
        house_porch.add(f, cfg["porch"])
        house_roofs.add(f, cfg)
        require(
            f.design == out.setdefault("design", f.design),
            "Detail tier changed the architecture",
        )
        out[detail] = list(f.items.values())
        for mesh in sorted({p["mesh"] for p in out[detail]} & f.parts.keys()):
            part = f.parts[mesh]
            require(
                out["definitions"].setdefault(mesh, part) == part,
                f"Inconsistent part {mesh}",
            )
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--site", help="VGIN ID, defaults to the four development sites"
    )
    parser.add_argument(
        "--compare", action="store_true", help="Include the earlier local studies"
    )
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args()
    plans, records = house_sites.load_sites(), shared.read(HERE / "buildings.json")
    if args.site:
        if args.site not in records:
            parser.error("Missing residential description")
        plans = {args.site: plans[args.site]}
    prior = house_sites.comparator(plans) if args.compare else {}
    args.out.mkdir(parents=True, exist_ok=True)
    for key, site in plans.items():
        data = assemble(site, records[key], prior.get(key))
        file = args.out / (site["address"].split()[0] + ".json")
        file.write_text(json.dumps(data, allow_nan=False), encoding="utf-8")
        print(
            site["address"], len(data["economy"]), len(data["detailed"]), "pieces", file
        )


if __name__ == "__main__":
    main()
