"""Build R11 local evidence tickets offline. Run with Python 3.12, Shapely >=2.1 and pyproj.

Give the observer only the requested ID and its tickets.json entry. The matching
private.json entry retains address and frontage hints, R3a decisions and
regional02 estimates for later checks.
This is a work list. No residential uses or façade features are verified here.

The original R3a inventory is pinned by SHA-256. Only the installed ID set is
checked against recipes.json, so recipe details can change without invalidating
the inventory.
"""
from collections import Counter
from hashlib import sha256
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[4]
ROLLOUT = ROOT / "Saved/regional-rollout"
OUT = ROLLOUT / "R11/queue"
sys.path.append(str(ROLLOUT / "R9/sites/lib"))
import shapely as sh
from pyproj import Transformer

# tools/phase4c/common.py, not the pilot's linear map.
TMERC = "+proj=tmerc +lat_0=38.30369769 +lon_0=-77.45962408 +k=1 +ellps=WGS84 +units=m"
WGS = Transformer.from_crs(TMERC, "EPSG:4326", always_xy=True)
BASE = "Saved/phase4b/procedural/regional02/"
INVENTORY = "Saved/regional-rollout/R3a/buildings/inventory.json"
INVENTORY_SHA = "e6f4762a1513297571ef9dbb80f4e521c333e8554f9a7f161cb0d70ca53c2ddf"
ZONES = {"playable": (2229, 87), "scenery200": (315, 17), "remaining": (7040, 136)}
VIEWER = "https://maps.fredericksburgva.gov/ParcelViewer/pictometry/picto.aspx"
REVIEW = (
    "Make one independent observation for this ID using only this ticket and the four city obliques. "
    "Use the images for reference only. Return text only. Open viewer_url, paste search_latlon into "
    "Search by Address and click Go. The URL alone does not set the red pin. Zoom once and rotate "
    "through north, east, south and west. Record each capture date and pin check. The ground pin may "
    "project below a roof. Match the outline, long axis, street orientation and neighboring roofs "
    "in each view. Nearby streets are alphabetical orientation aids only. Bearings are clockwise "
    "from grid north. Coordinates in meters are east, north. "
    "Return one JSON record with id, source, retrieval date, reuse terms, oblique_dates, pin_check, "
    "identification_confidence, style, walls (color and material), roof (shape, color and finish), "
    "trim, entrance (edge and direction), use_evidence, uncertainties and edges. Give confidence "
    "for each feature separately from identification (low, moderate or high). Distinguish observed "
    "features from inference. Use unknown where uncertain or views are missing. "
    "Include one row per numbered edge, even hidden walls, with edge, doors, windows_by_floor "
    "(array from ground up), confidence and visibility notes. Use null for unknown counts or "
    "unknown floor arrays, including null for individual unseen floors. Use zero only for verified "
    "absence. Do not infer opening positions from counts."
)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read(path, pins):
    data = (ROOT / path).read_bytes()
    require(sha256(data).hexdigest() == pins[path], f"Changed baseline: {path}")
    return json.loads(data)


def index(rows, key, targets):
    result = {}
    for row in rows:
        k = row[key]
        if k in targets:
            require(k not in result, f"Duplicate {key}: {k}")
            result[k] = row
    require(result.keys() == targets, f"Missing {key}: {targets - result.keys()}")
    return result


def edges(poly):
    # Keep the plan order, including its first vertex. A CCW edge's right
    # normal is (dy, -dx). Bearings increase clockwise from grid north.
    points = list(poly.exterior.coords)
    for i, ((x, y), (u, v)) in enumerate(zip(points, points[1:])):
        dx, dy = u - x, v - y
        length = math.hypot(dx, dy)
        require(length > 0, f"Zero width at {x}, {y}")
        bearing = round(math.degrees(math.atan2(dy, -dx)), 1) % 360
        yield dict(edge=i, start_en_m=[x, y], length_m=round(length, 3),
                   outward_deg=bearing, faces="N NE E SE S SW W NW".split()[int((bearing + 22.5) / 45) % 8])


def street_index(links):
    roads = [link for link in links.values()
             if link["name"] not in ("", "Unnamed", "Crossover", "Dedicated Left Turn Lane")]
    return sh.STRtree([sh.LineString(r["xy"]) for r in roads]), [r["name"] for r in roads]


def nearby_streets(pin, streets):
    # Rank by distance to the pin alone, then hide the ranking and duplicate segments.
    tree, names = streets
    hits = tree.query(pin, predicate="dwithin", distance=300)
    ranked = sorted((pin.distance(tree.geometries[i]), names[i]) for i in hits)
    return sorted(list(dict.fromkeys(name for _, name in ranked))[:3])


