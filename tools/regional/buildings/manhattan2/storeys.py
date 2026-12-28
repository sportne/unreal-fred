"""Fit estimated wall levels between a fixed entrance deck and a roof.

Use before the roof and street treatments. The caller supplies a clean R11
draft and the original observation. All dimensions are local metres except
for absolute NAVD 88 elevations. Attic lights belong to the roof pass.
"""

import json
import re
from copy import deepcopy
from pathlib import Path

from sites import X, batch_fit, exp, load, local_tiles, np, require, sh

# isort: split
# sites locates the earlier R11 and D kit modules.
import assembly
import wings
from facade_parts import _at, _clearance, _local, _paint, _panels
from inspect_fit import inspect_fit, stock
from massing import _front_frame

LIBRARY = json.loads(Path(__file__).with_name("floor_examples.json").read_bytes())
FAMILIES = LIBRARY["families"]


def _description(obs):
    """Ignore neighboring landmarks when interpreting a small set of phrases."""
    note = (obs.get("note") or "").lower()
    return " ".join(
        re.split(r"\b(?:adjacent|neighbou?r\w*|next door|adjoining)\b", part)[0]
        for part in re.split(r"[.;]", note)
    )


def _choose(obs, entry, mass, width):
    """An uncertain roof level is different from two clear wall rows."""
    n = obs["stories"]
    require(type(n) is int and 1 <= n <= 3, "Missing or unsupported storey count")
    text = _description(obs)
    roof = (obs.get("roof") or "").lower()
    use = (obs.get("front_type") or "").lower()
    shop = "shop" in use or "commercial" in use
    uncertain = " ".join(obs.get("uncertain") or []).lower()
    height = mass["eave"] - entry["deck"]
    # Notes can describe an adjacent dormered building as a landmark.
    attic = "attic" in roof or "dormer" in roof or "plus attic" in text
    ambiguous = "versus attic" in uncertain or "versus roof" in uncertain
    if n == 2 and attic and ambiguous and height < 5.1 and mass["peak"] - mass["eave"] > 1.25:
        n = 1
    if n == 1:
        if attic:
            return n, "Shop with attic" if shop else "House with attic", True
        if "horizontal openings" in text or "horizontal windows" in text:
            return n, "Single level with high windows", False
        if shop:
            return n, "Single-storey shop", False
        return n, "Tall single level" if height > 4.3 else "Single-storey house", False
    if n == 3:
        require(shop, "No three-storey residential example")
        return n, "Shop with two upper floors", attic
    if shop:
        return (
            n,
            ("Tall shop with upper windows" if height >= 7.6 else "Shop with upper windows"),
            attic,
        )
    return n, ("Narrow two-storey house" if width < 8 else "Two-storey house"), attic


def _heights(height, count, recipe):
    """Share spare height, favoring the lower floor. Protect upper headroom."""
    require(
        height >= 2.55 * count and height <= (6.5 if count == 1 else 4.6 * count),
        "Wall height incompatible with storey count",
    )
    if count == 1:
        return [height]
    upper = max(2.55, (height - recipe["extra_ground"]) / count)
    return [height - (count - 1) * upper] + [upper] * (count - 1)


