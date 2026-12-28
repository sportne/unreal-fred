"""Lock the local Manhattan pilot before fitting or image research.

Run python -B tools/regional/buildings/manhattan/sample.py from the project
root with the R11 caches. A repeat verifies the original files byte for byte.
Only tickets.json is for blind observers, one relevant entry at a time.
Use sources.json for dates. The original immutable selection erroneously
applied the address vintage to place labels as well.
"""

import csv
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "r11"))
import batch
import roof_check
from inventory import BASE, INVENTORY, INVENTORY_SHA, ROLLOUT, ROOT, WGS, read, require
from roof_check import np, sh

R11 = ROLLOUT / "R11"
OUT = ROLLOUT / "Manhattan/selection"
TILES = {"T_C1", "T_C2", "T_C320", "T_C314", "T_C315"}
REFS = "Saved/phase4c/references/inventory/buildings.json"
SEED = "Fredericksburg-Manhattan-2026-12-27-v1"
LOCK_SHA = "51d4ed0257d2e92079aa321fcb8c2cc5c54f5aa8dd35a4c9a787b74285431f6c"
TICKETS_SHA = "e8decf7b6f3f661d6fd751b52f472cda56286debef8f35cf72a2272e3733e963"
QUOTA = 6
SHOP = {"restaurant", "coffee_shop", "smoothie_juice_bar", "personal_or_beauty_service",
        "wellness_service", "books_music_and_video_store", "animal_or_pet_service"}
OFFICE = {"attorney_or_law_firm", "home_service", "real_estate_service", "media_service",
          "health_care", "behavioral_or_mental_health_clinic", "auto_dealer",
          "sport_or_fitness_facility", "social_or_community_service", "public_utility"}
CORRIDORS = {"Lafayette Blvd", "William St", "Liberty St", "George St", "Jackson St"}


def rank(key):
    return sha256(f"{SEED}/{key}".encode()).hexdigest()


def address_keys(hints):
    # A prior review of another unit at the same street number also counts.
    return {a.casefold().split(" #")[0].strip() for a in hints}


def exclusions(queue, units, pins):
    def lines(path):
        raw = path.read_bytes()
        pins[path.relative_to(ROOT).as_posix()] = sha256(raw).hexdigest()
        return raw.decode("utf-8-sig")

    # R11F is an inventory snapshot. Only membership matters, including
    # screen failures. The inventory-only rows were never trial participants.
    ledger = list(csv.DictReader(lines(R11 / "F/exceptions.csv").splitlines()))
    require(len(ledger) == len(queue) and {r["id"] for r in ledger} == queue.keys(), "F drift")
    history = {r["id"] for r in ledger if r["prior"] or r["D"] or r["E"]}
    history.update(roof_check.EDGES)
    history.update({"VGIN:2317153", "VGIN:2317353"})  # frontage_sources.md
    for folder in ("porchtest/base", "A"):
        screened = json.loads(lines(R11 / folder / "selection.json"))["screened"]
        history.update(r["projection"] for r in screened if r.get("projection"))
    walks = set(json.loads(lines(HERE.parents[1] / "approaches/fresh_ids.json")))
    require(len(walks) == 48, "Approach comparison changed")
    history.update(walks)
    history.update(json.loads(lines(ROOT / "Art/World/R3a/recipes.json")))
    history.update(json.loads(lines(R11 / "D/inventory/ids.json")))
    # Exclude even tentative or rejected VGIN links to a catalogued image.
    photos = set(re.findall(r"VGIN:\d+", lines(ROOT / "Saved/phase4c/references/crosswalk.csv")))
    prior = photos | history
    addresses = {"1707 princess anne street"}  # earlier pinned example in BLOCK_WORKFLOW.md
    for k in prior & units.keys():
        addresses.update(address_keys(units[k]["addresses"]))
    return prior, addresses


