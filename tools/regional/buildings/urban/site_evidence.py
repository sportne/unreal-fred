"""Replay regional site and earlier-model evidence with desktop Python.

The roof samples are in-sample checks, including mixed returns. The terrain
checks cover the mapped perimeter and the strip between the surveyed front
span and walk. Pass --models to also check the bottom riser across each
assembled entrance. These checks do not certify a route or player collision.
"""

import argparse
import json
from pathlib import Path

if __package__:
    from . import urban_sites as sites
else:
    import urban_sites as sites

from manhattan.sites import BASE, ROOT, load, np, read, require, sh
from residential import site_evidence as survey
from roof_check import CLOUD, returns


def _plans():
    pins = load(ROOT / "Art/World/R3a/evidence.json")["pins"]
    return pins, {p["id"]: p for p in read(BASE + "plan.json", pins)["buildings"]}


def _samples(studies, plans):
    cloud = returns({k: plans[k] for k in studies})
    return {
        k: survey._returns(s, plans[k], cloud, plans[k]["ground"])
        for k, s in studies.items()
    }


def roof_points():
    """Local XYZ arrays by VGIN ID, from the pinned 2022-12-27 3DEP cache.

    R11's flight 2, classes 1/6, at least 0.35 m inside the source footprint
    and above source ground + 2.2 m. Keep the original footprint for both
    arms even where imagery supports a change to the proposed outline.
    """
    _, plans = _plans()
    return _samples(sites.load_sites(), plans)


def _bank_notch(site):
    """Compare the rear roof to the lot, including ground-classified returns.

    The R11 high-return filter alone would drop much of the evidence for
    open ground inside the mapped footprint. _samples has verified CLOUD.
    """
    cloud = np.load(CLOUD, mmap_mode="r")
    x, y = site["frame"]["origin"][:2]
    near = cloud[
        (cloud[:, 4] == 2) & (abs(cloud[:, 0] - x) < 35) & (abs(cloud[:, 1] - y) < 35),
        :3,
    ]
    u, v, z = np.array([sites.local(site, p) for p in near.astype(float)]).T
    result = {}
    for a, b in ((5, 6.5), (7.5, 8.5), (8.5, 9.5), (9.5, 11.6), (12.5, 13.5)):
        sample = z[(v >= 19.2) & (v < 28) & (u >= a) & (u < b)]
        result[f"x={a}..{b}"] = {
            "count": len(sample),
            "local_z10_50_90_m": np.quantile(sample, [0.1, 0.5, 0.9]).round(3).tolist(),
        }
    return result


def _surfaces(site):
    # The shared reader clips to 42 m around its origin. Center that clip
    # on the patch to include the far end of the 49 m Hanover site.
    xs, rows = site["stations"], site["grade_mm"]
    shift = [(xs[0] + xs[-1]) / 2, (rows[0][0] + rows[-1][0]) / 2, 0]
    frame = dict(site["frame"], origin=sites.world(site, shift))
    layers = survey.surfaces(dict(site, frame=frame))
    return {name: tri + shift for name, tri in layers.items()}


