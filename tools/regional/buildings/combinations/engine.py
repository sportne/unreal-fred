"""Assemble the original Light description plus independent optional extensions.

Keep the M8 generator frozen. Untouched records use its usual reader. All
extra geometry is composed in the original wall frame, before mesh export.
"""
from copy import deepcopy

from automatic import generator, roofs
from storefronts.form import Assembly, require
from urban import massing, streetside, urban_roofs


def assemble(site, record):
    """Rebuild from serialized controls with no ID or address-specific branches."""
    choices = record["decisions"].get("combinations", {})
    if not choices:
        return generator.assemble(site, record)
    require(site["id"] == record["evidence"]["id"]
            and site["ref"] == record["evidence"]["ref"], "Moved combination")
    site = dict(site, surround=record["surround"])
    parts = set(choices.get("front_wing", {}).get("consumed_ids", ()))
    porch = record["decisions"].get("porch_id")
    if porch:
        parts.add(porch)
    if parts:
        site.update(
            neighbors=[p for p in site["neighbors"] if p["id"] not in parts],
            auxiliary=[*site.get("auxiliary", []),
                       *(p for p in site["neighbors"] if p["id"] in parts)],
        )
    cfg = deepcopy(record)
    f = Assembly(site, cfg, "economy")
    massing.add(f, cfg["volumes"], cfg["patterns"])
    extensions = []
    if "front_wing" in choices:
        from combinations import wings
        extensions.append(wings)
    if "porch_combination" in cfg:
        from combinations import porches
        extensions.append(porches)
    if "peaks" in cfg:
        from combinations import peaks
        extensions.append(peaks)
    for name, roof in cfg["roofs"].items():
        if any(module.roof(f, cfg, name) for module in extensions if hasattr(module, "roof")):
            continue
        spec = roof["shape"]
        build = {"hip": roofs.add_hip, "gambrel": roofs.add_gambrel}.get(
            spec["kind"], urban_roofs.add
        )
        build(f, "roof/" + name, roof["box"], roof["eave"], spec)
    streetside.add(f, cfg)
    for module in extensions:
        module.add(f, cfg)
    require(f.design["landings"], "No ground approach")
    meshes = {p["mesh"] for p in f.items.values()}
    return {
        "site": site, "record": record, "evidence": record["evidence"],
        "decisions": record["decisions"],
        "definitions": {k: f.parts[k] for k in sorted(meshes & f.parts.keys())},
        "design": f.design, "economy": list(f.items.values()),
    }


def adjust(site, record, hints):
    """Compose features in dependency order using a checked host and typed cues."""
    from combinations import peaks, porches, wings
    for module in (wings, porches, peaks):
        record = module.adjust(site, record, hints)
    return record


def for_street(site, record):
    """Project the doorway list for ground probes only. Keep all rendered parts."""
    model = assemble(site, record)
    design = model["design"]
    upper = [d for d in design["doors"] if d.get("level", 0)]
    for door in upper:
        require(door["level"] == 1 and door["side"] == "front"
                and "deck" in record.get("porch_combination", {}),
                "Unsupported elevated door")
        left, face, right, rear, _, height = record["porch_combination"]["deck"]
        x, y, z = door["loc"]
        half = door["width"] / 2
        require(left <= x - half and x + half <= right and abs(rear - y) < 0.05
                and y - face >= 1.0 and abs(z - height) < 0.04,
                "Elevated door does not meet the gallery deck")
    if upper:
        design["doors"] = [d for d in design["doors"] if not d.get("level", 0)]
    return model