def candidate(row, plan, unit):
    access = plan.get("access") or {}
    edge = plan.get("front")
    ring = plan.get("footprint")
    if not ring or type(edge) is not int or access.get("mode") != "road":
        return "no indexed street approach"
    if not 0 < access.get("distance", 0) <= 20 or edge in plan.get("suppress", []):
        return "distant or suppressed street edge"
    points = np.asarray(ring)
    vectors = np.roll(points, -1, axis=0) - points
    length = float(np.linalg.norm(vectors[edge]))
    if length < 2.5 or len(points) > 18:
        return "short wall or complex outline"
    x, y = vectors[edge] / length
    axes = np.array([[x, -y], [y, x]])
    width, depth = np.ptp(points @ axes, axis=0)
    height = unit["mass"]["height_m"]
    if not (40 <= row["area_m2"] <= 850 and 4 <= width <= 35 and 3.5 <= height <= 15):
        return "outside scale"
    if abs(vectors @ axes).min(axis=1).max() > 0.75:
        return "oblique outline"
    tags = {s.rpartition("[")[-1].rstrip("]") for s in unit["place_names"]}
    if tags & SHOP:
        group, basis = "commercial", "shop or service hint"
    elif tags & OFFICE:
        group, basis = "commercial", "business or office hint"
    elif tags:
        return "other place category"
    elif row["street_hint"] in CORRIDORS and access["distance"] <= 10:
        group, basis = "commercial", "corridor only"
    elif len(unit["addresses"]) == 1 and 55 <= row["area_m2"] <= 230 and width <= 18:
        group, basis = "residential", "single address at house scale"
    else:
        return "outside study proxies"
    return dict(group=group, basis=basis, tile=plan["context"]["tile"], address_hints=unit["addresses"],
                street_hint=row["street_hint"], width_m=round(float(width), 3), depth_m=round(float(depth), 3),
                street_edge_m=round(length, 3), height_m=height, area_m2=row["area_m2"], edges=len(ring),
                estimated_roof=plan["model"], parent=row.get("parent") or plan["id"].split("/")[0])


def relief(pool, plans, counts):
    # The same survey mask as R11. Relief is a coarse stratification variable.
    # Wings and vegetation can also explain high values. No roof is fitted.
    points = roof_check.returns({k: plans[k] for k in pool})
    points = points[np.argsort(points[:, 0]), :3]
    for k, site in list(pool.items()):
        p = plans[k]
        core = sh.Polygon(p["footprint"]).buffer(-0.35)
        left, _, right, _ = core.bounds
        a, b = np.searchsorted(points[:, 0], [left, right])
        x, y, z = points[a:b].T
        roof = z[sh.contains_xy(core, x, y) & (z > p["ground"] + 2.2)]
        if len(roof) < 12:
            counts["fewer than 12 interior returns"] += 1
            del pool[k]
            continue
        lo, hi = np.quantile(roof, [0.1, 0.9])
        site.update(interior_returns=len(roof), relief_m=round(float(hi - lo), 3))


def order(pool, units):
    houses = sorted((k for k, v in pool.items() if v["group"] == "residential"), key=rank)
    # Include a same-side pair on one street, then vary spans, heights and roof relief.
    def pair(a, b):
        x, y = (pool[k] for k in (a, b))
        if not x["street_hint"] or x["street_hint"] != y["street_hint"]:
            return False
        nums = [s["address_hints"][0].split()[0] for s in (x, y)]
        if not all(n.isdecimal() for n in nums) or abs(int(nums[0]) - int(nums[1])) not in (2, 4):
            return False
        return np.linalg.norm(np.subtract(units[a]["centroid"], units[b]["centroid"])) <= 25

    home = list(next((a, b) for a in houses for b in houses if a != b and pair(a, b)))
    bins = [lambda v: v["width_m"] < 8 and v["height_m"] >= 7,
            lambda v: v["width_m"] >= 11 and v["height_m"] < 7,
            lambda v: v["relief_m"] >= 2, lambda v: v["relief_m"] < 1.25]
    for criterion in bins * 8:
        k = next((k for k in houses if k not in home and criterion(pool[k])), None)
        if k:
            home.append(k)

    # Prioritize actual business leads. Include both narrow and broad shop fronts.
    businesses = sorted((k for k, v in pool.items() if v["group"] == "commercial"), key=rank)
    shops = []
    for basis in ("shop or service hint", "business or office hint", "corridor only"):
        group = [k for k in businesses if pool[k]["basis"] == basis]
        while group:
            narrow = len(shops) % 2 == 0
            k = next((k for k in group if (pool[k]["width_m"] < 12) == narrow), group[0])
            shops.append(k)
            group.remove(k)
    return {"residential": home[:30], "commercial": shops[:30]}


