"""Compile the Milestone 4 descriptions to D-kit placements in local metres.

Only the four evidence profiles depend on the addresses. Geometry works from
adjoining volumes, independent wall patterns and the roof and outside runs.
Use --compare to replay the locally available earlier studies as well.
"""

import argparse
import json
import sys
from copy import deepcopy
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from storefronts.form import Assembly, require
from urban import massing, streetside, urban_roofs, urban_sites

OUT = urban_sites.ROLL / "Urban/models"


def profiles():
    return json.loads((HERE / "buildings.json").read_bytes())


def assemble(site, record, previous=None):
    require(
        site["ref"] == record["evidence"]["ref"]
        and site["id"] == record["evidence"]["id"],
        "Reference does not match the selected site",
    )
    plan = deepcopy(site)
    plan["surround"] = record["surround"]
    out = {"site": plan, "evidence": record["evidence"], "definitions": {}}
    if previous is not None:
        require(
            previous and all(p["site"] == site["id"] for p in previous),
            "Wrong comparator",
        )
        out["previous"] = previous
        out["definitions"].update(urban_sites.comparator_definitions(site))
    for detail in ("economy", "detailed"):
        cfg = deepcopy(record)
        f = Assembly(plan, cfg, detail)
        massing.add(f, cfg["volumes"], cfg["patterns"])
        for tag, roof in cfg["roofs"].items():
            urban_roofs.add(f, "roof/" + tag, roof["box"], roof["eave"], roof["shape"])
        streetside.add(f, cfg)
        require(
            f.design == out.setdefault("design", f.design),
            "Detail tier changed the design",
        )
        require(f.design["landings"], "No entrance reaches the street")
        out[detail] = list(f.items.values())
        for key in sorted({p["mesh"] for p in out[detail]} & f.parts.keys()):
            mesh = f.parts[key]
            require(
                out["definitions"].setdefault(key, mesh) == mesh, f"Inconsistent {key}"
            )
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--site", help="VGIN ID, defaults to all four development buildings"
    )
    parser.add_argument(
        "--compare", action="store_true", help="Add earlier local models"
    )
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args()
    sites, records = urban_sites.load_sites(), profiles()
    if args.site:
        if args.site not in records:
            parser.error("Unknown description")
        sites = {args.site: sites[args.site]}
    previous = urban_sites.comparator(sites) if args.compare else {}
    args.out.mkdir(parents=True, exist_ok=True)
    for key, site in sites.items():
        data = assemble(site, records[key], previous.get(key))
        p = args.out / (site["address"].split()[0] + ".json")
        p.write_text(json.dumps(data, allow_nan=False), encoding="utf-8")
        print(site["address"], len(data["economy"]), len(data["detailed"]), "pieces", p)


if __name__ == "__main__":
    main()
