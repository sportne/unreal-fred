"""Combine the five entrance trials. Only the R11E transfer is intended for UE.

The independent sample uses plan routes over measured terrain. Its results
describe fit potential, without claiming a player has walked these sites.
"""

import argparse
from collections import Counter, defaultdict
import json
import math
from pathlib import Path
import random

import finish
import fit
from fit import read, require, sh
import routing
import surfaces

OUT = fit.E.parent / "paths2"
HARD = "mostly hard ground in R4a"
# Every added route, all drive and step trials, two finish changes and two unchanged yards.
REVIEW = (28, 100, 16, 5, 113, 88, 34, 67, 21, 92, 10, 65, 89, 11, 80, 32, 112, 39, 78, 70, 6)


def save(path, thing):
    path.parent.mkdir(parents=True, exist_ok=True)
    content = json.dumps(thing, allow_nan=False, separators=(",", ":")).encode()
    if path.is_file():
        require(path.read_bytes() == content, f"Preserve earlier output {path}")
    else:
        path.write_bytes(content)


def fresh_inputs():
    folder = OUT / "fresh-buildings"
    reviews = read(folder / "review.json")
    selected = read(Path(__file__).with_name("fresh_ids.json"))
    require(len(selected) == len(reviews) == 48 and set(selected) == reviews.keys(), "fresh roster changed")
    require(not set(selected).intersection(read(fit.E / "selected/inputs.json")), "pilot overlap")
    raw = read(folder / "revised/inputs.json")
    grouped = defaultdict(list)
    placements = read(folder / "revised/placements.json")
    for p in placements:
        grouped[p["site"]].append(p)
    # All drafts still act as obstacles, even if a route is missing.
    placements += read(fit.E / "selected/placements.json")
    sites, routes = {}, {}
    for key, site in raw.items():
        rev = reviews[key]
        if rev["integration_hold"] or not rev["route"].startswith("clear against mapped"):
            continue
        _, toe, _, _ = fit.lowest(grouped[key])
        access = site["plan"]["access"]
        if access["mode"] != "road" or not access.get("destination"):
            continue
        length = math.dist(toe, access["destination"])
        count = max(1, math.ceil(length / 0.2))
        # Full geometry is checked with context.clear and routing.inspect.
        # These offline sites have no Unreal trace or recorded pawn contacts.
        routes[key] = dict(access, toe=toe.tolist(), length_m=length, pitch_m=length/count,
                           obstacles=[], blocking_surfaces=[], missing=[], source="offline")
        sites[key] = site
    return sites, placements, grouped, routes


def candidate(args, before):
    site, rows, route, walks, context = args
    appearance = finish.profile(site, rows, route, before)
    info = dict(previous=before["reason"] or "fit")
    if before["reason"] == HARD:
        info["yard"] = surfaces.classify(*args, before)
        if info["yard"]["decision"] != "work_needed":
            return dict(before, reason=info["yard"]["decision"]), None, info
    if before["reason"] == "already close to sidewalk":
        return before, None, info
    row, area = routing.solve(*args, width_m=appearance["width_m"], material=appearance["material"])
    if area is None or (before["status"] == "fit" and row["kind"] != "straight"):
        # Do not give up a working straight walk just for a decorative variant.
        ordinary, original = routing.solve(*args)
        if original is not None and (area is None or ordinary["kind"] == "straight"):
            row, area = ordinary, original
    if area is not None and row["hard_fraction"] >= 0.7 and before["reason"] != HARD:
        return dict(before, reason="check paving along new route", status="hold"), None, info
    spur, spur_area = surfaces.driveway(*args, before)
    if spur_area is not None:
        info["drive_m"] = round(spur["run_m"], 2)
        info["alternative_m"] = round(row["run_m"], 2) if area is not None else None
        # A partial public connection is never a substitute for a clear route.
        # Prefer using an existing hard strip if it saves substantial new paving.
        if spur["hard_fraction"] < 0.5 and (area is None or spur["run_m"] <= row["run_m"] * 0.75):
            row, area = spur, spur_area
    if area is not None:
        finish.finish(row, appearance["pattern"])
    return row, area, info


