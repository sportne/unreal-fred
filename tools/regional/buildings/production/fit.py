"""One observation and one reusable Light draft per stable building ID."""

from hashlib import sha256
import json

from automatic import generator, revisit, trial
from combinations import court_front, engine, returns, wings
from manhattan.sites import require, sh
from production import upper_windows
from rehearsal import contacts, describe, geometry, residual

SIDES = ("left", "right")
EXTRA = {
    "court_front": SIDES, "court_middle": court_front.MIDDLE, "court_lower": ("pair",),
    "front_wing": (wings.RETURN, wings.ROOM, wings.UPPER),
    "dormer_color": tuple(generator.ROOFS),
    "front_room": ("enclosed", "glazed"), "open_end": SIDES,
    "upper_gallery": ("open", "enclosed"), "gallery_side": SIDES, "upper_entry": SIDES,
    "porch_pitch": ("steep",), "porch_roof": ("dark", "metal"),
}
FIELDS = {"id", "ref", "address", "source", "terms", "date", "look", "confidence",
          "note", "cues", "features"}


def reading(row, raw):
    """Use M9's original typed vocabulary and confidence gate for both passes."""
    ref = row["ref"]
    require(isinstance(raw, dict) and raw.keys() <= FIELDS, "Unknown reading field " + ref)
    note = dict({"confidence": "unknown", "cues": {}, "features": {}}, **raw)
    if note["confidence"] in ("medium", "high"):
        require(all(isinstance(note.get(k), str) and note[k].strip()
                    for k in ("date", "source", "terms")), "Missing source, terms or date " + ref)
    require(isinstance(note["cues"], dict) and isinstance(note["features"], dict),
            "Expected cue and feature objects " + ref)
    earlier, extra = {}, {}
    for k, v in note["features"].items():
        if k not in EXTRA:
            earlier[k] = v
        elif v not in ("unknown", None):
            require(v in EXTRA[k], "Unknown combination " + ref + "/" + k)
            if note["confidence"] in ("medium", "high"):
                extra[k] = v
    base = dict(note, features=earlier)
    describe.guidance([row], {ref: base})
    return base, extra


def signature(obj):
    return sha256(json.dumps(obj, allow_nan=False, sort_keys=True).encode()).hexdigest()


def store(path, data):
    # Preserve insertion order in the actual description. Render order is significant.
    data = json.dumps(data, allow_nan=False).encode()
    residual.write(path, sha256(data).hexdigest().encode() + b"\n" + data)


def cached(path):
    check, data = path.read_bytes().split(b"\n", 1)
    require(sha256(data).hexdigest() == check.decode(), "Changed draft cache " + str(path))
    return json.loads(data)


def surveys(rows, cache, version):
    """Read the point cloud once for the new sites. Never resurvey a cue edit."""
    paths = {r["id"]: cache / ("survey_" + signature([version, r]) + ".dat") for r in rows}
    missing = [r for r in rows if not paths[r["id"]].exists()]
    if missing:
        for key, site in describe.surveys(missing).items():
            store(paths[key], site)
    return {k: cached(p) for k, p in paths.items()}, len(missing)


def blocked_frontage(site, record, owners):
    """Flag a retained linked wall screening the entire first storey of a bayless draft."""
    if record["decisions"].get("bays") != 0:
        return None
    house = next(v for v in record["volumes"] if v["id"] == "house")
    if house["walls"].get("front"):
        return None
    left, front, right, _ = house["box"]
    # The house frame points inward along +Y. Allow 2 cm at squared corners
    # and test a continuous strip just outside the wall, not the part's bounds.
    strip = sh.box(left + 0.02, front - 0.15, right - 0.02, front - 0.05)
    floor = house["top"] / house["levels"]
    for part in site["auxiliary"] + site["neighbors"]:
        if (part["linked"] and part["has_owner"] and part["id"] not in owners
                and part["eave"] > floor and sh.Polygon(part["footprint"]).covers(strip)):
            return (f"Retained linked part {part['id']} screens the entire bayless frontage "
                    f"({part['eave']:.2f} m above sill, first storey {floor:.2f} m)")
    return None


