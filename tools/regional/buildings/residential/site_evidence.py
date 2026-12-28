"""Audit the compact records against the pinned regional sources (desktop Python).

Optionally pass --models with the directory of assembled models to test their
actual roof faces and route contacts. Uses local inputs only. All heights are
in the house frame unless labelled NAVD 88. These are in-sample checks.
Mixed returns include trees, chimneys and lower covers. A terrain contact
does not verify player collision. Neighbor masses stand in for nearby plans.
"""

import argparse
import json
import sys
from hashlib import sha256
from pathlib import Path

if __package__:
    from . import house_sites as sites
else:
    import house_sites as sites

sys.path.insert(0, str(sites.HERE.parent))
from manhattan.sites import BASE, ROOT, load, np, read, require, sh, tile_data

# manhattan.sites registers the R11 tools and their local numeric dependencies.
# isort: split
from inspect_fit import ROOFS, axes, stock
from roof_check import returns

GRADE_SHA = "0843b1b0c7becb2c9cc4f9a1c52bda79b6dd07d155c4cd7aa9551af064c6f393"
MESH_SHA = "8706cb3e05c2cfa1c141c83af6eb94da7ece0ec58a466d30ad4cab03cb14b126"


def _checked(path, digest):
    raw = (ROOT / path).read_bytes()
    require(sha256(raw).hexdigest() == digest, "Changed input " + str(path))
    return raw


def _heights(triangles, xy):
    """Highest projected triangle per probe. Missing hits stay at -infinity."""
    tri, xy = np.asarray(triangles), np.asarray(xy)
    tree = sh.STRtree(sh.polygons(tri[:, :, :2]))
    i, j = tree.query(sh.points(xy), predicate="intersects")
    t = tri[j]
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    ok = abs(n[:, 2]) > 1e-10
    n, i, t = n[ok], i[ok], t[ok]
    z = t[:, 0, 2] - (n[:, :2] * (xy[i] - t[:, 0, :2])).sum(1) / n[:, 2]
    high = np.full(len(xy), -np.inf)
    np.maximum.at(high, i, z)
    return high


def surfaces(site):
    """Read all surfaces under a house, including the C2/C315 boundary."""
    r3 = json.loads(_checked(sites.ROLL / "R3/grade/index.json", GRADE_SHA))
    r2 = json.loads(_checked(sites.ROLL / "R2-test/mesh_map.json", MESH_SHA))
    surfaces = {}
    origin = np.array(site["frame"]["origin"])
    a, b = site["frame"]["right"]

    def add(label, xyz):
        xyz = xyz[(np.abs(xyz[:, :, :2] - origin[:2]).min(axis=1) < 42).all(axis=1)]
        tri = xyz - origin
        tri[:, :, :2] = tri[:, :, :2] @ [[a, -b], [b, a]]
        surfaces.setdefault(label, []).append(tri)

    for tile in site["tiles"]:
        key = f"SM_WP_{tile}_terrain_block"
        rec, mesh = r3[key], r2[key]
        add("ground", tile_data(tile))
        raw = _checked(mesh["readback"]["path"], rec["readback"]["sha256"])
        data = np.frombuffer(
            raw, dtype=[("slot", "<i4"), ("xyz", "<f4", (3, 3)), ("uv", "<f4", 6)]
        )
        for index, name in enumerate(mesh["labels"]):
            if name == "Terrain":
                continue
            loc = data["xyz"][data["slot"] == index].astype(float)
            add(
                name, (loc + mesh["actor_origin_ue_cm"]) / [100, -100, 100] + [0, 0, 10]
            )
        pub = json.loads(_checked(rec["publish"], rec["publish_sha256"]))
        road = next(m for m in pub["meshes"] if m["name"] == f"SM_WP_{tile}_road_block")
        # C3 publications are tile-relative. R3 terrain is already in regional ENZ.
        add("road", np.array(road["vertices"])[road["faces"]] + rec["origin"])
    return {name: np.concatenate(groups) for name, groups in surfaces.items()}