def _resize(record, draft, count, recipe):
    """Keep compatible eaves. Change only a confirmed short or attic wall."""
    mass, entry = draft["mass"], draft["entry"]
    height = mass["eave"] - entry["deck"]
    if count == entry["levels"]:
        return
    target = height
    if count == 1 and "attic_eave" in recipe and height > recipe["attic_eave"] + 0.45:
        target = recipe["attic_eave"]
    elif count > 1 and height < 2.55 * count:
        target = 2.55 * count + 0.30
        require(
            target - height < 1.1 and mass["peak"] > entry["deck"] + target + 0.35,
            "Additional full floor exceeds roof support",
        )
    mass["levels"] = count
    if target == height:
        return
    require(not entry.get("porch") and not entry.get("wing"), "Would change existing return")
    top = round(entry["deck"] + target, 3)
    for spec in mass["roofs"]:
        peak = top + 0.15 if spec["kind"] == "flat" else max(top + 0.32, spec["peak"])
        spec.update(eave=top, peak=round(peak, 3), support=0, samples=0, fallback=True)
    mass.update(
        eave=top,
        peak=max(r["peak"] for r in mass["roofs"]),
        roof_basis="Eave adjusted for full wall levels. Roof fit pending.",
    )
    grade, obstacles = exp.local_site(record)
    rows, fitted = assembly.assemble(record["plan"], mass, grade, obstacles)
    require(fitted["roof_boxes"] == entry["roof_boxes"], "Unexpected change of plan")
    # Hold the entry treatment fixed for the subsequent house or shop rules.
    rows = [p for p in rows if p["mesh"] != "r9_hood"]
    rows.extend(p for p in draft["placements"] if p["mesh"] == "r9_hood")
    draft["placements"] = batch_fit.loadable(rows)


def _rear(record, draft):
    """Look for a sustained step down across the back of a simple high range."""
    mass, entry = draft["mass"], draft["entry"]
    if (
        entry["levels"] != 2
        or mass["levels"] != 2
        or entry.get("wing")
        or entry.get("porch")
        or len(mass.get("boxes", [])) != 1
        or not record.get("xyz")
    ):
        return
    left, start, right, end = mass["boxes"][0]
    origin, frame, _, source = _front_frame(record["plan"])
    points = np.asarray(record["xyz"])
    xy = (points[:, :2] - origin) @ frame
    _, y = xy.T
    z = points[:, 2]
    core = sh.contains_xy(source.buffer(-0.28), *xy.T) & (z > entry["deck"] + 2.2)
    best = None
    for depth in np.arange(2, min(6, (end - start) * 0.35), 0.2):
        cut = round(float(end - depth), 3)
        rear = core & (y >= cut)
        high = core & (y < cut) & (y >= cut - 1.8) & (z > mass["eave"] - 0.35)
        if rear.sum() < 10 or high.sum() < 5:
            continue
        cap = min(float(np.median(z[rear])), entry["deck"] + 4.34)
        if not entry["deck"] + 2.80 <= cap < mass["eave"] - 1.25:
            continue
        supported = rear & (abs(z - cap) <= 0.45)
        hits, total = int(supported.sum()), int(rear.sum())
        if hits < max(9, total * 0.70):
            continue
        hull = sh.MultiPoint(xy[supported]).convex_hull
        ratio = hull.area / ((right - left) * depth)
        if ratio < 0.22 or hull.bounds[2] - hull.bounds[0] < 0.6 * (right - left):
            continue
        score = hits - 3 * (total - hits)
        if best is None or score > best[0]:
            spec = {
                "kind": "flat",
                "axis": "x",
                "eave": round(cap - 0.15, 3),
                "peak": round(cap, 3),
                "samples": total,
                "support": hits,
                "fallback": False,
                "ridge_fraction": 0.5,
            }
            best = score, cut, spec, round(float(ratio), 3)
    if best is None:
        return
    _, cut, roof, coverage = best
    main = dict(mass["roofs"][0], support=0, samples=0, fallback=True)
    boxes = [[left, start, right, cut], [left, cut, right, end]]
    split = dict(
        mass,
        boxes=boxes,
        roofs=[main, roof],
        roof_basis="Two levels in front. Lower rear cap estimated from 2022 3DEP.",
    )
    grade, obstacles = exp.local_site(record)
    plan = record["plan"]
    # The R11 wing fitter replaces the addition and cuts the common side
    # walls at the step. Its junction closes the whole end of the high body.
    rows, base = assembly.assemble(plan, split, grade, obstacles)
    addition = next(wings._additions(boxes), None)
    require(addition is not None, "No continuous rear junction")
    rows, levels = wings._build(plan, split, grade, obstacles, rows, base, addition, roof)
    errors, total = exp.residuals(record, {"old": draft["placements"], "new": rows})
    old, new = (errors[k] for k in ("old", "new"))
    require(
        len(new) == total
        and total > 0
        and np.median(new) <= np.median(old) + 0.05
        and np.minimum(new, 1.5).mean() < np.minimum(old, 1.5).mean(),
        "No overall gain from the rear step",
    )
    wing = {
        "index": 1,
        "levels": levels,
        "roof": roof,
        "samples": roof["samples"],
        "hits": roof["support"],
        "support_area_fraction": coverage,
        "depth_m": round(end - cut, 3),
    }
    return dict(
        draft,
        placements=batch_fit.loadable(rows),
        mass=split,
        entry=dict(entry, wing=wing, roof_specs=split["roofs"], roof_boxes=boxes),
    )


