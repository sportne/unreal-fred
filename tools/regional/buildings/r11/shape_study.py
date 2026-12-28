"""Isolated R11 corrections from structured observations, graded plans and LiDAR."""

import json
import sys
from copy import deepcopy
from functools import lru_cache
from pathlib import Path

from experiment import OUT, ROOT, grade, local_site, np, residuals, sh, shape

# isort: split
from assembly import assemble
from facade_parts import adapt
from facade_rules import classify
from followup import infer_shared
from inspect_fit import inspect_fit
from inventory import BASE, read, require
from roof_check import returns

FOLDER = OUT.parent / "shape"
PRIOR = OUT.parent / "eight/assisted"
HERE = Path(__file__).parent


def load(p):
    return json.loads(p.read_bytes())


@lru_cache(maxsize=1)
def context():
    pins = load(ROOT / "Art/World/R3a/evidence.json")["pins"]
    roads = read("Saved/roads6/plan/region.json", pins)["links"]
    plans = read(BASE + "plan.json", pins)["buildings"]
    return roads, plans


def attach_front(record, cue):
    """For a yard entry only, test whether a mapped low block is a documented porch."""
    p = record["plan"]
    if p["access"]["mode"] != "yard" or not cue.get("street") or not cue["porch"]:
        return record, {}, cue
    roads, plans = context()
    ring = np.asarray(p["footprint"])
    options = []
    for i, start in enumerate(ring):
        vec = ring[(i + 1) % len(ring)] - start
        w = np.linalg.norm(vec)
        if w < 3:
            continue
        mid = start + vec / 2
        normal = np.array([vec[1], -vec[0]]) / w
        for key, t in roads.items():
            if t["name"] != cue["street"]:
                continue
            street = sh.LineString(t["xy"])
            dest = np.array(street.interpolate(street.project(sh.Point(mid))).coords[0])
            d = np.linalg.norm(dest - mid)
            if 0 < d < 25 and (dest - mid) @ normal > 0.93 * d:
                options.append(
                    (d, i, key, mid, mid + (dest - mid) * (1 - t["width"] / 2 / d), w, normal)
                )
    if not options:
        raise ValueError("no matching street")
    _, i, key, mid, dest, w, normal = min(options, key=lambda x: x[0])
    polygon = sh.Polygon(ring)
    if i == p["front"]:
        return record, {}, cue
    along = np.array([-normal[1], normal[0]])
    neighbors = shape(record["neighbors"])
    candidates = []
    for b in plans:
        if b["id"] == p["id"] or "footprint" not in b:
            continue
        coords = np.array(b["footprint"]) - mid
        if np.linalg.norm(coords[0]) > w + 4:
            continue
        lo, hi = np.min(coords @ normal), np.max(coords @ normal)
        span = np.ptp(coords @ along)
        if abs(lo) > 0.15 or not 1.35 <= hi <= 3.35 or not 0.80 <= span / w <= 1.10:
            continue
        poly = sh.Polygon(b["footprint"])
        if (
            poly.distance(polygon) > 0.10
            or abs((coords @ along).mean()) > 0.15 * w
            or poly.area < 0.86 * span * (hi - lo)
            or poly.difference(neighbors).area > 0.01
        ):
            continue
        candidates.append((b, poly))
    if len(candidates) != 1:
        raise ValueError("ambiguous porch outline")
    b, poly = candidates[0]
    hits = returns({b["id"]: b})
    z = hits[sh.contains_xy(poly.buffer(-0.12), hits[:, 0], hits[:, 1]), 2] - p["ground"]
    if len(z) < 10 or not 2.6 <= np.median(z) <= 4.8 or np.percentile(z, 80) > 5:
        raise ValueError("porch height unsupported")
    depth = round(poly.area / w - 0.10, 2)
    route = float(np.linalg.norm(dest - mid))
    if route < depth + 2.9:
        raise ValueError("no street approach")
    access = {
        "mode": "road",
        "destination": dest.tolist(),
        "door": mid.tolist(),
        "road": cue["street"],
        "road_id": key,
        "distance": route,
    }
    plan = dict(p, front=i, suppress=[j for j in p["suppress"] if j != i], access=access)
    note = {
        "attached": b["id"],
        "front": i,
        "median_height": round(float(np.median(z)), 2),
        "samples": len(z),
        "depth": depth,
    }
    return (
        dict(record, plan=plan, neighbors=sh.geometry.mapping(neighbors.difference(poly))),
        note,
        dict(cue, porch_depth=depth, attached=b["id"]),
    )


