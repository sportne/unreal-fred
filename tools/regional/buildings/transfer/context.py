"""Local Milestone 5 survey in metres. +X right from the named street, +Y inward.

Run with desktop Python to stage the numeric context under Saved/. Importing
the adapter in a renderer needs no GIS libraries. Grade and sill heights are
estimates. The Phase 2 comparator keeps its original regional elevations.
"""

import json
import sys
from copy import deepcopy
from functools import cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from residential import house_sites
from storefronts import sites as shops
from urban import urban_sites as urban

ROLL = urban.ROLL
OUT = ROLL / "Transfer5/context"
grade, local, world = urban.grade, urban.local, urban.world

# Zero-based edge in the CCW source, named link, NAVD 88 sill, local curb,
# slab width, full stepped frontage. All dimensions in metres. The sill is
# estimated above the front grade. A single value spans the sloping walk.
SURVEY = {
    "VGIN:2312556": (0, 353534, 20.97, -3.62, 1.22, 4.908),
    "VGIN:2312535": (0, 353534, 20.99, -3.91, 1.22, 4.926),
    "VGIN:2317008": (1, 783031, 11.40, -5.62, 1.77, 6.096),
    "VGIN:2316871": (0, 353056, 14.62, -5.77, 1.77, 6.926),
    "VGIN:2316941": (2, 783031, 11.45, -3.33, 1.77, 5.489),
    "VGIN:2316788": (3, 353056, 13.78, -5.47, 1.77, 7.064),
    "VGIN:2316844": (6, 353056, 14.45, -6.87, 1.77, 9.340),
    "VGIN:2316799": (1, 353056, 14.56, -4.16, 1.77, 8.018),
    "VGIN:2316931": (2, 353187, 11.65, -4.81, 1.77, 6.481),
    "VGIN:2321872": (2, 353298, 20.99, -25.41, 1.77, 30.382),
}

# Each front projection already had a separate body, including its own door.
# T03 is a disputed association for this comparison only, not a source edit.
FRONT_PARTS = {
    "VGIN:2312556": ("VGIN:2312542",),
    "VGIN:2312535": ("VGIN:2312526",),
    "VGIN:2317008": ("VGIN:2317003",),
}


def _sample():
    return json.loads((HERE / "sample.json").read_bytes())


def load_sites():
    return json.loads((OUT / "sites.json").read_bytes())


def for_family(site, family):
    """Select actual surveyed columns, including each kit's fixed stations."""
    result = deepcopy(site)
    if family == "urban":
        return result
    xs = {"residential": house_sites.STATIONS, "storefronts": shops.STATIONS}[family]
    cols = [site["stations"].index(x) + 1 for x in xs]
    result["stations"] = xs.copy()
    result["grade_mm"] = [[row[0], *(row[j] for j in cols)] for row in site["grade_mm"]]
    return result


def roof_points():
    from manhattan.sites import np

    with np.load(OUT / "points.npz", allow_pickle=False) as f:
        return {k: f[k] for k in f}


@cache
def _sources():
    # The sample pins the same owner spans used during admission. Avoid a
    # dependency on a second copy of the per-triangle ownership arrays.
    pins = _sample()["evidence"]
    index = urban._checked(ROLL / "R3a/index.json", pins["owners_sha256"])
    batches = urban._checked(
        HERE.parents[2] / "phase4b/streaming/source/batches.json",
        pins["batches_sha256"],
    )
    return json.loads(index), json.loads(batches)["rows"], urban._manifest()["batches"]


def _mesh(key):
    return "phase2_" + key.removeprefix("VGIN:")


def _parts(site):
    key = site["id"]
    return (*FRONT_PARTS.get(key, ()), key)


def comparator(sites):
    """Original placement per owner, kept in a single common site frame."""
    return {
        key: [
            {
                "id": owner + "/phase2",
                "site": key,
                "mesh": _mesh(owner),
                "loc": [0, 0, 0],
                "yaw": 0,
                "scale": [1, 1, 1],
                "overrides": {},
                "solid": True,
            }
            for owner in _parts(site)
        ]
        for key, site in sites.items()
    }


def comparator_definitions(site):
    return {_mesh(owner): _faces(site, owner) for owner in _parts(site)}