def _grade(site, layers):
    xy = [(x, row[0]) for row in site["grade_mm"] for x in sites.STATIONS]
    z = _heights(np.concatenate(list(layers.values())), xy)
    require(np.isfinite(z).all(), "Missing ground samples")
    require(
        np.array_equal(np.rint(z * 1000), np.array(site["grade_mm"])[:, 1:].ravel()),
        "Different grade or tile origin",
    )
    y = sum(site["walk"]) / 2
    for left, right in site["walk_gaps"]:
        x = (left + right) / 2
        require(
            not np.isfinite(_heights(layers[site["walk_material"]], [(x, y)])[0]),
            "Sidewalk gap changed",
        )
    return len(z)


def _approach(site, layers, model):
    """Probe both sides of the actual stair and diagonal across the same surfaces."""
    run = model["design"]["approach"]
    x = np.linspace(run["left"] + 1e-6, run["right"] - 1e-6, 17)
    a, b = run["toe_y"], run["walk_y"]
    require(b is not None and b < a, "No route to a sidewalk")
    shift = run["walk_x"] - run["stair_x"]

    def line(t):
        return np.column_stack((x + t * shift, np.full_like(x, a + t * (b - a))))

    slab = _heights(layers[site["walk_material"]], line(1))
    foot = _heights(layers["ground"], line(0))
    require(np.isfinite([slab, foot]).all(), "Stair or walk misses source ground")
    step = run["steps"][-1]["z"] if run["steps"] else run["landing_z"]
    # Step just inside the exported path at each boundary to avoid testing
    # vertical skirts and rounding differences at the shared vertices.
    path = np.concatenate([line(t) for t in np.linspace(1e-6, 1 - 1e-6, 101)])
    real = _heights(
        np.concatenate([layers["ground"], layers[site["walk_material"]]]), path
    )
    require(np.isfinite(real).all(), "Unverified gap on the approach")
    grid = np.array([sites.grade(site, *p) for p in path])
    pavement = _heights(_skin(model, "porch/walk", "trim"), path)
    require(np.isfinite(pavement).all(), "Hole in modeled path")
    step_heights = step - pavement[: len(x)]
    require(
        min(step_heights) > 0 and max(step_heights) <= 0.18001, "Invalid first riser"
    )
    lift = pavement - real
    require(
        min(lift) > 0 and max(lift) < 0.035, "Path below or detached from source grade"
    )
    strip = sh.Polygon([*line(0)[[0, -1]], *line(1)[[-1, 0]]])
    for neighbor in site["neighbors"]:
        require(strip.disjoint(sh.Polygon(neighbor["footprint"])), "Blocked approach")
    report = {
        "probes": len(path),
        "walk_material": site["walk_material"],
        "max_walk_error_mm": round(
            float(np.max(abs(grid[-len(x) :] - slab))) * 1000, 2
        ),
        "max_route_error_mm": round(float(np.max(abs(grid - real))) * 1000, 2),
        "path_above_grade_mm": np.round(
            [lift.min() * 1000, lift.max() * 1000], 2
        ).tolist(),
        "first_rise_m": np.round([step_heights.min(), step_heights.max()], 4).tolist(),
    }
    if "side" in run and "toe" in run["side"]:
        side = run["side"]
        u, v = side["toe"]
        xy = [(u, v + t * side["width"]) for t in np.linspace(-0.5, 0.5, 17)]
        ground = _heights(layers[site["walk_material"]], xy)
        require(np.isfinite(ground).all(), "Side stair misses adjacent sidewalk")
        rises = run["landing_z"] - (side["risers"] - 1) * side["rise"] - ground
        require(min(rises) > 0 and max(rises) <= 0.181, "Side step misses slab")
        report["side_walk"] = {
            "probes": len(xy),
            "remaining_width_m": round(u - site["side_walk"][0], 3),
            "first_rise_m": np.round([min(rises), max(rises)], 4).tolist(),
        }
    return report