def _grade(site, layers):
    surfaces = np.concatenate(list(layers.values()))
    xs, rows = site["stations"], site["grade_mm"]
    xy = [(x, row[0]) for row in rows for x in xs]
    actual = survey._heights(surfaces, xy)
    require(
        np.array_equal(np.rint(actual * 1000), np.array(rows)[:, 1:].ravel()),
        "Source surfaces or sampling frame changed",
    )
    slab = layers[site["walk_material"]]
    along = np.linspace(*site["front_span"], 111)
    walk_y = sum(site["walk"]) / 2
    walk = [(x, walk_y) for x in along]
    if "side_walk" in site:
        depth = max(y for x, y in site["envelope"])
        walk += [(sum(site["side_walk"]) / 2, y) for y in np.linspace(0, depth, 101)]
    require(np.isfinite(survey._heights(slab, walk)).all(), "Walk missing")
    for a, b in site["walk_gaps"]:
        hit = survey._heights(slab, [((a + b) / 2, walk_y)])[0]
        require(not np.isfinite(hit), "Walk interruption changed")

    def errors(probes):
        ground = survey._heights(surfaces, probes)
        approx = np.array([sites.grade(site, x, y) for x, y in probes])
        delta = abs(ground - approx) * 1000
        require(max(delta) < 8, "Grade interpolation outside tolerance")
        return {"count": len(probes), "max_error_mm": round(float(delta.max()), 3)}

    ring = sh.Polygon(site["envelope"]).exterior
    return {
        "nodes": len(xy),
        "walk_probes": len(walk),
        "perimeter": errors(sh.get_coordinates(ring.segmentize(0.05))),
        "front_strip": errors(
            [(x, y) for x in along for y in np.linspace(site["walk"][1], 0, 81)]
        ),
    }


def _street(site, links):
    """Check the street and the side of its centerline in the actual frame."""

    def road(key, axis, limit):
        link = links[str(key)]
        line = [sites.local(site, [*p, 0])[:2] for p in link["xy"]]
        along, across = zip(*line)
        if axis == 0:
            along, across = across, along
        require(min(along) <= 0 < max(along), "Street misses wall")
        require(max(across) < limit, "Reversed street or frontage")
        return link["name"]

    front = road(site["road"], 1, site["curb_y"])
    require(front == site["address"].split(" ", 1)[1] + " St", "Wrong street")
    streets = {"front": front}
    if "side_road" in site:
        streets["left"] = road(site["side_road"], 0, site["side_curb"])
    return streets


def _context(site, context):
    key = site["id"]
    all_parts = site["neighbors"] + site["auxiliary"]
    near = {k for k, poly in context.items() if sh.dwithin(context[key], poly, 10)}
    require(near == {key, *(r["id"] for r in all_parts)}, "Changed context")
    aux = {}
    for row in all_parts:
        source = context[row["id"]]
        points = [sites.local(site, [*p, 0])[:2] for p in source.exterior.coords]
        shape = sh.Polygon(row["footprint"])
        require(shape.is_valid and shape.exterior.is_ccw, "Invalid adjacent plan")
        require(shape.hausdorff_distance(sh.Polygon(points)) < 0.00071, "Shifted part")
        if row in site["auxiliary"]:
            aux[row["id"]] = {
                "area_m2": round(source.area, 4),
                "source_overlap_m2": round(source.intersection(context[key]).area, 6),
            }
    return aux


def _prior_roof(site, rows):
    if site["id"] == sites.CHURCH:
        faces = sites.comparator_definitions(site)[sites.CHURCH_MESH]
        return np.array([v for slot, v, uv in faces if slot == "phase2_Membrane"])
    return survey._prior_roof(rows)


def _current_roof(model):
    """Read the placed roof skin, including dormers, cupola and mechanical deck.

    Skip small applied details such as seams, parapets and trim. The main roof
    patches and mechanical recess are identical in both tiers. On the tower
    only the sloping metal cap covers the cut-out in plan.
    """
    from inspect_fit import axes, stock

    patches = []
    for row in model["economy"]:
        name = row["id"].split("/", 1)[1]
        if not name.startswith("roof/"):
            continue
        if name.endswith("/housing"):
            mesh = stock()[row["mesh"]]
        elif name.endswith(("/skin", "/lantern")):
            mesh = np.array(
                [
                    [v[0], v[i - 1], v[i]]
                    for mat, v, _ in model["definitions"][row["mesh"]]
                    if mat in ("iron", "zinc")
                    for i in range(2, len(v))
                ]
            )
        else:
            continue
        patches.append((mesh * row["scale"]) @ axes(row) + row["loc"])
    require(patches, "No roof planes")
    return np.concatenate(patches)


