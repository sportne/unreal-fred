"""List R12 regional owners and freeze named, independently reusable selections offline."""

import argparse
from collections import Counter
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from rehearsal import selection as M9
from transfer import selection as S
from transfer.selection import ROOT, read, require, sh

PROFILE = os.environ.get("FRED_NEIGHBORHOOD", "R12A")
require(PROFILE in ("R12A", "R12B", "R12C"), "Unknown FRED_NEIGHBORHOOD")
HOME = S.ROLLOUT / PROFILE
require(HOME.resolve() == HOME, "Redirected neighborhood folder")
OUT = HOME / "inventory"
TRIAL_LOCKS = S.ROLLOUT / "R12A/inventory"
TRIAL_IDS_SHA = "664e1bac5d2cb369d9c6b2b0099e0ea9dc4d901da87ebae7e12cf64c2d6a8ea2"
ZONES = ("playable", "scenery200")
B = S.sample.batch


def safe_name(name):
    require(re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,39}", name) and
            not re.fullmatch("CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9]", name.upper()),
            "Unsafe batch name")
    return name


def protected(row):
    return (row["status"] != "fallback" or row["reason"] in B.RESERVED
            or row["batch"] in B.PROTECTED_BATCHES or row["batch"] == B.SINGLETON)


def trial_ids():
    """Exclude every R12A selection, including holds and reversals."""
    trials = B.load(HERE / "trial.json")
    groups = {name: trial["ids"] for name, trial in trials.items()}
    compact = json.dumps(groups, sort_keys=True).encode()
    require(sha256(compact).hexdigest() == TRIAL_IDS_SHA, "Changed R12A exclusions")
    for name, trial in trials.items():
        try:
            raw = (TRIAL_LOCKS / safe_name(name) / "batch.json").read_bytes()
        except FileNotFoundError:
            continue
        require(sha256(raw).hexdigest() == trial["batch_sha256"], "Changed R12A batch " + name)
        require([site["id"] for site in json.loads(raw)["sites"]] == groups[name],
                "Conflicting R12A IDs " + name)
    ids = set().union(*groups.values())
    require(len(ids) == 24, "Incomplete R12A exclusions")
    return ids


def address_keys(values):
    suffixes = {"ct": "court", "cir": "circle", "dr": "drive", "ln": "lane",
                "hwy": "highway", "pkwy": "parkway"}
    keys = set()
    for alias in S.aliases(values):
        street, sep, suffix = alias.rpartition(" ")
        keys.add(street + sep + suffixes.get(suffix, suffix))
    return keys


def role(unit):
    if unit["kind"] == "part":
        return "part"
    require(unit["kind"] == "building" and not unit.get("parent"), "Unexpected regional unit")
    return "possible accessory" if M9.accessory(unit) else "principal"