def _outline(site, plan):
    pts = [sites.local(site, [*p, 0])[:2] for p in plan["footprint"]]
    require(
        np.array_equal(
            np.round(np.roll(pts, -site["edge"], axis=0), 3), site["envelope"]
        ),
        "Outline or first edge changed",
    )
    a, b = sh.Polygon(pts), sh.Polygon(site["envelope"])
    require(b.is_valid and b.exterior.is_ccw, "Bad plan winding")
    neighbors = sh.union_all([sh.Polygon(r["footprint"]) for r in site["neighbors"]])
    require(not b.intersection(neighbors).area, "House overlaps context")
    return {
        "area_m2": round(a.area, 3),
        "iou": round(a.intersection(b).area / a.union(b).area, 6),
        "max_shift_mm": round(a.hausdorff_distance(b) * 1000, 3),
    }


def _returns(site, plan, points, ground):
    # The same point classes, flight, inset and clearance as R11.
    inside = sh.contains_xy(
        sh.Polygon(plan["footprint"]).buffer(-0.35), *points[:, :2].T
    )
    hits = points[inside & (points[:, 2] > ground + 2.2), :3]
    require(len(hits), "No high returns")
    return np.array([sites.local(site, p) for p in hits.astype(float)])


def _describe(pts):
    return {
        "count": len(pts),
        "z10_50_90_m": np.quantile(pts[:, 2], [0.1, 0.5, 0.9]).round(3).tolist(),
        "highest_xyz_m": pts[pts[:, 2].argmax()].round(3).tolist(),
    }


def _context(plans, pins):
    """Check omissions using R11's conservative hull for unindexed seed parts."""
    outlines = {}
    for key, p in plans.items():
        if "footprint" in p:
            outlines[key] = sh.Polygon(p["footprint"])
        else:
            pts = np.asarray(p["seed_triangles"])[:, :, :2].reshape(-1, 2)
            outlines[key] = sh.MultiPoint(pts).convex_hull
    inventory = read("Saved/phase4c/references/inventory/buildings.json", pins)
    for u in inventory["units"]:
        if (
            u["kind"] == "building"
            and u["source_feature"] not in plans
            and u.get("footprint_local")
        ):
            outlines[u["source_feature"]] = sh.make_valid(
                sh.Polygon(u["footprint_local"])
            )
    return outlines


def _prior_roof(rows):
    return np.concatenate(
        [
            (stock()[r["mesh"]] * r["scale"]) @ axes(r) + r["loc"]
            for r in rows
            if r["mesh"] in ROOFS or r["id"].endswith("/cap")
        ]
    )


def _skin(model, tag, material="iron"):
    """Triangulate the exported convex roof patches, with their actual placement."""
    (row,) = [p for p in model["economy"] if p["id"] == model["site"]["id"] + "/" + tag]
    tri = [
        [v[0], v[i - 1], v[i]]
        for slot, v, uv in model["definitions"][row["mesh"]]
        if slot == material
        for i in range(2, len(v))
    ]
    require(tri, "Missing surface patches " + tag)
    return (np.array(tri) * row["scale"]) @ axes(row) + row["loc"]


def _errors(points, roofs):
    """Compare the same returns, counting uncovered points before each quantile."""
    heights = {k: _heights(t, points[:, :2]) for k, t in roofs.items()}
    covered = np.isfinite(list(heights.values())).all(axis=0)
    result = {"uncovered": {k: int(sum(~np.isfinite(z))) for k, z in heights.items()}}
    for section, include in [
        ("all", covered),
        ("first_5m", covered & (points[:, 1] < 5)),
        ("behind_5m", covered & (points[:, 1] >= 5)),
    ]:
        if not include.any():
            continue
        result[section] = {"matched": int(include.sum())}
        for k, z in heights.items():
            errors = abs(points[include, 2] - z[include])
            result[section][k] = np.quantile(errors, [0.5, 0.9]).round(3).tolist()
    return result