def _inserts(obs, family):
    """Borrow two local house details. Keep the leaf position and the glazed returns."""
    narrow = family == "Narrow two-storey house" and obs.get("porch") is True
    cottage = family == "House with attic"
    small = "regular small windows" in _description(obs)
    divided = (narrow and not small) or (cottage and "steep" in (obs.get("roof") or "").lower())
    leaf = None
    if narrow:
        leaf = "tall_porch" if small else "narrow_porch"
    elif cottage and obs.get("porch") and obs.get("railing"):
        leaf = "steps"
    finish = LIBRARY["inserts"][leaf].copy() if leaf else {}
    return ("fitted_window" if divided else "r9_sash"), finish


def _recut(record, draft, recipe, heights, obs, sash):
    """Cut complete new wall strips using the exact jamb and head of each sash."""
    rows = draft["placements"]
    clear = _clearance(record["plan"], rows, exp.shape(record["neighbors"]))
    (door,) = (p for p in rows if p["mesh"] == "fitted_door")
    walls = [p for p in rows if p["id"].endswith("/panel/0/0")]
    out = [p for p in rows if "/panel/" not in p["id"] and "/opening/" not in p["id"]]
    notes = _description(obs)
    # Both inserts have the same 1.12 x 1.65 m clear aperture. Their trim differs.
    half_trim, _, trim = stock()[sash].max((0, 1)).tolist()
    for wall in walls:
        root = wall["id"].split("/panel/")[0]
        panels = [p for p in rows if p["id"].startswith(root + "/panel/")]
        old = [p for p in rows if p["id"].startswith(root + "/opening/")]
        if not old:
            out.extend(panels)
            continue
        width = wall["scale"][0]
        total = max(_local(wall, p)[2] + p["scale"][2] for p in panels)
        wing = "/wing/wall/" in root
        floors = [total] if wing else heights
        design = FAMILIES["Lower rear wing"] if wing else recipe
        require(abs(sum(floors) - total) < 0.001, "Unexpected wall step")
        street = door in old
        cuts = [door] if street else []
        ground = [p for p in old if p["id"].endswith("_l0")]
        for level, height in enumerate(floors):
            w, h, sill = design["upper" if level else "ground"]
            if "small horizontal" not in notes and (
                "regular small windows" in notes
                or ("small rectangular windows" in notes and not street)
            ):
                w, h, sill = 0.94, 1.29, 0.98
                if level and height > 3.25:
                    # Keep a small, regular light but use some of the tall wall
                    # below a high shed front. Keep its sill well above the porch.
                    h = min(1.65, height * 0.46)
                    sill = min(1.15, height - h - 0.74)
            prior = [p for p in old if p["id"].endswith(f"_l{level}")]
            slots = [(_local(wall, p)[0], p) for p in (prior or ground)]
            if level and street:
                pitch = 2.18 if "regular small windows" in notes else design["upper_pitch"]
                n = max(1, round(width / pitch))
                centers = [width * (j + 0.5) / n for j in range(n)]
                if n == 3 and len(ground) == 2 and obs.get("front_type") == "house":
                    # A third light need not break both established vertical axes.
                    a, b = sorted(_local(wall, p)[0] for p in ground)
                    if b - a >= 3.12:
                        centers = [a, (a + b) / 2, b]
                if len(slots) != n and all(clear(wall, u - 0.69, u + 0.69) for u in centers):
                    slots = [(u, None) for u in centers]
            for j, (x, p) in enumerate(slots):
                if not level and p == door:
                    continue
                # Keep an elevated sill on the uphill side. A complete lower
                # row can be absent on steep ground despite its original l0 ID.
                low = max(sill, _local(wall, p)[2]) if not level else sill
                head = design.get("upper_head_reserve", 0.43) if level else 0.43
                if level and sash == "fitted_window":
                    head = max(head, 0.51)
                size = min(h, height - low - head)
                if not level and street and obs.get("porch"):
                    # R11 shape_porch._fit checks the top of the scaled casing,
                    # not just the clear head. Leave 4 cm below its beam.
                    beam = min(2.72, max(2.50, height - 0.76))
                    size = min(size, (beam - 0.04 - low) * 1.65 / trim)
                if size < 0.70:
                    continue
                span = min(w, (min(x, width - x) - 0.12) * 1.12 / half_trim)
                while span >= 0.82:
                    half = span * half_trim / 1.12 + 0.015
                    if clear(wall, x - half, x + half):
                        break
                    span -= 0.06
                require(span >= 0.82, "No space for full sash trim")
                z = sum(floors[:level]) + low
                key = p["id"].rsplit("_l", 1)[0] if p else f"{root}/opening/b{j}"
                cuts.append(
                    {
                        "id": f"{key}_l{level}",
                        "site": wall["site"],
                        "mesh": "r9_sash",
                        "loc": _at(wall, x, 0, z),
                        "yaw": wall["yaw"],
                        "overrides": {},
                        "solid": True,
                        "scale": [span / 1.12, 1, size / 1.65],
                    }
                )
        finish = wall["overrides"]["cream"].removeprefix("d_")
        out.extend(cuts)
        out.extend(_paint(p, finish) for p in _panels(root, wall, cuts, total))
        # The original R11 panel cutter knows the R9 clear dimensions. Switch
        # to the matching D insert after the strips have been cut.
        for p in cuts:
            if p["mesh"] == "r9_sash":
                p["mesh"] = sash
    return batch_fit.loadable(out)