def summary(paths, notes):
    fits = [r for r in paths.values() if r["status"] == "fit"]
    return dict(
        sites=len(paths), before=sum(v["previous"] == "fit" for v in notes.values()),
        paths=len(fits), kind=Counter(r["kind"] for r in fits),
        pattern=Counter(r["pattern"] for r in fits), steps=sum(r["steps"] for r in fits),
        widths_m=Counter(str(r["width_m"]) for r in fits),
        triangles=sum(len(r["tri"]) for r in fits),
        held=Counter(r["reason"] for r in paths.values() if r["status"] != "fit"),
        paved_review=Counter(v["yard"]["decision"] for v in notes.values() if "yard" in v),
        spurs_considered=sum("drive_m" in v for v in notes.values()),
        previous_fits_lost=[k for k,r in paths.items() if notes[k]["previous"] == "fit"
                            and r["status"] != "fit"],
    )


def screen(inputs, walks):
    sites, placements, grouped, routes = inputs
    context = fit.Context(placements)
    result, plans, notes = {}, {}, {}
    for key, site in sites.items():
        args = site, grouped[key], routes[key], walks, context
        old, _ = fit.fit(*args)
        row, area, info = candidate(args, old)
        if area is not None:
            if row["kind"] == "spur":
                continuation = sh.LineString([row["end"][:2], row["driveway_anchor"][:2],
                                              row["onward_sidewalk"][:2]])
                area = area.union(continuation.buffer(0.5, cap_style="flat"))
            plans[key] = area
        if row["status"] == "hold":
            row.pop("tri", None)
        notes[key], result[key] = info, row
    for key, area in plans.items():
        if any(area.intersects(other) for k, other in plans.items() if key != k):
            result[key].update(status="hold", reason="conflicting walks")
            del result[key]["tri"]
    return result, notes


def roster(paths):
    order = sorted(paths)
    # Retain the anonymous labels used by the R11E street review.
    random.Random(2026122705).shuffle(order)
    return {
        k: dict(code=f"U{i+1:03}", road=paths[k]["road"], control=paths[k]["status"] != "fit")
        for i,k in enumerate(order)
    }


def paired_rosters(paths):
    control = fit.screen()
    require(control.keys() == paths.keys(), "trial owners differ from control")
    save(OUT / "control/fit/paths.json", control)
    save(OUT / "control/pilot.json", roster(control))
    labels = roster(paths)
    save(OUT / "pilot.json", labels)
    keys = {r["code"]: k for k, r in labels.items()}
    order = [keys[f"U{n:03}"] for n in REVIEW]
    review = {k: dict(labels[k], number=i) for i, k in enumerate(order, 1)}
    target = OUT / "review.json"
    if target.exists():
        require(list(read(target).items()) == list(review.items()), "review selection changed")
    else:
        save(target, review)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fresh", action="store_true")
    parser.add_argument("--preview", action="store_true", help="Allow replacement of scratch output")
    args = parser.parse_args()
    dest = OUT / ("fresh" if args.fresh else "fit")
    if args.preview:
        dest = OUT / "preview" / dest.name
    paths, notes = screen(fresh_inputs() if args.fresh else fit.pilot_inputs(), fit.Sidewalks.installed())
    stats = summary(paths, notes)
    print(json.dumps(stats, indent=2), flush=True)
    outputs = {"paths": paths, "evidence": notes, "totals": stats}
    if args.preview:
        dest.mkdir(exist_ok=True, parents=True)
        for name, obj in outputs.items():
            (dest / (name + ".json")).write_text(json.dumps(obj, allow_nan=False))
    else:
        for name, obj in outputs.items():
            save(dest / (name + ".json"), obj)
        if not args.fresh:
            paired_rosters(paths)


if __name__ == "__main__":
    main()