def levels(mass, cue, deck):
    result = deepcopy(mass)
    count = cue["levels"]
    require(type(count) is int and 1 <= count <= 4, "unsupported levels")
    # Bound floor spacing using the actual entry deck, keeping measured eaves where credible.
    low = 2.92 if cue["porch"] else 2.7
    high = 4.5 if cue["roof"] == "flat" else 4.05
    spacing = (mass["eave"] - deck) / count
    if spacing < low or spacing > high:
        spacing = 3.26 if spacing < 2.35 else max(low, min(high, spacing))
    top = round(deck + count * spacing, 3)
    delta = top - mass["eave"]
    for spec in result["roofs"]:
        spec.update(eave=top, peak=round(spec["peak"] + delta, 3))
    result.update(levels=count, eave=top, peak=max(q["peak"] for q in result["roofs"]))
    return result


def propose(record, r, cue, evidence, stage, adjust=(0, 1), attached=None):
    revised = stage in ("pass2", "pass3")
    rec, note, cue = attached or attach_front(record, cue)
    note = dict(note)
    g, o = local_site(rec)
    p = rec["plan"]
    source = infer_shared(p, rec["xyz"], o) if note else r["mass"]
    mass = levels(source, cue, float(g([(0, 0)])[0] + 0.32) if note else r["entry"]["deck"])
    if revised and cue.get("rear_gable"):
        mass["eave"] = max(mass["eave"] - 0.2, p["ground"] + 0.4 + 2.81 * mass["levels"])
    if stage != "level":
        from shape_roofs import refine

        mass, note["pitch_notes"] = refine(rec, mass, cue, adjust)
        if adjust != (0, 1):
            note["fit_adjustment"] = adjust
    rows, entry = assemble(
        dict(p, siding=r["entry"]["finish"]),
        mass,
        g,
        o,
        xyz=rec["xyz"],
        front_bays=cue.get("front_bays") if revised else None,
        raised=revised and cue.get("raised", False),
    )
    if revised:
        from shape_detail import street_rhythm
        from shape_roofs import lower_rear

        if cue.get("lower_rear"):
            wing = lower_rear(rec, mass, g, o, rows, entry)
            if wing:
                rows, entry = wing
            note["lower_rear"] = bool(wing)
        if cue.get("upper_bays"):
            rows = street_rhythm(rec, rows, cue["upper_bays"])
        if stage == "pass3" and cue.get("left_group"):
            rows = street_rhythm(rec, rows, None, True)
        if stage == "pass3" and cue.get("light_roof"):
            rows = [
                dict(x, overrides={"trim": "cream"})
                if "/roof/" in x["id"] and x["id"].endswith("/cap")
                else x
                for x in rows
            ]
    trial = dict(r, mass=mass, entry=entry)
    choice = classify(rec, trial, evidence)
    if choice["type"] == "shop":
        rows, info = adapt(rec, trial, rows, choice)
        if info["fallback"]:
            raise ValueError(info["fallback"])
        rows = [x for x in rows if x["mesh"] != "r9_hood"]
    if stage not in ("level", "roof") and (cue["porch"] or (revised and cue.get("canopy"))):
        from shape_porch import add_porch

        rows, entry, note["porch"] = add_porch(
            rec, trial, rows, cue if revised else dict(cue, raised=False)
        )
        if note.get("attached") and note["porch"]["status"] != "added":
            raise ValueError("attached porch failed, retain previous lot and entry")
    if revised:
        from shape_detail import accents
        from shape_roofs import finish

        rows = finish(accents(rec, mass, entry, rows, cue), cue)
        if cue.get("dormer") or (stage == "pass3" and cue.get("attic_pair")):
            from shape_dormer import add_dormer

            rows, note["dormer"] = add_dormer(rec, trial, rows, cue)
    checks = inspect_fit(rows, shape(rec["neighbors"]), grade)
    if checks["issues"] or checks["warnings"]:
        raise ValueError((checks["issues"], checks["warnings"]))
    trial.update(checks=checks, entry=dict(entry, windows=checks["windows"]))
    return rec, trial, rows, note


