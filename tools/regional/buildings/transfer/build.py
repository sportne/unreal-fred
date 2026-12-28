"""Replay the blind-site study. Only site readings and descriptions are new.

Run with Python from the project root. Run context.py first for a fresh
survey. The original regional meshes and the two generated tiers share the
same coordinate frame, grade, approach context, neighbours and cameras.
"""

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from residential import build as houses
from storefronts import build as shops
from transfer import context, seal
from urban import build as urban

OUT = context.ROLL / "Transfer5/models"
FAMILIES = {"residential": houses, "urban": urban, "storefronts": shops}


def assemble(site, record):
    key, ref = site["id"], site["ref"]
    if record["evidence"]["id"] != key or record["evidence"]["ref"] != ref:
        raise ValueError("Unexpected reading for " + ref)
    family = record["family"]
    if family == "hold":
        if not record["effort"].get("limits"):
            raise ValueError("Missing reason for holding " + ref)
        data = {"site": site, "definitions": {}}
    else:
        plan = context.for_family(site, family)
        data = FAMILIES[family].assemble(plan, record)
        if data["site"]["frame"] != site["frame"]:
            raise ValueError("Changed site frame for " + ref)
        if not all(data.get(k) for k in ("economy", "detailed", "design")):
            raise ValueError("Incomplete comparison for " + ref)
    data["previous"] = context.comparator({key: site})[key]
    data["definitions"].update(context.comparator_definitions(site))
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--refs", nargs="+", help="Subset of the locked sample, e.g. T01 T02"
    )
    args = parser.parse_args()
    seal.verify()
    sites = context.load_sites()
    selected = json.loads((HERE / "sample.json").read_bytes())["sites"]
    by_ref = {s["ref"]: s["id"] for s in selected}
    if set(sites) != set(by_ref.values()):
        raise ValueError("Survey differs from locked selection")
    OUT.mkdir(exist_ok=True, parents=True)
    for ref in args.refs or by_ref:
        site = sites[by_ref[ref]]
        record = json.loads((HERE / "fits" / (ref + ".json")).read_bytes())
        result = assemble(site, record)
        path = OUT / (site["address"].split()[0] + ".json")
        path.write_text(json.dumps(result, allow_nan=False), encoding="utf8")
        print(
            ref,
            site["address"],
            record["family"],
            {
                k: len(result[k])
                for k in ("previous", "economy", "detailed")
                if k in result
            },
        )


if __name__ == "__main__":
    main()