def _verify(record, result, rows):
    def fixed(items):
        return {
            p["id"]: p
            for p in items
            if p["mesh"] == "fitted_door"
            or "/base/" in p["id"]
            or "/steps/" in p["id"]
            or p["id"].endswith("/landing")
        }

    require(
        batch_fit.loadable(fixed(result["placements"])) == fixed(rows), "Changed entry or foundation"
    )
    ground = exp.grade
    if record.get("flat_fixture") and not record.get("xyz"):
        ground = lambda pts: [record["plan"]["ground"]] * len(pts)
    checks = inspect_fit(rows, exp.shape(record["neighbors"]), ground)
    require(
        not checks["issues"] and not checks["warnings"],
        ", ".join(checks["issues"] + checks["warnings"]),
    )
    return checks


def apply(record, result, obs):
    """Return a separate draft and a JSON-safe explanation. Holds keep all rows."""
    info = {
        "family": "Previous floor layout",
        "applied": [],
        "declined": {},
        "notes": [],
        "sources": [],
    }
    try:
        key = record["plan"]["id"]
        require(
            obs["id"] == key
            and obs["identified"] is True
            and obs["confidence"] in ("moderate", "high"),
            "Unconfirmed building",
        )
        require(
            result["stage"] == "visual review"
            and not result["issues"]
            and "storey_heights_m" not in result["entry"],
            "Need a clean R11 draft",
        )
        rows = result["placements"]
        require(
            all(
                p["site"] == key and "/shop/" not in p["id"] and "/house/" not in p["id"] for p in rows
            ),
            "Mixed or detailed placements",
        )
        (door,) = (p for p in rows if p["mesh"] == "fitted_door")
        base = door["id"].split("/opening/")[0] + "/panel/0/0"
        width = next(p["scale"][0] for p in rows if p["id"] == base)
        draft = deepcopy(result)
        count, family, attic = _choose(obs, draft["entry"], draft["mass"], width)
        recipe = FAMILIES[family]
        _resize(record, draft, count, recipe)
        try:
            step = _rear(record, draft)
            if step:
                _verify(record, result, step["placements"])
                draft = step
        except batch_fit.DATA_ERRORS as exc:
            info["declined"]["rear"] = str(exc)
        entry, mass = draft["entry"], draft["mass"]
        heights = _heights(mass["eave"] - entry["deck"], count, recipe)
        sash, leaf = _inserts(obs, family)
        revised = _recut(record, draft, recipe, heights, obs, sash)
        checks = _verify(record, result, revised)
        entry.update(
            levels=count,
            storey=heights[0],
            storey_heights_m=heights,
            attic=attic,
            windows=checks["windows"],
        )
        draft.update(placements=revised, checks=checks)
        audit = draft.setdefault("audit", {})
        audit.pop("baseline_sha256", None)
        audit["grade"] = batch_fit._grade(checks)
        if record.get("xyz") and mass != result["mass"]:
            audit["roof"] = batch_fit._measure(record, revised)
        notes = [
            "Floor heights, sill levels and spacing are estimates. The entrance and foundation are fixed."
        ]
        if attic:
            notes.append("Attic openings belong in the roof, above the full wall rows.")
        if count != result["entry"]["levels"]:
            notes.append(f"Full wall rows changed from {result['entry']['levels']} to {count}.")
        elif count != obs["stories"]:
            notes.append("The possible second level fits inside the pitched roof.")
        sources = list(recipe["sources"])
        if sash == "fitted_window":
            sources.append("VGIN:2316664")
            notes.append("Estimated nine-over-nine glazing using the Wolfe Street insert.")
        if leaf and not door["overrides"]:
            # Finish only. Verify the door, landing and foundation above before painting.
            placed = next(p for p in revised if p["mesh"] == "fitted_door")
            placed["overrides"] = leaf
            sources.append("VGIN:2321678")
            notes.append("A dark door beneath the porch is a palette estimate.")
        if entry.get("wing"):
            notes.append("A separate lower roof covers the rear or side addition.")
            sources += FAMILIES["Lower rear wing"]["sources"]
        info.update(
            family=family,
            sources=list(dict.fromkeys(sources)),
            notes=notes,
            levels=count,
            attic=attic,
            heights_m=[round(h, 3) for h in heights],
            applied=["wall levels", "sash layout"],
        )
        return draft, info
    except (*batch_fit.DATA_ERRORS, StopIteration) as exc:
        info["declined"]["floors"] = str(exc) or "Missing front panel"
        return deepcopy(result), info


