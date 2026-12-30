"""Compose the furniture and garden pass over one or more street previews.

The installed level and the original site plans stay independent of this layer.
A new seat and its footing must be present when testing a potential shrub.
"""

from collections import Counter
from importlib import import_module

HIDE = []
_areas = {}
_plan = []
changes = {}


def configure(groups, codes):
    """Replace only the public/plant pairs. Preserve building, trim and hide groups."""
    _areas.clear()
    changes.clear()
    _plan.clear()
    skip = set()
    for code in codes:
        prefix = "" if code == "H" else code.lower()
        names = (prefix + "public", prefix + "plants")
        if code in _areas or any(groups.count(name) != 1 for name in names):
            raise ValueError(f"Unpaired street in {code}")
        _areas[code] = tuple(import_module("." + name, __package__) for name in names)
        if any(getattr(part, "HIDE", ()) for part in _areas[code]):
            raise ValueError(f"Unexpected replacement of original {code} street actors")
        skip.update(names)
    if not _areas:
        raise ValueError("Empty street group")
    return [name for name in groups if name not in skip] + ["life"]


def merge(code, shapes, additions):
    # Neighboring gardens share the cached tree and blossom meshes.
    for key, body in additions.items():
        if key in shapes and shapes[key] is not body:
            raise ValueError(f"Conflicting street shape {key} in {code}")
        shapes[key] = body


def extend(code, rows, shapes, result, prefix):
    additions, meshes, drop = result
    existing = {a["id"]: a for a in rows}
    if len(existing) != len(rows) or not set(drop) <= existing.keys():
        raise ValueError(f"Unknown or duplicate street actors in {code}")
    taken = set(existing)
    for a in additions:
        key = a["id"]
        if key in taken or not key.startswith(f"{prefix}_{code}_") or not a.get("evidence"):
            raise ValueError(f"Check new actor identity and source at {key}")
        taken.add(key)
    for key in drop:
        if existing[key]["role"] in ("sidewalk", "crossing", "yard", "curb apron", "planting surface"):
            raise ValueError(f"Proposed fixture removed supporting surface {key}")
    merge(code, shapes, meshes)
    rows[:] = [r for r in rows if r["id"] not in drop] + additions


def compose(code, site, plants):
    from . import enrich, furnish, lawn_edge

    shapes = site.geometry() | plants.geometry()
    rows = [dict(actor) for part in (site, plants) for actor in part.placements()]
    initial = {a["id"]: a for a in rows}
    materials = dict(shapes)
    lawn_edge.apply(code, site, plants, rows, shapes)
    extend(code, rows, shapes, furnish.apply(code, site, plants, rows), "Furniture")
    fixtures = None
    if code in ("JC", "JQ", "JR"):
        from . import amenities

        result = amenities.apply(code, site, plants, rows)
        extend(code, rows, shapes, result, "Amenity")
        fixtures = result[1]
    planting = enrich.apply(code, site, plants, rows, extra_fixtures=fixtures)
    extend(code, rows, shapes, planting, "Enrich")
    final = {a["id"]: a for a in rows}
    meshes = {a["mesh"] for a in rows}
    record = {
        "before": Counter(a["role"] for a in initial.values()),
        "after": Counter(a["role"] for a in final.values()),
        "added": sorted(final.keys() - initial.keys()),
        "removed": {k: initial[k] for k in sorted(initial.keys() - final.keys())},
        "resurfaced": sorted(a["id"] for a in rows if a["mesh"] in materials
                             and shapes[a["mesh"]] is not materials[a["mesh"]]),
    }
    return rows, {k: v for k, v in shapes.items() if k in meshes}, record


def geometry():
    changes.clear()
    _plan.clear()
    shapes = {}
    for code, (site, plants) in _areas.items():
        rows, additions, changes[code] = compose(code, site, plants)
        merge(code, shapes, additions)
        _plan.extend(rows)
    return shapes


def placements():
    if not changes:
        raise RuntimeError("Compose street geometry before requesting actors")
    return _plan