class Inventory:
    def __init__(self):
        pins = json.loads((ROOT / "Art/World/R3a/evidence.json").read_bytes())["pins"]
        self.pins = {k: pins[k] for k in (S.sample.REFS, S.ROADS, S.INDEX)}
        self.pins.update({S.INVENTORY: S.INVENTORY_SHA, B.TICKETS: B.TICKETS_SHA})
        raw = read(S.sample.REFS, self.pins)["units"]
        units = self.units = {u["id"].removeprefix("B:"): u for u in raw}
        require(len(raw) == len(units), "Duplicate reference ID")
        rows = self.rows = read(S.INVENTORY, self.pins)
        installed = json.loads((ROOT / "Art/World/R3a/recipes.json").read_bytes())
        require(installed.keys() == {k for k, r in rows.items() if r["status"] == "selected"},
                "Changed R3a installations")
        index = read(S.INDEX, self.pins)
        self.streets = S.inventory.street_index(read(S.ROADS, self.pins)["links"])
        prior, trials, self.screens, families = M9.exclusions(units, read(B.TICKETS, self.pins), rows)
        self.families = families
        owner, _ = S.families(units)
        names = self.names = {
            k: address_keys(a for i in family for a in units[i]["addresses"])
            for k, family in families.items()
        }
        references = Counter(a for keys in names.values() for a in keys)
        self.prior = {
            **trials, "earlier review or protected": prior,
            "M9/M10": M9.related(json.loads(M9.LOCK.read_bytes())["all_units"], owner, names),
        }
        if PROFILE in ("R12B", "R12C"):
            self.prior["R12A"] = M9.related(trial_ids(), owner, names)
        self.exposed = set().union(*self.prior.values(), *self.screens.values())
        reserved = M9.related({k for k, row in rows.items() if protected(row)}, owner, names)
        square = json.loads((ROOT / "data/market-square.geojson").read_bytes())["features"][0]
        center = sh.Polygon([
            S.inventory.WGS.transform(*pt, direction="INVERSE")
            for pt in square["geometry"]["coordinates"][0]
        ]).centroid
        self.records = {}
        for k, r in rows.items():
            if r["zone"] not in ZONES:
                continue
            u = units[k]
            kind = role(u)
            near = index.get(k, {})
            hold = None
            if kind != "principal":
                hold = kind
            elif k in reserved:
                hold = "protected" if protected(r) else "protected family or address"
            elif not near.get("near") or near["batch"] != r["batch"]:
                hold = "no matching near owner"
            elif not u["addresses"]:
                hold = "unknown address"
            elif not self.has_view(u):
                hold = "no named road within 120 m"
            flags = []
            if r["reason"] == "workshop proxy":
                flags.append(r["reason"])
            if len(u["addresses"]) != 1:
                flags.append("multiple addresses" if u["addresses"] else "no address")
            if u["place_names"]:
                flags.append("place tag")
            if any(references[a] > 1 for a in names[owner[k]]):
                flags.append("shared address")
            if any(units[i]["kind"] == "part" for i in families[owner[k]]):
                flags.append("linked parts")
            self.records[k] = dict(
                id=k, zone=r["zone"], batch=r["batch"], parent=owner[k], role=kind,
                status=r["status"], reason=r["reason"], candidate=r["candidate"],
                house_proxy=kind == "principal" and M9.house(u), area_m2=u["area_m2"],
                addresses=u["addresses"], address_keys=sorted(names[owner[k]]), centroid=u["centroid"],
                distance_m=round(center.distance(sh.Point(u["centroid"])), 3),
                flags=flags, hold=hold, prior_screen_or_trial=owner[k] in self.exposed,
            )
        self.order = sorted(self.records, key=lambda k: (self.records[k]["distance_m"], k))

    def has_view(self, unit):
        """M8 requires a centerline within 120 m of the round-tripped M9 pin."""
        roads = self.streets[0]
        outline = sh.Polygon(unit["footprint_local"])
        center = sh.maximum_inscribed_circle(outline, tolerance=.05).coords[0]
        gps = [round(c, 8) for c in S.inventory.WGS.transform(*center)]
        point = sh.Point(S.inventory.WGS.transform(*gps, direction="INVERSE"))
        return bool(len(roads.query(point, predicate="dwithin", distance=120)))

    def ticket(self, name, k):
        r = self.records.get(k)
        require(r and not r["hold"], "Ineligible regional owner " + k)
        entry = M9.ticket(k, self.units, self.families, self.streets, self.prior, self.screens)
        return dict(ref=name + "_" + k.split(":")[-1], **entry, batch=r["batch"],
                    zone=r["zone"], flags=r["flags"], address_keys=sorted(self.names[k]))


def validate_batches(batches, inventory=None):
    """Check the cumulative set against source data before surveying or staging it."""
    inv = inventory or Inventory()
    names, refs, ids, aliases = set(), set(), set(), set()
    for batch in batches:
        name = safe_name(batch["name"])
        require(name.lower() not in names and batch["sites"], "Duplicate or empty batch " + name)
        names.add(name.lower())
        require(batch["pins"] == inv.pins, "Changed source pins")
        for site in batch["sites"]:
            k = site["id"]
            require(site == inv.ticket(name, k), "Changed site " + k)
            require(site["ref"] not in refs and ids.isdisjoint(inv.families[k])
                    and aliases.isdisjoint(inv.names[k]), "Repeated owner or address " + k)
            refs.add(site["ref"])
            ids.update(inv.families[k])
            aliases.update(inv.names[k])


def write(path, data, *, lock=False):
    require(path.resolve() == path.absolute(), "Redirected inventory output")
    raw = (json.dumps(data, indent=2, allow_nan=False) + "\n").encode()
    path.parent.mkdir(parents=True, exist_ok=True)
    if lock and path.exists():
        require(path.read_bytes() == raw, f"Selection changed. Choose a new name for {path}")
    else:
        with path.open("xb" if lock else "wb") as f:
            f.write(raw)


def counts(records):
    totals = Counter()
    addresses = set()
    for r in records:
        totals["records"] += 1
        totals["active"] += r["status"] not in ("retired", "absorbed")
        totals[r["role"]] += 1
        totals["installed_r3a"] += r["status"] == "selected"
        totals["r3a_fallback_candidates"] += r["status"] == "fallback" and r["candidate"]
        if r["status"] == "fallback" and r["role"] == "principal":
            totals["fallback_principals"] += 1
            totals["r3a_fallback_principals"] += r["candidate"]
            totals["ordinary_proxy"] += r["house_proxy"]
            totals["ordinary_in_r3a_candidates"] += r["house_proxy"] and r["candidate"]
            totals["ordinary_workshop"] += r["house_proxy"] and r["reason"] == "workshop proxy"
            totals["ordinary_selectable"] += r["house_proxy"] and not r["hold"]
            totals["ordinary_protected"] += r["house_proxy"] and r["hold"] == "protected"
            totals["ordinary_related"] += r["house_proxy"] and r["hold"] == "protected family or address"
            totals["ordinary_no_view"] += r["house_proxy"] and r["hold"] == "no named road within 120 m"
            if r["house_proxy"] and not r["hold"] and addresses.isdisjoint(r["address_keys"]):
                totals["ordinary_disjoint"] += 1
                addresses.update(r["address_keys"])
    return dict(totals)


