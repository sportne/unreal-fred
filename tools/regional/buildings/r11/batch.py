"""R11C offline batch. Keep every locked ID and the previous installed representation.

Run from the project root with inventory.py's environment and NumPy. --ids takes
an ordered JSON list, an ID-keyed object or a selection.json with 'selected'.
--one and --identity are optional ID-keyed files in R11B format. Use a fresh
directory under Saved/regional-rollout/R11 for --out. To repeat a run, supply
--replay <previous directory> and a new --out. No saved scene is an input.
"""

import argparse
import json
from collections import Counter
from copy import deepcopy
from pathlib import Path
from time import perf_counter

import observation
from experiment import MAX_RADIUS, np, sample_sites, sh
from inspect_fit import axes, stock
from inventory import BASE, INVENTORY, INVENTORY_SHA, ROLLOUT, ROOT, read, require
from porch_front import check_coverage

STUDIES = ROLLOUT / "R11"
# Bind observer coordinates and numbered walls to the frozen inventory generation.
TICKETS = "Saved/regional-rollout/R11/queue/tickets.json"
TICKETS_SHA = "8d30c6fd1f11dbae2c7c1d05b568b2639a712180d1d71d9246bf376fa0ab4551"
TILES = {"T_C1", "T_C2", "T_C320"}  # experiment.terrain()
RESERVED = {"protected mixed batch", "R3 held", "R3 walk"}
# Earlier D/B and Sophia edits own their whole near mesh. Ordinary R3a
# installations in other batches are protected individually by stable ID.
PROTECTED_BATCHES = {f"SM_Regional02_{n}" for n in ("0122", "0123", "0149", "0201")}
SINGLETON = "SM_Regional02_0166"
EMPTY_BATCH = "replacement would empty batch 0166"
DATA_ERRORS = (
    KeyError,
    IndexError,
    ValueError,
    TypeError,
    AttributeError,
    ArithmeticError,
    OSError,
    sh.errors.GEOSException,
    np.linalg.LinAlgError,
)


def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"Duplicate JSON key {key}")
        result[key] = value
    return result


def load(path):
    value = json.loads(path.read_bytes(), object_pairs_hook=unique)
    # json.loads also admits +/-Infinity, NaN and overflowing numbers.
    json.dumps(value, allow_nan=False)
    return value


def request(ids, one=None, identity=None):
    keys = load(ids)
    if isinstance(keys, dict):
        keys = keys.get("selected", list(keys))
    require(
        isinstance(keys, list) and all(isinstance(k, str) and k for k in keys),
        "Invalid ID list",
    )
    require(len(set(keys)) == len(keys), "Duplicate stable ID in lock")
    data = {"ids": keys, "warnings": []}
    for name, path in (("one", one), ("identity", identity)):
        rows = {}
        if path:
            try:
                loaded = load(path)
                require(isinstance(loaded, dict), "Expected an ID-keyed object")
                extra = loaded.keys() - set(keys)
                if extra:
                    data["warnings"].append(f"{name}: ignored {len(extra)} IDs outside lock")
                rows = {k: loaded[k] for k in keys if k in loaded}
            except DATA_ERRORS as exc:
                data["warnings"].append(f"{name} unavailable: {exc}")
        data[name] = rows
    return data


def reject(row, reason):
    row.update(
        disposition="hold",
        reason=reason,
        integration_hold=EMPTY_BATCH if row.get("batch") == SINGLETON else reason,
    )


def exclusion(row):
    if not row:
        return "unknown inventory ID"
    if row["status"] != "fallback" or row["reason"] in RESERVED:
        return f"protected: {row['status']} / {row['reason']}"
    if row.get("batch") in PROTECTED_BATCHES:
        return f"protected authored batch: {row['batch']}"
    if not row["candidate"]:
        return f"outside candidate inventory: {row['reason']}"
    if row["zone"] not in {"playable", "scenery200"}:
        return "outside R11 priority zones"