def lock():
    pins = json.loads((ROOT / "Art/World/R3a/evidence.json").read_bytes())["pins"]
    pins.update({INVENTORY: INVENTORY_SHA, batch.TICKETS: batch.TICKETS_SHA,
                 roof_check.CLOUD.relative_to(ROOT).as_posix(): roof_check.CLOUD_SHA})
    active = {p: pins[p] for p in (INVENTORY, batch.TICKETS, BASE + "plan.json", REFS,
                                    roof_check.CLOUD.relative_to(ROOT).as_posix())}
    tickets = read(batch.TICKETS, active)
    raw = read(INVENTORY, active)
    inventory = read(REFS, active)
    units = {u["source_feature"]: u for u in inventory["units"] if u["kind"] == "building"}
    plans = {p["id"]: p for p in read(BASE + "plan.json", active)["buildings"] if p["id"] in tickets}
    prior, prior_addresses = exclusions(tickets, units, active)
    pool, counts = {}, Counter()
    for k in sorted(tickets):
        row, p, u = raw[k], plans[k], units[k]
        require(u["source"] == row["source"] == p["context"]["source"], f"Source mismatch {k}")
        if batch.exclusion(row) or row.get("batch") == batch.SINGLETON:
            reason = "protected or singleton"
        elif row["zone"] != "playable" or p["context"]["tile"] not in TILES:
            reason = "outside study area"
        elif k in prior or row.get("parent") in prior or address_keys(u["addresses"]) & prior_addresses:
            reason = "prior trial, image link or shared address"
        elif not u["addresses"]:
            reason = "no address"
        else:
            reason = candidate(dict(row, street_hint=(u.get("frontage") or {}).get("street")), p, u)
        if isinstance(reason, str):
            counts[reason] += 1
        else:
            pool[k] = reason
    relief(pool, plans, counts)
    groups = order(pool, units)
    ids = [k for keys in groups.values() for k in keys]
    require(min(map(len, groups.values())) >= 18, "Insufficient reserves")
    require(len({pool[k]["parent"] for k in ids}) == len(ids), "Duplicate parent")
    seen = set()
    for k in ids:
        keys = address_keys(units[k]["addresses"])
        require(not keys & seen, f"Duplicate street address {k}")
        seen.update(keys)
        t = tickets[k]
        pin = sh.Point(WGS.transform(*reversed(t["pin_latlon"]), direction="INVERSE"))
        require(t["id"] == k and sh.Polygon(units[k]["footprint_local"]).contains(pin)
                and sh.Polygon(plans[k]["footprint"]).contains(pin), f"Pin mismatch {k}")
    require(sum(counts.values()) + len(pool) == len(tickets), "Selection counts")
    selected = [k for keys in groups.values() for k in keys[:QUOTA]]
    selection = dict(
        seed=SEED, selected=selected, reserves={g: keys[QUOTA:] for g, keys in groups.items()},
        order=groups, quota_per_group=QUOTA, input_count=len(tickets), excluded=counts,
        eligible=Counter(v["basis"] for v in pool.values()), pins=active,
        policy="Use each list in order until six eligible R11 drafts. Log every attempt. Advance only "
               "for prior research overlap, a verified unsuitable building or use, or an R11 baseline hold. "
               "Retain unknowns, visual misses and failed new drafts. No substitution by quality.",
        uncertainty="Addresses, mass heights, street fronts, roof forms and uses are estimates. "
                    "Width and depth use the regional02 front frame. Relief is the 90th minus 10th "
                    "percentile of interior 2022 3DEP returns above 2.2 m, inset 0.35 m.",
        sources="Local use only. VGIN Q4 2026 footprints and Q3 roads (CC0), USGS Northern Virginia "
                "3DEP 2022-12-27 (public domain), 2026-09-30 Overture address and place hints "
                "in the 2026-12-14 reference inventory. No imagery.",
        sites={k: dict(pool[k], pin_latlon=tickets[k]["pin_latlon"]) for k in ids},
    )
    # Preserve the first lock exactly. Correct the provenance independently
    # so a source label correction cannot change or reorder the cohort.
    sources = dict(
        selection_sha256=LOCK_SHA, tickets_sha256=TICKETS_SHA,
        correction="Supersedes selection.json sources for addresses and places. "
                   "September 30 is the NAD vintage only. Use place hints for local screening only.",
        inventory=REFS, inventory_sha256=active[REFS], generated=inventory["generated"],
        addresses=inventory["sources"]["addresses"], place_names=inventory["sources"]["place_names"],
        geography="VGIN Q4 2026 footprints and Q3 road centerlines (CC0). Northern Virginia USGS "
                  "3DEP survey 2, 2022-12-27 (public domain). No storefront splits or imagery used.",
    )
    return {"selection": selection, "tickets": {k: batch.observation.request(tickets[k]) for k in ids},
            "sources": sources}


def main():
    data = lock()
    output = {OUT / f"{name}.json": (json.dumps(value, indent=2, allow_nan=False) + "\n").encode()
              for name, value in data.items()}
    for name, digest in (("selection", LOCK_SHA), ("tickets", TICKETS_SHA)):
        path = OUT / f"{name}.json"
        require(sha256(output[path]).hexdigest() == digest, f"Selection drift {path}")
    OUT.mkdir(parents=True, exist_ok=True)
    for path, raw in output.items():
        if path.exists():
            require(path.read_bytes() == raw, f"Lock mismatch {path}")
        else:
            with path.open("xb") as handle:
                handle.write(raw)
        require(path.read_bytes() == raw, f"Verification failed {path}")
    print("Verified selection", LOCK_SHA)
    print(data["selection"]["eligible"])


if __name__ == "__main__":
    main()
