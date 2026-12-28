"""Controlled exercises for the second pilot. Never add them to the 12 comparison votes."""

import argparse
import json
from collections import Counter
from hashlib import sha256

import compare
import roof_forms
import shop_examples
import sites
import storefronts
from compare import OUT, require, save, summary


def fixture(width=12.0, station=0.40):
    record, result, cheap = shop_examples._host(
        "study", width, 8.3, 2, station, "brick"
    )
    observation = {
        "identified": True,
        "front_visible": "yes",
        "confidence": "high",
        "front_type": "shop",
    }
    return record, result, cheap, observation


def geometry(rows):
    """Ignore ID, material, UV, order and naming differences."""

    def key(p):
        return [
            p["mesh"],
            *(round(x, 4) for k in ("loc", "scale") for x in p[k]),
            round(p["yaw"], 4),
        ]

    return sha256(json.dumps(sorted(key(p) for p in rows)).encode()).hexdigest()


def write(group, slug, item):
    require(
        not (set(compare.pinned()) & {item["id"]}), "Test site leaked into examples"
    )
    for role in ("old", "new"):
        require(
            len([p for p in item[role] if p["mesh"] == "fitted_door"]) == 1,
            "Door count",
        )
    item["stats"] = {k: summary(item[k], item["id"]) for k in ("old", "new")}
    save(OUT / group / (slug + ".json"), item)


def displays():
    record, result, cheap, obs = fixture()
    seen = {}
    for name, family in storefronts.examples().items():
        cues = {"family": name, "awning": name in ("hood", "music")}
        rows, info = storefronts.apply(record, result, cues, obs)
        require(info.get("family_id") == name, f"{name} failed on the common host")
        seen[name] = geometry(rows)
        write(
            "range",
            name,
            {
                "id": "study",
                "name": family["label"],
                "kind": "shop",
                "plan": record["plan"],
                "old": cheap,
                "new": rows,
                "info": info,
            },
        )
    print(
        "Same 12 m test wall",
        len(seen),
        "options,",
        len(set(seen.values())),
        "unique geometries",
    )
    return seen


def sampler(count=32):
    """Exercise weighted selection separately from explicitly named source types."""
    output = {}
    for location, at in [("centre", 0.50), ("offset", 0.31)]:
        record, result, _cheap, obs = fixture(width=8.0, station=at)
        frequency, forms = Counter(), set()
        for seed in range(count):
            rows, info = storefronts.apply(record, result, {}, obs, seed)
            frequency[info.get("family_id", "held")] += 1
            forms.add(geometry(rows))
        output[location] = {
            "seeds": count,
            "families": frequency,
            "geometry": len(forms),
        }
    save(OUT / "seed-sweep.json", output)
    print(output)
    return output


def sources():
    """Isolate roof features on previous studies. One additional survey example."""
    for item in roof_forms.development():
        item["kind"] = "house"
        write("sources", compare.stem(item["id"]), item)
    uid = "VGIN:2321710"
    # City Historic District Survey fig. 160. Only use the broad roof cue.
    # The current footprint and the 3DEP points supply the actual dimensions.
    _, records = sites.prescreen([uid])
    record, base = records[uid]["record"], records[uid]["result"]
    with sites.local_tiles({uid: record}):
        candidate, info = roof_forms.apply(
            record,
            base,
            {"identified": True, "id": uid, "roof": "side gable with grouped dormer"},
        )
    require(info.get("dormers") and info["dormers"][0]["lights"] == 3, "Grouped dormer")
    write(
        "sources",
        compare.stem(uid),
        {
            "id": uid,
            "name": "407 Herndon Street",
            "kind": "house",
            "plan": record["plan"],
            "old": base["placements"],
            "new": candidate["placements"],
            "info": info,
        },
    )
    print("Roof studies saved")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("parts", nargs="+", choices=["displays", "sources", "sampler"])
    for part in parser.parse_args().parts:
        {"displays": displays, "sources": sources, "sampler": sampler}[part]()
