"""Draw twenty unfamiliar house-scale targets without seeing a fit or image.

Run once with --lock, then without flags to verify. The selection uses neither
the existing facade tier nor the success of any reconstruction method.
"""

import argparse
from collections import Counter
from hashlib import sha256
import json
import math
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from transfer import selection as S

LOCK = HERE / "sample.json"


def stratum(unit):
    size = "smaller" if unit["area_m2"] <= 110 else "larger"
    complexity = "simple" if len(unit["footprint_local"]) <= 9 else "irregular"
    return f"{size} {complexity}"


def order(key):
    return sha256(f"Fred-M8-v1/{key}".encode()).digest()


def view(ticket, address, streets):
    """Position the camera on the address side independent of generator choices."""
    tree, names = streets
    pin = S.sh.Point(ticket["pin_en_m"])
    candidates = sorted(
        (pin.distance(tree.geometries[i]), i)
        for i in tree.query(pin, predicate="dwithin", distance=120)
    )
    def name(raw):
        parts = raw.casefold().rstrip(".").split()
        parts[-1] = {"st": "street", "ave": "avenue", "rd": "road"}.get(parts[-1], parts[-1])
        return parts

    street = name(address.partition(" ")[-1])
    i = next((i for d, i in candidates if name(names[i]) == street), candidates[0][1])
    segment = tree.geometries[i]
    point = segment.interpolate(segment.project(pin))
    heading = math.degrees(math.atan2(pin.x - point.x, pin.y - point.y)) % 360
    return {
        "road": names[i],
        "looking": "NESW"[int((heading + 45) // 90) % 4],
        "bearing": round(heading, 1),
    }


def draw():
    pins = json.loads((S.ROOT / "Art/World/R3a/evidence.json").read_bytes())["pins"]
    pins.update({S.INVENTORY: S.INVENTORY_SHA, S.sample.batch.TICKETS: S.sample.batch.TICKETS_SHA})
    units = {u["id"].removeprefix("B:"): u for u in S.read(S.sample.REFS, pins)["units"]}
    rows = S.read(S.INVENTORY, pins)
    plans = {p["id"]: p for p in S.read(S.BASE + "plan.json", pins)["buildings"]}
    tickets = S.read(S.sample.batch.TICKETS, pins)
    groups, aliases, _ = S.history(tickets, units)
    groups["M5, Wolfe and the screened retail lead"] = {
        e["id"] for e in json.loads(S.LOCK.read_bytes())["sites"]
    } | {"VGIN:2321048"}
    eligible = [
        k for k, u in units.items()
        if k.startswith("VGIN:") and u["kind"] == "building" and not u.get("parent")
        and u["source"] == "vgin_city" and not u["place_names"]
        and len(u["addresses"]) == 1
        and re.match(r"^\d+ [A-Za-z]+ (Street|Avenue|Road)$", u["addresses"][0])
        and 55 <= u["area_m2"] <= 230 and u["mass"]["height_m"] >= 3.5
        and k in plans and k in rows and rows[k]["zone"] == "playable"
    ]
    audit, _, _ = S.screen(units, plans, rows, groups, aliases, set(), eligible)
    pool = [k for k in eligible if not audit[k]["exclusions"]]
    strata, street_count, ids = Counter(), Counter(), []
    for key in sorted(pool, key=order):
        u = units[key]
        street = u["addresses"][0].partition(" ")[-1]
        group = stratum(u)
        if strata[group] < 5 and street_count[street] < 2:
            ids.append(key)
            strata[group] += 1
            street_count[street] += 1
    S.require(len(ids) == 20, "Insufficient coverage for held sample")
    S.screen(units, plans, rows, groups, aliases, set(ids))
    streets = S.inventory.street_index(S.read(S.ROADS, pins)["links"])
    result = []
    for n, key in enumerate(ids, 1):
        u = units[key]
        ticket = S.inventory.ticket(key, u, plans[key], streets)
        addr = u["addresses"][0]
        result.append(dict(
            ref=f"N{n:02d}", id=key, address=addr, stratum=stratum(u),
            pin_latlon=ticket["pin_latlon"], view=view(ticket, addr, streets),
            auxiliary_ids=audit[key]["auxiliary_ids"],
        ))
    return dict(
        date_utc="2026-12-28", screened=len(eligible), pool=len(pool),
        strata=dict(sorted(Counter(stratum(units[k]) for k in pool).items())),
        method="Five per size and outline group, at most two per street, SHA256 order. "
               "Reserve none. Single-address house-scale proxies, not confirmed uses.",
        sources="VGIN 2026 Q4 outlines and Q3 roads (CC0), USGS 3DEP 2022-12-27, "
                "US NAD 2026-09-30 via Overture (public domain). "
                "Overture Places 2026-11-18 used for local screening only.",
        pins={key: pins[key] for key in (S.sample.REFS, S.BASE + "plan.json", S.ROADS)},
        sites=result,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lock", action="store_true")
    chosen = draw()
    if parser.parse_args().lock:
        with LOCK.open("x", encoding="utf8") as handle:
            json.dump(chosen, handle, indent=2)
            handle.write("\n")
    S.require(chosen == json.loads(LOCK.read_bytes()), "M8 selection changed")
    print(len(chosen["sites"]), "verified from", chosen["pool"], "eligible")