def _faces(site, key):
    """Undo UE02 axis, pivot, units and V conversions, then reframe only."""
    if str(ROLL / "R9/sites/lib") not in sys.path:
        sys.path.append(str(ROLL / "R9/sites/lib"))
    import numpy as np

    index, sources, manifest = _sources()
    owner = index[key]
    tag = owner["batch"]
    (batch,) = [b for b in manifest if b["name"] == tag and key in b["ids"]]
    raw = urban._checked(urban.PHASE2 / batch["file"], sources[tag]["digest"])
    n = batch["count"]
    keep = np.zeros(n, bool)
    for start, end in owner["near"]:
        if not 0 <= start < end <= n or keep[start:end].any():
            raise ValueError("Invalid owner spans " + key)
        keep[start:end] = True
    if len(raw) != n * 64 or not keep.any():
        raise ValueError("Inconsistent regional02 ownership " + key)
    xyz = np.frombuffer(raw, "<f4", 9 * n).reshape(-1, 3, 3)[keep]
    xyz = (xyz + batch["pivot"]) / [100, -100, 100] + [0, 0, 10]
    xyz -= site["frame"]["origin"]
    a, b = site["frame"]["right"]
    xyz[:, :, :2] = xyz[:, :, :2] @ [[a, -b], [b, a]]
    uv = np.frombuffer(raw, "<f4", 6 * n, n * 36).reshape(-1, 3, 2)[keep]
    uv[:, :, 1] = 1 - uv[:, :, 1]
    slots = np.frombuffer(raw, "<i4", n, n * 60)[keep]
    return [
        ["phase2_" + batch["materials"][slot], v, t]
        for slot, v, t in zip(slots, xyz.tolist(), uv.tolist(), strict=True)
    ]


_MAPS = {
    **urban._MAPS,
    "Atlassash": "2c3a64f3096cc01ce985de9b899b187fe1c84dfe1f53c280357034a697b5c3a9",
    "Atlasworkshop": "c83cfef7efe598c123676484130fca22cdb366fc55fefacebb8070395e53433c",
    "Clay": "37f90c9a946fea045164c6c5749ae2512d4676e0c5231f859981732b5ed2d3ee",
    "Plum": "e2822c9bd302b5a8b83ec41fa1fda1303aea8d755b7aa8b2fa9a09ea51e7d3b1",
}


def comparator_finishes(palette):
    """Pre-register the linear RGB maps, which have no paired normal map."""
    materials = urban._manifest()["materials"]
    for key in (*_MAPS, "Iron", "Ivory", "Stone", "Teal", "Trim"):
        source = materials[key]
        name = "phase2_" + key
        color = [255 * (1.055 * c ** (1 / 2.4) - 0.055) for c in source["color"][:3]]
        entry = palette[name] = {"color": color, "rough": source["roughness"]}
        if key not in _MAPS:
            continue
        path = urban.TEXTURES / source["texture"]
        urban._checked(path, _MAPS[key])
        entry["texture"] = path.relative_to(ROLL.parents[1]).as_posix()
        if "bpy" in sys.modules:
            data = sys.modules["bpy"].data
            if not data.materials.get(name):
                material = data.materials.new(name)
                tree = material.node_tree
                node = tree.nodes.new("ShaderNodeTexImage")
                node.image = data.images.load(str(path), check_existing=True)
                node.image.colorspace_settings.name = "Non-Color"
                bs = tree.nodes["Principled BSDF"]
                bs.inputs["Roughness"].default_value = entry["rough"]
                tree.links.new(node.outputs["Color"], bs.inputs["Base Color"])


def _outline(site, ring):
    return [[round(t, 3) for t in local(site, [*p, 0])[:2]] for p in ring]


def _section(points):
    """One-metre bands of mixed roof returns, plus full-span section fits."""
    from manhattan.sites import np
    from residential.site_evidence import _describe
    from roof_check import gable

    result = _describe(points)
    for axis, label in enumerate(("x", "y")):
        u, z = points[:, axis], points[:, 2]
        center = float((min(u) + max(u)) / 2)
        fit = gable(u - center, z)
        fit["axis_m"] = round(center + fit.pop("offset_m"), 3)
        bands = np.floor(u).astype(int)
        result[label] = {
            "gable": fit,
            # Each row contains start, count, p10, p50, p90 (local Z).
            "bands": [
                [
                    int(i),
                    int(sum(bands == i)),
                    *np.quantile(z[bands == i], [0.1, 0.5, 0.9]).round(3).tolist(),
                ]
                for i in np.unique(bands)
            ],
        }
    return result