def summary(inv):
    results = json.loads((HERE.parent / "combinations/assessment.json").read_bytes())["sites"]
    block = json.loads(M9.LOCK.read_bytes())["sites"]
    ids = {r["ref"]: r["id"] for r in block if r["house_proxy"]}
    accepted = [inv.records[ids[ref]] for ref, s in results.items() if s["accept"] and s["ordinary"]]
    rows = [inv.records[k] for k in inv.order]
    return {
        "scope": "Primary R3a zone. Ordinary means M9 house proxy, use unverified.",
        **{z: counts(r for r in rows if r["zone"] == z) for z in ZONES},
        "combined": counts(rows),
        "secondary_scenery200_only": sum(r["zone"] == "remaining" and "scenery200" in r["zones"]
                                         for r in inv.rows.values()),
        "M10": dict(ordinary=len(ids), accepted=len(accepted),
                    accepted_outside_r3a_candidates=sum(not r["candidate"] for r in accepted),
                    accepted_workshop=sum(r["reason"] == "workshop proxy" for r in accepted)),
    }


def select(inv, args, previous):
    """Combine geographic filters. Explicit requests must all be satisfiable."""
    street = address_keys([args.street]) if args.street is not None else set()
    require(args.street is None or street, "Empty street filter")
    require(args.regional_batch is None or args.regional_batch.strip(), "Empty regional batch")
    if args.within is not None:
        require(math.isfinite(args.within) and args.within >= 0, "Invalid radius")
    if args.bounds:
        west, south, east, north = args.bounds
        require(all(map(math.isfinite, args.bounds)) and west <= east and south <= north,
                "Invalid bounds")
    keys = set(args.id)
    for address in args.address:
        target = address_keys([address])
        hits = [k for k, names in inv.names.items() if names & target]
        require(len(hits) == 1, f"Missing or ambiguous address {address}: {hits}")
        require(hits[0] in inv.records, f"Address outside priority zones: {address}")
        keys.add(hits[0])
    require(len(keys) == len(args.id) + len(args.address), "Repeated target")
    aliases = {a for b in previous for s in b["sites"] for a in s["address_keys"]}
    used = {s["id"] for b in previous for s in b["sites"]}
    sites = []
    for k in inv.order:
        r = inv.records[k]
        if r["hold"] or (keys and k not in keys) or k in used or inv.names[k] & aliases:
            continue
        if not args.all_principals and not r["house_proxy"]:
            continue
        if args.fresh and k in inv.exposed:
            continue
        if args.zone and r["zone"] != args.zone:
            continue
        if args.regional_batch and r["batch"] != args.regional_batch:
            continue
        if street and not any(a.partition(" ")[2] in street for a in inv.names[k]):
            continue
        if args.within is not None and r["distance_m"] > args.within:
            continue
        if args.bounds:
            x, y = r["centroid"]
            if not (west <= x <= east and south <= y <= north):
                continue
        sites.append(inv.ticket(args.name, k))
        aliases.update(inv.names[k])
        if len(sites) == args.limit:
            break
    missing = keys - {s["id"] for s in sites}
    require(not missing, f"Unavailable or conflicting targets: {sorted(missing)}")
    return dict(name=args.name, pins=inv.pins, sites=sites)


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--name", type=safe_name, help="Lock this batch. Omit to list inventory only.")
    p.add_argument("--after", type=safe_name, action="append", default=[],
                   help="Exclude previous named batch and check cumulative ownership. Repeatable.")
    p.add_argument("--id", action="append", default=[])
    p.add_argument("--address", action="append", default=[])
    p.add_argument("--zone", choices=ZONES)
    p.add_argument("--street")
    p.add_argument("--regional-batch")
    p.add_argument("--bounds", type=float, nargs=4, metavar=("W", "S", "E", "N"))
    p.add_argument("--within", type=float, help="Maximum distance from Market Square in metres")
    p.add_argument("--limit", type=int)
    p.add_argument("--fresh", action="store_true", help="Exclude earlier studies and screens")
    p.add_argument("--all-principals", action="store_true", help="Include non-ordinary targets")
    return p


def main():
    args = parser().parse_args()
    require(args.limit is None or args.limit > 0, "Limit must be positive")
    inv = Inventory()
    if not args.name:
        write(OUT / "records.json", [inv.records[k] for k in inv.order])
        result = summary(inv)
        write(OUT / "summary.json", result)
        print(result["combined"])
        return
    prior = [B.load(OUT / name / "batch.json") for name in args.after]
    batch = select(inv, args, prior)
    validate_batches([*prior, batch], inv)
    path = OUT / args.name / "batch.json"
    write(path, batch, lock=True)
    print(path, len(batch["sites"]), "principals")


if __name__ == "__main__":
    main()
