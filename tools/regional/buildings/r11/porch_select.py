"""Select the next eight buildable lots with a possible mapped porch before observation."""

import math

from fresh import DEST, OUT, ROOT, STUDY, load, prior_ids, require, sample_sites, save
from holdout import build, infer_shared, run
from shape_study import context, sh

TARGET = OUT.parent / "porchtest"
LOCKED = [
    f"VGIN:{n}"
    for n in (2317518, 2312735, 2312757, 2312669, 2317539, 2312821, 2312678, 2313070)
]


def candidates(queue, plans, roads, excluded):
    # A small, adjacent projection towards the addressed street. No tests of
    # fit, exact span, LiDAR roof returns or visual evidence during ranking.
    shapes = {
        k: sh.Polygon(b["footprint"]) for k, b in plans.items() if "footprint" in b
    }
    tree = sh.STRtree(list(shapes.values()))
    names = list(shapes)
    lines = {}
    for r in roads.values():
        lines.setdefault(r["name"], []).append(sh.LineString(r["xy"]))
    for k, v in queue.items():
        if (
            k in excluded
            or k not in shapes
            or v["zone"] != "playable"
            or len(v["address_hints"]) != 1
        ):
            continue
        addr = v["address_hints"][0]
        street = addr.partition(" ")[2].replace(" Street", " St")
        b = plans[k]
        poly = shapes[k]
        if not (
            addr.endswith(" Street")
            and street in lines
            and 45 <= poly.area <= 230
            and b.get("access", {}).get("mode") == "yard"
            and type(b.get("front")) is int
            and b["context"]["tile"] in ("T_C1", "T_C2", "T_C320")
        ):
            continue
        road = min(lines[street], key=poly.centroid.distance)
        d = poly.centroid.distance(road)
        if d > 28:
            continue
        for i in tree.query(poly, predicate="dwithin", distance=0.35):
            q = tree.geometries[i]
            if (
                4 <= q.area <= min(40, poly.area * 0.45)
                and q.centroid.distance(road) < d - 2
            ):
                yield math.hypot(*v["center"]), k, addr, names[i]
                break


def select():
    require(
        not any(
            (TARGET / stage / "Automatic.blend").exists()
            for stage in ("before", "revised")
        ),
        "Preserve comparison inputs",
    )
    pins = load(ROOT / "Art/World/R3a/evidence.json")["pins"]
    roads, raw = context()
    plans = {b["id"]: b for b in raw}
    queue = load(OUT.parent / "queue/private.json")
    excluded = prior_ids()
    for folder in (STUDY, DEST / "base"):
        excluded.update(x["id"] for x in load(folder / "selection.json")["screened"])
    ranked = sorted(candidates(queue, plans, roads, excluded))
    print("Candidates", len(ranked), flush=True)
    data = sample_sites(plans, [k for _, k, _, _ in ranked[:60]], pins)
    inputs, results, parts, log = {}, {}, [], []
    for dist, k, addr, strip in ranked[:60]:
        reports, rows = run({k: data[k]}, infer=infer_shared, build=build)
        item = {
            "id": k,
            "distance": round(dist, 1),
            "projection": strip,
            "issues": reports[k]["issues"],
        }
        log.append(item)
        if item["issues"]:
            continue
        inputs[k] = data[k]
        results.update(reports)
        parts.extend(rows)
        print(k, addr, strip, flush=True)
        if len(inputs) == 8:
            break
    require(
        list(inputs) == LOCKED and not excluded.intersection(inputs), "holdout changed"
    )
    tickets = load(OUT.parent / "queue/tickets.json")
    save(
        TARGET / "base",
        {
            "inputs": inputs,
            "results": results,
            "placements": parts,
            "selection": {"screened": log, "selected": list(inputs)},
        },
    )
    save(TARGET, {"tickets": {k: tickets[k] for k in inputs}})


if __name__ == "__main__":
    select()