def _terrain(site):
    from manhattan.sites import np, require
    from residential.site_evidence import _heights, surfaces

    shift = [
        sum(site["front_span"]) / 2,
        (site["curb_y"] + max(y for x, y in site["envelope"])) / 2,
        0,
    ]
    frame = dict(site["frame"], origin=world(site, shift))
    layers = {
        key: tris + shift for key, tris in surfaces(dict(site, frame=frame)).items()
    }
    xs = sorted(
        set(house_sites.STATIONS + shops.STATIONS + [-12, -10, 20])
        | {i / 2 for i in range(-12, int(site["front_span"][1] * 2) + 13)}
    )
    curb = site["curb_y"]
    outer, inner = site["walk"]
    limit = int(max(y for x, y in site["envelope"])) + 3
    ys = [curb - 10, curb - 5, curb - 0.5, outer + 0.2, inner - 0.2, inner]
    ys += [i / 2 for i in range(-50, 2 * limit + 1) if i / 2 > inner + 0.05]
    xy = [(x, y) for y in ys for x in xs]
    z = _heights(np.concatenate(list(layers.values())), xy)
    require(np.isfinite(z).all(), "Incomplete terrain " + site["ref"])
    site["stations"] = xs
    site["grade_mm"] = [
        [round(y, 3), *row]
        for y, row in zip(
            ys, np.rint(z * 1000).astype(int).reshape(-1, len(xs)).tolist(), strict=True
        )
    ]
    # Walk gaps are measured at the center of the straightened slab.
    probe = np.arange(xs[0], xs[-1] + 0.005, 0.01)
    slab = _heights(
        layers[site["walk_material"]], [(x, (outer + inner) / 2) for x in probe]
    )
    edges = np.where(np.diff(np.r_[False, ~np.isfinite(slab), False]))[0].reshape(-1, 2)
    site["walk_gaps"] = [
        [round(float(probe[a]), 2), round(float(probe[b - 1]), 2)] for a, b in edges
    ]