def gather(reviews, warnings):
    """Read the authoritative inventory even for IDs absent from the observer queue."""
    if not reviews:
        return {}, {}
    pins = json.loads((ROOT / "Art/World/R3a/evidence.json").read_bytes())["pins"]
    raw = read(INVENTORY, {INVENTORY: INVENTORY_SHA})
    selected = {k for k, row in raw.items() if row["status"] == "selected"}
    installed = json.loads((ROOT / "Art/World/R3a/recipes.json").read_bytes())
    require(
        len(selected) == 240 and selected == installed.keys(),
        "Changed R3a installations",
    )
    pending = []
    for k, row in reviews.items():
        old = raw.get(k, {})
        row.update(
            {
                f: old.get(f)
                for f in (
                    "status",
                    "source",
                    "tier",
                    "candidate",
                    "batch",
                    "center",
                    "zone",
                    "parent",
                )
            }
        )
        row["old_reason"] = old.get("reason")
        reason = exclusion(old)
        if reason:
            reject(row, reason)
        else:
            pending.append(k)
    if not pending:
        return {}, {}
    try:
        queue = read(TICKETS, {TICKETS: TICKETS_SHA})
    except DATA_ERRORS as exc:
        warnings.append(f"Observer queue unavailable: {exc}")
        queue = {}
    plans = {p["id"]: p for p in read(BASE + "plan.json", pins)["buildings"]}
    ids = []
    for k in pending:
        row = reviews[k]
        plan = plans.get(k, {})
        tile = row["tile"] = plan.get("context", {}).get("tile")
        if not plan or plan["context"]["source"] != row["source"]:
            reject(row, "missing or mismatched regional02 plan")
        elif tile not in TILES:
            reject(row, "outside sampled terrain tiles")
        elif not plan.get("footprint"):
            reject(row, "minimum shell without indexed walls")
        else:
            ids.append(k)
    records = sample_sites(plans, ids, pins, radius=MAX_RADIUS) if ids else {}
    for k, site in records.items():
        # Remove experiment.sample_sites' two hand-colored Amelia controls.
        site["plan"] = plans[k]
    return records, {k: queue[k] for k in pending if k in queue}


def describe(ticket, raw, identity):
    try:
        cue = observation.parse(ticket, raw, identity)
    except DATA_ERRORS as exc:
        cue = observation.parse(ticket)
        cue["review"]["issues"].append(f"malformed evidence: {exc}")
        cue["review"]["status"] = "rejected"
    if raw is not None and not isinstance(raw, dict):
        cue["review"]["issues"].append("malformed observation")
        cue["review"]["status"] = "rejected"
    if identity is not None and (
        not isinstance(identity, dict) or identity.get("id") != ticket["id"]
    ):
        cue["review"]["issues"].append("malformed or mismatched identity")
    return cue


def approach(site, entry):
    """Follow the chosen opening and stair, extending to the street only for road plans."""
    plan = site["plan"]
    ring, i = np.asarray(plan["footprint"], dtype=float), plan["front"]
    u = ring[(i + 1) % len(ring)] - ring[i]
    u /= np.linalg.norm(u)
    v = np.array([-u[1], u[0]])
    start = ring[i] + u * entry["door_u"]
    points = [start + v * entry[field] for field in ("door_y", "toe_y")]
    if plan["access"]["mode"] == "road":
        points.append(plan["access"]["destination"])
    path = sh.LineString(points).buffer(0.55, cap_style="flat")
    require(not path.is_empty, "empty fitted approach")
    check_coverage(site, path)
    return path


def projected_solids(rows):
    """Conservative plan check, including elevated solids. No claim of 3D clearance."""
    for p in rows:
        if p["solid"]:
            points = stock()[p["mesh"]].reshape(-1, 3) * p["scale"] @ axes(p) + p["loc"]
            yield sh.MultiPoint(points[:, :2]).convex_hull