def _porch(site, plans, points, model):
    aux = site["porch"]
    key = aux["id"]
    plan = plans[key]
    source = sh.Polygon([sites.local(site, [*p, 0])[:2] for p in plan["footprint"]])
    polygon = sh.Polygon(aux["footprint"])
    require(polygon.is_valid and polygon.exterior.is_ccw, "Invalid porch")
    require(
        polygon.intersection(sh.Polygon(site["envelope"])).area == 0, "Porch overlap"
    )
    require(source.hausdorff_distance(polygon) <= 0.014, "Changed porch projection")
    pts = _returns(site, plan, points, plans[site["id"]]["ground"])
    report = dict(_describe(pts), id=key)
    report["outline_iou"] = round(
        polygon.intersection(source).area / polygon.union(source).area, 6
    )
    if model:
        run = model["design"]["approach"]
        require(run["owner"] == key, "Missing porch owner")
        tag = "porch/side/roof" if "side" in run else "porch/roof"
        deck = sh.Polygon(run.get("side", run)["outline"])
        report["deck_iou"] = round(
            deck.intersection(source).area / deck.union(source).area, 6
        )
        report["cover_abs_p50_p90_m"] = _errors(pts, {"proposed": _skin(model, tag)})
    return report


def audit(models=None):
    studies = sites.load_sites()
    prior = sites.comparator(studies)
    pins = load(ROOT / "Art/World/R3a/evidence.json")["pins"]
    plans = {p["id"]: p for p in read(BASE + "plan.json", pins)["buildings"]}
    context = _context(plans, pins)
    points = returns({k: plans[k] for k in studies})
    output = {}
    for key, site in studies.items():
        plan = plans[key]
        front = plan["access"]
        require(
            front["road"] == site["address"].split(" ", 1)[1] + " St", "Wrong street"
        )
        require(
            sites.local(site, [*front["destination"], 0])[1] < site["curb_y"],
            "Reversed wall",
        )
        near = {k for k, p in context.items() if sh.dwithin(context[key], p, 6)}
        shown = {n["id"] for n in site["neighbors"]}
        require(
            near <= shown | {key, site.get("porch", {}).get("id")}, "Missing neighbor"
        )
        layers = surfaces(site)
        pts = _returns(site, plan, points, plan["ground"])
        report = output[key] = {
            "address": site["address"],
            "input_outline": _outline(site, plan),
            "neighbors": len(shown),
            "grade_samples": _grade(site, layers),
            "roof_returns": _describe(pts),
            "prior": site["source"]["prior"],
            "prior_placements": len(prior[key]),
        }
        roofs = {"earlier": _prior_roof(prior[key])}
        model = None
        if models:
            model = load(Path(models) / (site["address"].split()[0] + ".json"))
            run = model["design"]["approach"]
            assembled = model["site"]
            if "inset" in run:
                # Marye retains the original survey under footprint. Its main
                # eave spans the recess, with the projecting arch on its own.
                assembled = dict(
                    assembled, envelope=site["envelope"], width=site["width"]
                )
            require(assembled == site, "Stale model for " + key)
            if "previous" in model:
                require(model["previous"] == prior[key], "Changed earlier placements")
            roofs["proposed"] = _skin(model, "roof/skin")
            projected = sh.Polygon(model["site"]["envelope"])
            if "inset" in run:
                projected = projected.union(sh.Polygon(run["outline"]))
                roofs["proposed"] = np.concatenate(
                    [roofs["proposed"], _skin(model, "porch/roof")]
                )
            source = sh.Polygon(site["envelope"])
            report["envelope_with_mapped_arch_iou"] = round(
                projected.intersection(source).area / projected.union(source).area, 6
            )
            report["approach"] = _approach(site, layers, model)
        report["roof_abs_p50_p90_m"] = _errors(pts, roofs)
        if "porch" in site:
            report["porch"] = _porch(site, plans, points, model)
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--models", type=Path)
    result = json.dumps(audit(parser.parse_args().models), indent=2, allow_nan=False)
    sites.OUT.mkdir(parents=True, exist_ok=True)
    (sites.OUT / "site-results.json").write_text(result + "\n", encoding="utf-8")
    print(result)