def generate():
    from manhattan.sites import BASE, ROOT, load, np, read, require, save, sh
    from residential.site_evidence import _context, _returns
    from roof_check import returns

    pins = load(ROOT / "Art/World/R3a/evidence.json")["pins"]
    plans = {p["id"]: p for p in read(BASE + "plan.json", pins)["buildings"]}
    roads = read("Saved/roads6/plan/region.json", pins)["links"]
    sample = _sample()["sites"]
    ids = [row["id"] for row in sample]
    require(set(ids) == SURVEY.keys(), "Survey differs from the selected sites")
    # 320 Wolfe lacks a footprint field. Its original vertical faces contain
    # the 10-edge exterior and a 4-edge inner ring, both at full precision.
    seed = plans["VGIN:2316799"]
    corners = [a[:2] for a, b, c in seed["seed_triangles"] if a[2] == b[2] < c[2]]
    require(len(corners) == 14, "Changed seed loops")
    seed.update(footprint=corners[:10], holes=[corners[10:]])
    context = _context(plans, pins)
    context[seed["id"]] = sh.Polygon(seed["footprint"], seed["holes"])
    context["VGIN:2316783"] = sh.Polygon(corners[10:])
    cloud = returns({k: plans[k] for k in ids})
    result, samples = {}, {}
    for row in sample:
        key, ref = row["id"], row["ref"]
        address = row["address"].removesuffix(" Street")
        edge, link, sill, curb, width, span = SURVEY[key]
        aux = set(row["auxiliary_ids"])
        plan = plans[key]
        ring = np.roll(plan["footprint"], -edge, axis=0)
        right = ring[1] - ring[0]
        frame = {
            "origin": [*ring[0].tolist(), sill],
            "right": (right / np.linalg.norm(right)).tolist(),
        }
        site = result[key] = {
            "id": key,
            "ref": ref,
            "address": address,
            "frame": frame,
            "edge": edge,
            "tiles": [plan["context"]["tile"][2:]],
            "road": link,
            "street": roads[str(link)]["name"],
            "curb_y": curb,
            "walk": [round(curb + 0.18, 3), round(curb + 0.18 + width, 3)],
            "walk_material": "SiteSlab",
            "surround": {"ground": "grass"},
            "deck": 0,
            "neighbors": [],
            "auxiliary": [],
        }
        if ref in ("T04", "T06", "T07"):
            site["tiles"].append("C314")
        if ref in ("T04", "T07"):
            site["tiles"].append("C2")
        if ref == "T03":
            site.update(
                right_road=789050,
                right_road_span=[6.78, 13.35],
                surround={"ground": "lot"},
            )
            aux.add("VGIN:2317003")
        if ref == "T09":
            site.update(walk_material="SiteBrick", surround={"ground": "lot"})
        if ref == "T10":
            site.update(surround={"ground": "lot"})
        outline = _outline(site, ring)
        require(
            context[key].is_valid and context[key].exterior.is_ccw,
            "Invalid outline " + key,
        )
        span = max(span, outline[1][0])
        site.update(
            envelope=outline,
            footprint=outline,
            width=outline[1][0],
            holes=[_outline(site, loop) for loop in plan.get("holes", [])],
        )
        for near, poly in context.items():
            if key == near or not poly.dwithin(context[key], 10):
                continue
            shape = sh.orient_polygons(poly)
            top = plans.get(near, {}).get("context", {}).get("seed_top", sill + 3)
            part = {
                "id": near,
                "eave": round(top - sill, 3),
                "footprint": _outline(site, list(shape.exterior.coords)[:-1]),
                "overlap_m2": round(poly.intersection(context[key]).area, 6),
            }
            if ref == "T03" and near == "VGIN:2317003":
                part.update(
                    inventory_parent="VGIN:2317000",
                    contested=True,
                    note="Sophia entrance projection compared with 518 only for this trial. Resolve its association with 516 before adoption.",
                )
            if ref == "T10" and near == "VGIN:2321883":
                part["note"] = (
                    "Open pump canopy excluded from both views. A solid proxy would block the storefront."
                )
                site["omitted"] = [part]
                continue
            site["auxiliary" if near in aux else "neighbors"].append(part)
        require(aux == {p["id"] for p in site["auxiliary"]}, "Missing part " + key)
        left = min(
            [0]
            + [
                x
                for p in site["auxiliary"]
                if p["id"] in FRONT_PARTS.get(key, ())
                for x, y in p["footprint"]
                if abs(y) < 0.05
            ]
        )
        site.update(front_span=[left, span], frontage=round(span - left, 3))
        require(
            site["street"] == address.split(" ", 1)[1] + " St", "Street mismatch " + key
        )
        street = sh.LineString(_outline(site, roads[str(link)]["xy"]))
        center = (left + span) / 2
        crossing = street.intersection(
            sh.LineString([(center, curb), (center, curb - 15)])
        )
        require(not crossing.is_empty, "Reversed frontage " + key)
        _terrain(site)
        pts = _returns(site, plan, cloud, plan["ground"])
        if site["holes"]:
            pts = pts[
                sh.contains_xy(
                    sh.Polygon(outline, site["holes"]).buffer(-0.35), *pts[:, :2].T
                )
            ]
        samples[key] = pts
        site["lidar"] = _section(pts)
        site["source"] = {
            "data": "VGIN Q4 2026 footprints and Q3 roads, CC0. 3DEP 2022-12-27, public domain.",
            "grade": "R2 walk, R3 terrain, WP road. Straightened curb and sill estimate.",
            "prior": "Uncorrected regional02 near triangles of "
            + ", ".join(_parts(site))
            + ".",
            "prior_street": (plan.get("access") or {}).get("road"),
            "prior_ground": round(plan["ground"], 3),
        }
        print(
            site["ref"],
            address,
            site["width"],
            site["walk_gaps"],
            site["lidar"]["z10_50_90_m"],
        )
    save(OUT / "sites.json", result)
    np.savez(OUT / "points.npz", **samples)


if __name__ == "__main__":
    generate()