def conflicts(drafts):
    """Find solid parts outside ordinary mapped outlines, such as neighboring steps."""
    owners, solids = [], []
    for k, d in drafts.items():
        for poly in d["solids"]:
            owners.append(k)
            solids.append(poly)
    tree = sh.STRtree(solids)
    blocked = {}
    for k, d in drafts.items():
        hits = tree.query(d["path"], predicate="intersects")
        others = sorted({owners[i] for i in hits} - {k})
        if others:
            blocked[k] = others
    return blocked


def draft(site, result):
    """Reject incomplete results before exposing any row to Blender."""
    require(
        result["stage"] == "visual review" and not result["issues"],
        "; ".join(result["issues"]) or "fit held",
    )
    plan, rows = result.get("plan", site["plan"]), result["placements"]
    k = site["plan"]["id"]
    checks = result["checks"]
    require(
        plan["id"] == k
        and plan["footprint"] == site["plan"]["footprint"]
        and not checks["issues"]
        and checks["doors"] == 1
        and checks["windows"] > 0
        and rows
        and len({p["id"] for p in rows}) == len(rows)
        and all(p["site"] == k and p["id"].startswith(k + "/") for p in rows),
        "invalid draft or placement ownership",
    )
    require(
        result["audit"]["maturity"] in (2, 3) and checks["triangles"] > 0,
        "incomplete fit report",
    )
    json.dumps(result, allow_nan=False)
    actual = dict(site, plan=plan)
    return {
        "inputs": actual,
        "results": {f: v for f, v in result.items() if f not in ("placements", "plan")},
        "placements": rows,
        "solids": list(projected_solids(rows)),
        "path": approach(actual, result["entry"]),
    }


def paired(records, cues, reviews, timing, fit):
    base, revised = {}, {}
    for k, site in records.items():
        row = reviews[k]
        start = perf_counter()
        try:
            require(site["xyz"], "missing roof returns")
            require(site["neighbor_radius_m"] == MAX_RADIUS, "incomplete neighbor coverage")
            original = fit(site)
            if original["stage"] == "held":
                row["audit"] = original["audit"]
                row["issues"].extend(original["issues"])
            base[k] = draft(site, original)
        except DATA_ERRORS as exc:
            reject(row, f"geometry: {exc}")
            continue
        finally:
            timing[k] = {"base_s": perf_counter() - start}
        start = perf_counter()
        revised[k] = base[k]
        if k in cues and cues[k]["review"]["status"] == "observed":
            try:
                result = fit(site, cues[k], baseline=deepcopy(original))
                revised[k] = draft(site, result)
            except DATA_ERRORS as exc:
                row["issues"].append(f"retained base after failed revision: {exc}")
        timing[k]["revised_s"] = perf_counter() - start

    # A fitted stair can project into an adjacent approach even if both mapped
    # footprints were clear. Hold both conflicting baseline drafts. For a new
    # conflict, restore the implicated updates, then check the actual mix again.
    for k, others in conflicts(base).items():
        for key in (k, *others):
            reject(reviews[key], f"fitted approach conflict: {k} with {', '.join(others)}")
            base.pop(key, None)
            revised.pop(key, None)
    while blocked := conflicts(revised):
        affected = set(blocked).union(*blocked.values())
        changed = [k for k in affected if revised[k] is not base[k]]
        require(changed, "baseline approach conflict unresolved")
        for k in changed:
            revised[k] = base[k]
            reviews[k]["issues"].append(
                f"retained base after fitted approach conflict: {sorted(affected)}"
            )
    return base, revised


def export(drafts):
    out = {"inputs": {}, "results": {}, "placements": []}
    for k, d in drafts.items():
        out["inputs"][k] = d["inputs"]
        out["results"][k] = d["results"]
        out["placements"].extend(d["placements"])
    rows = out["placements"]
    require(len({p["id"] for p in rows}) == len(rows), "duplicate placement ID")
    return out