def draft(row, site, raw, principals, kit, path, *, retry_join=None):
    """Compose optional features and reopen before baking each Light fit."""
    key, ref = row["id"], row["ref"]
    note, extra = reading(row, raw)
    probe, part = site, None
    conflicts = ("front_wing", "front_room", "upper_gallery", "upper_entry", "projection", "garage")
    if (note["confidence"] in ("medium", "high") and note["cues"].get("porch") == "full"
            and any(p.get("addressed") for p in site.get("auxiliary", []))
            and not row.get("aliases")
            and not any(note["features"].get(k) or extra.get(k) for k in conflicts)):
        part = residual.duplicate_porch(site, note["cues"], principals, residual.evidence())
        if part and part["id"] in row["auxiliary_ids"]:
            # Give the description solver a private view without an independent address.
            # Final assembly, ownership and export use the original addressed survey.
            probe = dict(site, auxiliary=[dict(p, addressed=False) if p is part else p
                                          for p in site["auxiliary"]])
    # Reserve 6 cm for the join plus 4 cm for skew. Reopen against
    # the original survey so all grade and clearance tests still apply.
    trial_site = dict(probe, min_walk_run=0.10) if retry_join else probe
    records, reports, _ = describe.describe([row], {key: trial_site}, {ref: note})
    record, item = records[key], reports[key]
    item.update(guidance=raw, additional_hints=extra)
    result = dict(record=record, report=item)
    if (item.get("stage") == "description" and item.get("hold") == returns.BLOCKED
            and item["inputs"]["cues"].get("porch") == "full"):
        try:
            record = returns.recover(site, item["inputs"]["cues"], item["inputs"]["features"] | extra)
            strip = record["decisions"]["porch_id"]
            require(strip in row["auxiliary_ids"] and strip not in principals,
                    "Front strip is not an exclusive auxiliary")
        except (ValueError, sh.errors.GEOSException) as exc:
            item["return_declined"] = str(exc)
            return result
        item.update(initial_hold=item["hold"], hold=None, stage="draft")
        result["record"] = record
    if item.get("hold"):
        return result
    try:
        adjusted = engine.adjust(site, record, item["inputs"]["features"] | extra)
        adjusted = court_front.adjust(site, adjusted, extra)
        upper_windows.infer(site, adjusted)
        model = engine.assemble(site, adjusted)
        record = json.loads(json.dumps(adjusted, allow_nan=False))
        item.update(trial.report(model), model_sha256=revisit.signature(model)[0])
        result["record"] = record
    except (ValueError, sh.errors.GEOSException) as exc:
        return dict(result, hold=str(exc), stage="combination")
    if probe is not site and not residual.matches_porch(record, part):
        return dict(result, hold="Observed porch does not match the linked strip", stage="frontage")
    if retry_join and any(record["decisions"].get(k) != retry_join.get(k)
                          for k in ("entrance_centers", "entrance_side", "porch", "porch_id", "paths")):
        return dict(result, hold="Refitting steps changes the entrance", stage="geometry")
    owners = wings.ownership(site, record, principals, residual.evidence())
    require(set(owners) - {key} <= set(row["auxiliary_ids"]), "Unrelated part " + ref)
    obstruction = blocked_frontage(site, record, owners)
    if obstruction:
        return dict(result, hold=obstruction, stage="frontage")
    try:
        (data, mesh, entry, contact), shape = geometry.bake(
            site, record, owners, kit, assemble=engine.for_street)
    except (ValueError, sh.errors.GEOSException) as exc:
        if (isinstance(exc, contacts.ShortJoin) and not retry_join
                and item["inputs"]["features"].get("steps") and record["decisions"].get("paths") == ["walk"]):
            retry = draft(row, site, raw, principals, kit, path, retry_join=record["decisions"])
            retry["report"]["initial_join_hold"] = str(exc)
            return retry
        return dict(result, hold=str(exc), stage="geometry")
    require(mesh["model_sha256"] == item["model_sha256"], "Changed on replay " + ref)
    residual.write(path.with_suffix(".bin"), data)
    return dict(result, mesh=mesh, entry=entry, contact=contact, shape=shape.wkb_hex)


def overlaps(shapes):
    """M9's conflict criterion across all active neighborhoods, including warm drafts."""
    if not shapes:
        return {}
    refs = list(shapes)
    polys = list(shapes.values())
    pairs = sh.STRtree(polys).query(polys, predicate="intersects").T
    conflicts = {}
    for i, j in sorted((i, j) for i, j in pairs if i < j):
        for ref, reasons in geometry.intersections({refs[i]: polys[i], refs[j]: polys[j]}).items():
            conflicts.setdefault(ref, []).extend(reasons)
    return conflicts


def build(rows, sites, readings, decisions, cache, version):
    kit = geometry.wolfe.stock()
    records, reports, results, outcomes, shapes = {}, {}, {}, {}, {}
    rebuilt = []
    for row in rows:
        key, ref = row["id"], row["ref"]
        raw = readings.get(key, {})
        choice = decisions.get(key, {})
        path = cache / ("draft_" + signature([version, row, sites[key], raw]) + ".dat")
        if not path.exists():
            store(path, draft(row, sites[key], raw, sites, kit, path))
            rebuilt.append(key)
        result = cached(path)
        records[key] = result["record"]
        item = reports[key] = result["report"]
        item["operator"] = choice
        outcome = outcomes[ref] = dict(id=key, address=row["address"])
        if choice.get("action") in ("hold", "revert"):
            outcome.update(stage=choice["action"], hold=choice["reason"])
        elif item.get("hold"):
            outcome.update(stage=item["stage"], hold=item["hold"])
        elif "hold" in result:
            outcome.update(stage=result["stage"], hold=result["hold"])
        else:
            mesh, entry, contact = result["mesh"], result["entry"], result["contact"]
            data = path.with_suffix(".bin").read_bytes()
            require(mesh["sha"] == sha256(data).hexdigest(), "Changed cached export " + ref)
            results[ref] = data, mesh, entry, contact
            shapes[ref] = sh.from_wkb(result["shape"])
            outcome.update(stage="export", owners=mesh["owners"], triangles=mesh["triangles"],
                           doors=len(entry["design"]["doors"]), paths=len(contact["paths"]))
    for ref, reasons in overlaps(shapes).items():
        key = outcomes[ref]["id"]
        outcomes[ref] = dict(id=key, address=outcomes[ref]["address"],
                             stage="assembly", hold=" | ".join(reasons))
        del results[ref]
    for outcome in outcomes.values():
        reports[outcome["id"]]["outcome"] = outcome
    return records, reports, results, outcomes, rebuilt