def ticket(k, unit, plan, streets):
    source = sh.Polygon(unit["footprint_local"])
    # Minimum shells have no indexed walls. Don't substitute R3a's convex
    # hull, which can put the pin in a courtyard or between wings.
    poly = sh.Polygon(plan["footprint"]) if "footprint" in plan else sh.remove_repeated_points(source)
    require(source.is_valid and poly.is_valid and poly.exterior.is_ccw, f"Bad outline: {k}")
    common = source.intersection(poly)
    require(common.area / source.union(poly).area > .85, f"Check source match: {k}")
    center = sh.maximum_inscribed_circle(common, tolerance=.05).coords[0]
    lon, lat = [round(c, 8) for c in WGS.transform(*center)]
    x, y = WGS.transform(lon, lat, direction="INVERSE")
    pin = sh.Point(x, y)
    require(source.contains(pin) and poly.contains(pin), f"Pin outside: {k}")
    west, south, east, north = poly.bounds
    return dict(id=k, directions=REVIEW, viewer_url=f"{VIEWER}?y={lat:.8f}&x={lon:.8f}",
                search_latlon=f"{lat:.8f}, {lon:.8f}", nearby_streets=nearby_streets(pin, streets),
                span_en_m=[round(east - west, 3), round(north - south, 3)],
                pin_latlon=[lat, lon], pin_en_m=[round(x, 3), round(y, 3)], edges=list(edges(poly)))


def main():
    pins = json.loads((ROOT / "Art/World/R3a/evidence.json").read_bytes())["pins"]
    pins[INVENTORY] = INVENTORY_SHA
    raw = read(INVENTORY, pins)
    candidates = {k: v for k, v in raw.items() if v["candidate"] and v["status"] in ("fallback", "selected")}
    totals = Counter((v["zone"], v["status"]) for v in candidates.values())
    expected = {(z, s): n for z, pair in ZONES.items() for s, n in zip(("fallback", "selected"), pair)}
    require(totals == expected and len(candidates) == 9824, "R3a candidate count drift")
    installed = {k for k, v in candidates.items() if v["status"] == "selected"}
    recipes = json.loads((ROOT / "Art/World/R3a/recipes.json").read_bytes())
    require(len(installed) == 240 and installed == recipes.keys(), "R3a installation ID drift")
    # Ownership follows the primary zone. A secondary overlap does not expand R11.
    targets = {k for k, v in candidates.items() if v["zone"] in ("playable", "scenery200")}
    overlaps = {k for k in candidates.keys() - targets if "scenery200" in candidates[k]["zones"]}
    require(len(targets) == 2648 and len(targets & installed) == 104, "R11 scope drift")
    refs = read("Saved/phase4c/references/inventory/buildings.json", pins)
    units = index((u for u in refs["units"] if u["kind"] == "building"), "source_feature", targets)
    plans = index(read(BASE + "plan.json", pins)["buildings"], "id", targets)
    previews = read(BASE + "preview/stats.json", pins)["buildings"]
    streets = street_index(read("Saved/roads6/plan/region.json", pins)["links"])

    private, tickets = {}, {}
    for k in sorted(targets):
        row, plan, unit = candidates[k], plans[k], units[k]
        require(row["source"] == unit["source"] == plan["context"]["source"], f"Source mismatch: {k}")
        tickets[k] = ticket(k, unit, plan, streets)
        choices = {f: plan.get(f) for f in ("front", "access", "model", "finish", "roof_finish")}
        choices["layout"] = previews[k]["layout"]
        private[k] = dict(**row, edge_source="regional02" if "footprint" in plan else "footprint_local",
                          address_hints=unit["addresses"], street_hint=(unit.get("frontage") or {}).get("street"),
                          regional02=choices)

    OUT.mkdir(parents=True, exist_ok=True)
    for name, data in (("tickets", tickets), ("private", private)):
        (OUT / f"{name}.json").write_bytes(json.dumps(data, separators=(",", ":"), allow_nan=False).encode())
    print(f"R3a: {len(candidates)} candidates, {len(installed)} installations")
    print(f"R11: {len(tickets)} tickets, {len(targets & installed)} R3a installations")
    print(f"Excluded remaining overlapping scenery200: {len(overlaps)}, {len(overlaps & installed)} installed")
    print("Nearby street counts:", dict(Counter(len(t["nearby_streets"]) for t in tickets.values())))
    print(f"Private address hints: {sum(bool(t['address_hints']) for t in private.values())}")
    print(f"Private street hints: {sum(bool(t['street_hint']) for t in private.values())}")
    print("Tickets by edge source:", dict(Counter(row["edge_source"] for row in private.values())))


if __name__ == "__main__":
    main()
