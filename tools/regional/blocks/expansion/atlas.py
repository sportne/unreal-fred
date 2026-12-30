"""Publish a small local index across the current block galleries. No extra images."""

import argparse
import csv
import hashlib
import json
from pathlib import Path

import gallery
import district

HERE = Path(__file__).resolve().parent
ROOT = gallery.DEST.parent
DEST = ROOT / "Blocks"


def collect(editions):
    records, streets, summaries = [], {}, []
    links = district.read(district.SAVED / "roads6/plan/region.json")["links"]
    for n in editions:
        base = ROOT / f"Blocks{n:02d}"
        text = (base / "index.html").read_text("utf-8")
        data = json.JSONDecoder().raw_decode(text.split("const data = ", 1)[1])[0]
        hashes = district.read(base / "captures.json")
        views = data["views"]
        names = [k for k in data["groups"] if k != "MS"]
        for code in names:
            if code in streets:
                raise ValueError(code)
            source = "street" if code == "H" else code.lower() + "street"
            streets[code] = district.read(HERE / (source + ".json"))["streets"][code]
            roads = {links[str(abs(i))]["name"] for i in streets[code] if isinstance(i, int)}
            # Route coordinates are already in the William Street grid. SVG y runs down.
            cameras = {key: [x, -y, tx, -ty] for key, _, x, y, tx, ty, *_ in gallery.shoot.ROUTES[code]}
            stops = [r[1:] + [cameras[r[1]]] for r in views if r[0] == code]
            if not stops:
                raise ValueError(code)
            records.append({"id": code, "ref": base.name, "name": data["groups"][code][1],
                            "streets": sorted(filter(None, roads)), "stops": stops})
        for _, key, *_ in views:
            for side in ("before", "after"):
                path = side + "/" + key + ".jpg"
                if hashlib.sha256((base / path).read_bytes()).hexdigest() != hashes[path][1]:
                    raise ValueError(path)
        summaries.append([base.name, data["labels"]["summary"], len(views)])
    for row, (code, ring) in zip(records, district.loops(streets), strict=True):
        if row["id"] != code:
            raise ValueError(code)
        row["xy"] = [[round((2*x+y)/5**0.5,1), round((x-2*y)/5**0.5,1)] for x,y in ring]
    return {"routes": records, "volumes": summaries}


def add_inventory(routes, path):
    if path.resolve(strict=True) != (DEST / "street-additions.csv").resolve():
        raise ValueError("Expected street-additions.csv beside the atlas")
    counts = {}
    with path.open(encoding="utf-8-sig", newline="") as source:
        rows = csv.DictReader(source)
        fields = ("Street trees", "Low plants", "Lamps", "Benches", "Bins", "Signs")
        if any((rows.fieldnames or []).count(key) != 1 for key in ("Area", *fields)):
            raise ValueError("Missing or duplicate inventory column")
        for row in rows:
            code = row["Area"]
            if not code or code in counts:
                raise ValueError(f"Missing or duplicate area on line {rows.line_num}")
            if any(not (row[key] or "").isdecimal() for key in fields):
                raise ValueError(f"Invalid inventory counts for {code}")
            trees, plants, lamps, benches, bins, signs = (int(row[key]) for key in fields)
            counts[code] = dict(trees=trees, plants=plants, lamps=lamps, furnishings=benches+bins+signs)
    for route in routes:
        if route["id"] not in counts:
            raise ValueError(f"No inventory for {route['id']}")
        route["additions"] = counts[route["id"]]


def publish(editions, inventory=None):
    data = collect(editions)
    if inventory is not None:
        add_inventory(data["routes"], inventory)
    template = (HERE / "atlas.html").read_text("utf-8")
    DEST.mkdir(exist_ok=True, parents=True)
    out = DEST / "index.html"
    payload = json.dumps(data, ensure_ascii=True).replace("<", r"\u003c")
    out.write_text(template.replace("/*DATA*/", payload), encoding="utf-8")
    print(len(data["routes"]), "blocks", sum(len(r["stops"]) for r in data["routes"]), "neighborhood views")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("editions", type=int, nargs="+", help="Numbered review folders in display order")
    ap.add_argument("--inventory", type=Path, help="Path to street-additions.csv beside the atlas")
    args = ap.parse_args()
    publish(args.editions, args.inventory)
