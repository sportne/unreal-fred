"""Compile one shop description to two compatible local Fit assemblies.

Run from the repository root with --compare to include an existing R11 fit.
This produces review models only. No Blender project or Unreal map is edited.
"""

import argparse
import json
from copy import deepcopy
from pathlib import Path

if __package__:
    from . import form, routes, sites
else:
    import form
    import routes
    import sites

HERE = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_bytes())


def observations(key, cues):
    """Resolve a previously recorded one-shot reading, or accept the same format inline."""
    if "vision" not in cues:
        return deepcopy(cues)
    view = cues["vision"]
    src = HERE.parent / "vision"
    if not any(
        row["view"] == view and row["id"] == key
        for row in read(src / "aerial_sources.json")["views"]
    ):
        raise ValueError(f"{key} does not own aerial reading {view}")
    return read(src / "aerial_readings.json")["direct"][view]


def profile(site, record):
    """Convert image fractions to local metres. Apply a measured recess exactly once."""
    cues = record["observations"]
    obs = observations(site["id"], cues)
    cfg = deepcopy(record["shop"])
    rows = obs["rows"]
    if (
        obs["use"] != "shop"
        or obs["floors"] != len(site["floors"])
        or len(rows) != obs["floors"]
        or len(cfg["upper"]) != len(rows) - 1
    ):
        raise ValueError("Resolve conflicting use or floor count before fitting")
    w = site["width"]
    for row in rows:
        stations = [x for _, x in row]
        if not all(0 < x < 1 for x in stations) or stations != sorted(set(stations)):
            raise ValueError("Expected distinct observations from left to right")
    for level, row in zip(cfg["upper"], rows[1:], strict=True):
        if not row or any(kind != "window" for kind, _ in row):
            raise ValueError("Upper shop rows require windows")
        level["centers"] = [round(w * x, 4) for _, x in row]
        level.setdefault("shutters", obs.get("shutters", False))

    # An existing mapped void takes precedence over a door seen through a tree.
    # A side access has its own threshold and never replaces the shop door.
    displays = [x for kind, x in rows[0] if kind == "display"]
    doors = [x for kind, x in rows[0] if kind == "door"]
    service = cfg.get("service")
    if cues.get("separate_side_door"):
        if not service:
            raise ValueError("Separate access needs a door profile")
        # A dark passage alone is not a second door. With no display cues
        # an explicit offset remains useful, otherwise leave that door out.
        side = [x for x in doors if len(displays) == 2 and not displays[0] < x < displays[1]]
        if len(side) > 1:
            raise ValueError("Ambiguous side door")
        if side:
            doors.remove(side[0])
            service.setdefault("center", round(w * side[0], 4))
        elif doors and len(displays) != 2:
            if "center" not in service:
                raise ValueError("Identify which visible door is the shop before fitting")
            doors = [x for x in doors if abs(w * x - service["center"]) > service["width"] / 2]
    missing_service = service is not None and "center" not in service
    if missing_service:
        cfg.pop("service")
        service = None
    if len(doors) > 1:
        raise ValueError("Unresolved shop door grouping")
    entry = cfg.setdefault("entry", {})
    if site["entry"]:
        origin = "map"
    elif "center" in entry:
        origin = "explicit"
    elif doors:
        entry["center"] = round(w * doors[0], 4)
        origin = "observed"
    elif len(displays) == 2:
        entry["center"] = round(w * sum(displays) / 2, 4)
        origin = "between displays"
    else:
        # An obscured frontage still gets a principal entrance.
        left, right = 0, w
        if service:
            offset = service["width"] / 2 + cfg.get("pier", 0.27)
            if service["center"] < w / 2:
                left = service["center"] + offset
            else:
                right = service["center"] - offset
        entry["center"] = (left + right) / 2
        origin = "available frontage"
    return cfg, origin


def assemble(site, record, previous=None):
    cfg, source = profile(site, record)
    unresolved = record["shop"].get("service") and "service" not in cfg
    out = {
        "site": site,
        "evidence": record["evidence"],
        "entry_source": source,
        "warnings": ["Secondary entrance position unresolved"] if unresolved else [],
        "definitions": {},
    }
    if previous is not None:
        if not previous or any(p["site"] != site["id"] for p in previous):
            raise ValueError("Wrong comparator")
        out["previous"] = previous
    for tier in ("economy", "detailed"):
        result = form.build(site, cfg, tier)
        if result["design"] != out.setdefault("design", result["design"]):
            raise ValueError("Detail setting changed architecture")
        out[tier] = result["placements"]
        for key, mesh in result["meshes"].items():
            if out["definitions"].setdefault(key, mesh) != mesh:
                raise ValueError(f"Conflicting part {key}")
    out["approaches"] = routes.approaches(site, out["design"])
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", help="VGIN ID, defaults to both records")
    parser.add_argument("--out", type=Path, default=sites.OUT / "models")
    parser.add_argument(
        "--compare", action="store_true", help="Include the R11 assisted placements"
    )
    args = parser.parse_args()
    catalog = read(HERE / "buildings.json")
    plans = sites.load_sites()
    if args.site and args.site not in catalog:
        parser.error(f"Unknown site {args.site}")
    selected = {key: plans[key] for key in ([args.site] if args.site else catalog)}
    old = sites.comparator(selected) if args.compare else {}
    args.out.mkdir(parents=True, exist_ok=True)
    for key, plan in selected.items():
        result = assemble(plan, catalog[key], old.get(key))
        file = args.out / (plan["address"].split()[0] + ".json")
        file.write_text(json.dumps(result, allow_nan=False), encoding="utf-8")
        print(
            plan["address"],
            result["entry_source"],
            len(result["economy"]),
            len(result["detailed"]),
            "placements",
            file,
        )


if __name__ == "__main__":
    main()