def run(data, fit):
    start = perf_counter()
    reviews = {k: {"id": k, "issues": [], "accepted": False} for k in data["ids"]}
    warnings = list(data["warnings"])
    try:
        records, tickets = gather(reviews, warnings)
    except DATA_ERRORS as exc:
        warnings.append(f"Source data unavailable: {exc}")
        records, tickets = {}, {}
    cues = {}
    for k, row in reviews.items():
        if k in tickets:
            cue = describe(tickets[k], data["one"].get(k), data["identity"].get(k))
            cues[k] = cue
            row["observation"] = cue["review"]["status"]
            row["issues"].extend(cue["review"]["issues"])
        elif k in records:
            row["issues"].append("missing observer ticket")
        elif "disposition" not in row:
            reject(row, "source data unavailable")
    mid = perf_counter()
    times = {}
    base, revised = paired(records, cues, reviews, times, fit)
    for k, d in revised.items():
        plan, r = d["inputs"]["plan"], d["results"]
        entrance = r["audit"].get("entrance", {})
        route = entrance.get("route", "unverified")
        flags = list(r["checks"].get("warnings", [])) + entrance.get("reasons", [])
        if route != "clear in plan":
            flags.append("street route unverified")
        else:
            route = "clear against mapped footprints and trial solids only"
        reviews[k].update(
            disposition="review",
            reason="estimate pending independent review",
            audit=r["audit"],
            changed=d["placements"] != base[k]["placements"],
            front=plan["front"],
            warnings=flags,
            route=route,
            route_limit="R11E must check installed geometry including R3a stairs and landings",
            integration_hold=EMPTY_BATCH if reviews[k].get("batch") == SINGLETON else None,
            approach="street in plan" if plan["access"]["mode"] == "road" else "yard only",
            placements=len(d["placements"]),
            triangles=r["checks"]["triangles"],
        )
    require(list(reviews) == data["ids"] and base.keys() == revised.keys(), "changed lock")
    summary = {
        "attempted": len(reviews),
        "review": len(revised),
        "hold": len(reviews) - len(revised),
        "changed": sum(bool(r.get("changed")) for r in reviews.values()),
        "accepted": 0,
        "warnings": warnings,
        "reasons": Counter(r["reason"] for r in reviews.values()),
        "observations": Counter(r.get("observation", "no ticket") for r in reviews.values()),
        "maturity": Counter(str(d["results"]["audit"]["maturity"]) for d in revised.values()),
    }
    outputs = {
        "request": data,
        "observations": cues,
        "review": reviews,
        "summary": summary,
    }
    for name, drafts in (("base", base), ("revised", revised)):
        outputs.update({f"{name}/{f}": value for f, value in export(drafts).items()})
    end = perf_counter()
    outputs["timing"] = {
        "sources_s": mid - start,
        "assembly_and_checks_s": end - mid,
        "sites": times,
    }
    return outputs


def save(out, outputs, replay=None):
    require(
        STUDIES.resolve() in out.resolve().parents,
        "Output must be under Saved/regional-rollout/R11",
    )
    encoded = {
        name + ".json": json.dumps(value, allow_nan=False, separators=(",", ":")).encode()
        for name, value in outputs.items()
    }
    if replay:
        for name, content in encoded.items():
            if name != "timing.json":
                require((replay / name).read_bytes() == content, f"Replay changed {name}")
    out.mkdir(parents=True, exist_ok=False)
    for name, content in encoded.items():
        path = out / name
        path.parent.mkdir(exist_ok=True)
        with path.open("xb") as stream:
            stream.write(content)


def main():
    from batch_fit import fit

    parser = argparse.ArgumentParser(description=__doc__)
    for opt in ("ids", "one", "identity", "replay", "out"):
        parser.add_argument("--" + opt, type=Path, required=opt == "out")
    args = parser.parse_args()
    require(not args.out.exists(), "Preserve existing output")
    if args.ids:
        data = request(args.ids, args.one, args.identity)
    else:
        require(args.replay and not (args.one or args.identity), "Supply --ids or --replay")
        data = load(args.replay / "request.json")
    outputs = run(data, fit)
    save(args.out, outputs, args.replay)
    print(json.dumps(outputs["summary"], indent=2))
    if args.replay:
        print("Replay matched all outputs except timings")


if __name__ == "__main__":
    main()