def development():
    """Replay documented counts on R11 inputs and simple 3L hosts.

    These are directed layout controls, not independent observation tests.
    The R9 examples describe the stock dimensions and are checked separately.
    """
    import shop_examples

    examples = LIBRARY["examples"]
    inputs = {
        p: load(X / p / "inputs.json")
        for p in sorted({e["model"] for e in examples.values() if e["study"] == "R11"})
    }
    records = {k: inputs[e["model"]][k] for k, e in examples.items() if e["study"] == "R11"}
    results = []

    def replay(key, record, raw, front):
        ex = examples[key]
        cue = {
            "id": key,
            "identified": True,
            "confidence": "high",
            "stories": ex["levels"],
            "front_type": front,
            "roof": "attic" if ex.get("attic") else "",
        }
        require(raw["stage"] == "visual review", "Missing development draft")
        revised, info = apply(record, raw, cue)
        results.append(
            {
                "id": key,
                "name": ex["name"],
                "plan": record["plan"],
                "old": raw["placements"],
                "new": revised["placements"],
                "info": info,
            }
        )

    with local_tiles(records):
        for key, record in records.items():
            replay(key, record, batch_fit.fit(record), examples[key].get("front_type", "house"))
    for host in shop_examples.examples():
        if host["id"] in examples:
            replay(host["id"], host["record"], host["result"], "shop")
    return results