def _landings(site, layers, model):
    """Sample both ends and the interior of the actual toe against the source."""
    from inspect_fit import axes, stock

    surfaces = np.concatenate(list(layers.values()))
    doors = {d["id"]: d for d in model["design"]["doors"] if d.get("level", 0) == 0}
    landings = model["design"]["landings"]
    require(len(landings) == len(doors) > 0, "Missing ground-level landing")
    require({r["door"] for r in landings} == doors.keys(), "Landing on wrong door")
    rows = {k: {p["id"]: p for p in model[k]} for k in ("economy", "detailed")}
    report = {}
    for landing in landings:
        door = doors[landing["door"]]
        n = landing["steps"]
        base = door["id"] + "/steps/"
        name = base + ("landing" if n == 1 else f"step/{n - 1}")
        row = rows["economy"][name]
        require(row == rows["detailed"][name], "Bottom riser changed by detail tier")
        require(row["mesh"] == "molding" and row["solid"], "Unknown stair footing")
        tri = (stock()["molding"] * row["scale"]) @ axes(row) + row["loc"]
        high = tri[:, :, 2].max()
        require(abs(high - landing["first"]) < 2e-6, "Bottom riser height mismatch")
        axis = axes(row)[0, :2]
        width = row["scale"][0]
        probe = row["loc"][:2] + np.outer(np.linspace(0, width, 25), axis)
        require(np.linalg.norm(probe[12] - landing["toe"]) < 2e-6, "Moved stair toe")
        actual = survey._heights(surfaces, probe)
        approx = np.array([sites.grade(site, *p) for p in probe])
        rises = high - actual
        require(
            min(rises) > 0 and max(rises) <= 0.22,
            f"Check bottom riser at {name} ({min(rises):.3f} to {max(rises):.3f} m)",
        )
        report[door["id"]] = {
            "probes": len(probe),
            "max_grade_error_mm": round(float(max(abs(actual - approx))) * 1000, 3),
            "rise_range_m": np.round([min(rises), max(rises)], 4).tolist(),
        }
    return report


def audit(models=None):
    studies = sites.load_sites()
    earlier = sites.comparator(studies)
    pins, plans = _plans()
    links = read("Saved/roads6/plan/region.json", pins)["links"]
    context = survey._context(plans, pins)
    samples = _samples(studies, plans)
    report = {}
    for key, site in studies.items():
        pts = samples[key]
        roof = _prior_roof(site, earlier[key])
        layers = _surfaces(site)
        report[key] = {
            "address": site["address"],
            "streets": _street(site, links),
            "input_outline": survey._outline(site, plans[key]),
            "auxiliary": _context(site, context),
            "grade": _grade(site, layers),
            "roof_returns": survey._describe(pts),
            "prior": site["source"]["prior"],
            "prior_placements": len(earlier[key]),
            "roof_abs_p50_p90_m": survey._errors(pts, {"earlier": roof}),
        }
        if site["ref"] == "U05":
            report[key]["rear_y19.2_to_28_all_classes"] = _bank_notch(site)
        if models:
            model = load(Path(models) / (site["address"].split()[0] + ".json"))
            require(all(model["site"][k] == v for k, v in site.items()), "Stale site")
            if "previous" in model:
                require(model["previous"] == earlier[key], "Changed earlier model")
                for name, faces in sites.comparator_definitions(site).items():
                    require(model["definitions"][name] == faces, "Changed earlier mesh")
            report[key]["roof_abs_p50_p90_m"] = survey._errors(
                pts, {"earlier": roof, "new": _current_roof(model)}
            )
            report[key]["landings"] = _landings(site, layers, model)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--models", type=Path)
    result = json.dumps(audit(parser.parse_args().models), indent=2, allow_nan=False)
    sites.OUT.mkdir(parents=True, exist_ok=True)
    (sites.OUT / "site-results.json").write_text(result + "\n", encoding="utf-8")
    print(result)