def select_fit(record, r, cue, evidence, stage):
    """Compare bounded variants on the same points, keeping all requested features."""
    attached = attach_front(record, cue)
    first = propose(record, r, cue, evidence, stage, attached=attached)
    if stage != "pass3" or cue["roof"] == "flat" or cue.get("lower_rear"):
        return first
    best = first

    def measure(parts):
        e, _ = residuals(record, {"initial": first[2], "candidate": parts})
        return float(np.median(e["candidate"])), len(e["candidate"])

    score, n = measure(first[2])
    if n < 30:
        return first
    initial = score
    mass = first[1]["mass"]
    deck = first[1]["entry"]["deck"]
    for dz in (0, -0.2, 0.2, 0.4, 0.6, 0.8, -0.4):
        spacing = (mass["eave"] + dz - deck) / mass["levels"]
        if not (2.72 <= spacing <= 4.05):
            continue
        for factor in (1, 0.84, 1.16, 0.72, 1.28):
            if not dz and factor == 1:
                continue
            try:
                proposal = propose(record, r, cue, evidence, stage, (dz, factor), attached)
            except ValueError:
                continue
            if any(proposal[3].get(x, {}).get("status") == "held" for x in ("dormer", "porch")):
                continue
            error, hits = measure(proposal[2])
            penalty = 0.05 * abs(dz) + 0.15 * abs(1 - factor)
            if hits == n and error + penalty < score:
                best, score = proposal, error + penalty
    best[3]["initial_error_m"] = round(initial, 3)
    return best


def evaluate(stage, *, prior=PRIOR, cues=None, refs=None):
    if cues is None:
        cues = load(HERE / "shape_cues.json")
    if refs is None:
        refs = load(HERE / "holdout_evidence.json")
    a, r, old = [load(prior / (x + ".json")) for x in ["inputs", "results", "placements"]]
    require(set(a) == set(r) == set(cues) == set(refs), "cohort mismatch")
    inputs = {}
    results = {}
    rows = []
    audit = {}
    for k in a:
        original = [p for p in old if p["site"] == k]
        try:
            rec, t, parts, note = select_fit(a[k], r[k], cues[k], refs[k], stage)
        except ValueError as ex:
            rec, t, parts, note = a[k], r[k], original, {"held": str(ex)}
        err, total = residuals(a[k], {"previous": original, "corrected": parts})
        t["median_error_m"] = {
            key: round(float(np.median(e)), 3) if len(e) else None for key, e in err.items()
        }
        t["median_error_m"].update(samples=len(err["corrected"]), total=total)
        note.update(changed=json.dumps(parts, sort_keys=True) != json.dumps(original, sort_keys=True))
        inputs[k] = rec
        results[k] = t
        rows.extend(parts)
        audit[k] = note
    return {"inputs": inputs, "results": results, "placements": rows, "audit": audit}


if __name__ == "__main__":
    stage = sys.argv[1]
    require(stage in ("level", "roof", "pass1", "pass2", "pass3"), "unknown stage")
    target = FOLDER / stage
    require(not (target / "Automatic.blend").exists(), "Keep saved study intact")
    output = evaluate(stage)
    target.mkdir(exist_ok=True, parents=True)
    for name, data in output.items():
        (target / (name + ".json")).write_text(json.dumps(data, allow_nan=False, separators=(",", ":")))
    for k, v in output["audit"].items():
        print(k, v)
