"""Recheck the compact shop records against local R11 inputs (desktop Python)."""

import json
import sys
from hashlib import sha256

if __package__:
    from . import build, sites
else:
    import build
    import sites

sys.path.insert(0, str(sites.HERE.parent / "r11"))
from experiment import grade, np, sh
from inspect_fit import ROOFS, axes, stock

INPUT_SHA = "dd9675c36b62021dd89482054332bcf867467623faa515f839b7d0194675029b"


def top_skin(triangles, xy):
    """Highest intersection of vertical rays with the supplied triangles."""
    z = np.full(len(xy), -np.inf)
    for a, b, c in triangles:
        d = np.stack([b - a, c - a])
        if abs(np.linalg.det(d[:, :2])) < 1e-10:
            continue
        w = (xy - a[:2]) @ np.linalg.inv(d[:, :2])
        hit = (w.min(axis=1) >= -1e-8) & (w.sum(axis=1) <= 1 + 1e-8)
        z[hit] = np.maximum(z[hit], a[2] + w[hit] @ d[:, 2])
    if not np.isfinite(z).all():
        raise ValueError("Missing roof or ground coverage")
    return z


def roof_errors(site, rows, points):
    old = np.concatenate(
        [
            (stock()[r["mesh"]] * r["scale"]) @ axes(r) + r["loc"]
            for r in rows
            if r["mesh"] in ROOFS or r["id"].endswith("/cap")
        ]
    )
    new = np.array([face for r in site["roofs"] for face in r["faces"]])
    errors = [abs(top_skin(t, points[:, :2]) - points[:, 2]) for t in (old, new)]
    y = points[:, 1]
    result = {}
    for label, mask in (
        ("all", y >= 0),
        ("front_0_10", y < 10),
        ("rear_12_plus", y >= 12),
    ):
        result[label] = {"count": int(mask.sum())}
        for model, err in zip(("r11", "proposed"), errors):
            p50, p90 = np.quantile(err[mask], [0.5, 0.9])
            result[label][model] = {
                "median_m": round(float(p50), 3),
                "p90_m": round(float(p90), 3),
            }
    return result


def check_grades(site, tile, approaches):
    """Reproduce the walk and road samples. R11 terrain has holes at paved streets."""
    root = sites.ROLL.parents[1]
    name = f"SM_WP_{tile}_terrain_block"
    index = json.loads((sites.ROLL / "R3/grade/index.json").read_bytes())[name]
    rec = json.loads((sites.ROLL / "R2-test/mesh_map.json").read_bytes())[name]
    raw = (root / rec["readback"]["path"]).read_bytes()
    pub = (root / index["publish"]).read_bytes()
    if (
        sha256(raw).hexdigest() != index["readback"]["sha256"]
        or sha256(pub).hexdigest() != index["publish_sha256"]
    ):
        raise ValueError("Road or sidewalk source changed")
    data = np.frombuffer(
        raw, dtype=[("slot", "<i4"), ("xyz", "<f4", (3, 3)), ("uv", "<f4", 6)]
    )
    brick = data["xyz"][data["slot"] == rec["labels"].index("SiteBrick")]
    walk = (brick.astype(float) + rec["actor_origin_ue_cm"]) / [100, -100, 100] + [
        0,
        0,
        10,
    ]
    road = next(
        r for r in json.loads(pub)["meshes"] if r["name"] == f"SM_WP_{tile}_road_block"
    )
    street = np.array(road["vertices"])[road["faces"]]

    def en(xy):
        return np.array([sites.world(site, [x, y, 0])[:2] for x, y in xy])

    rows = site["grade_mm"]
    xy = en([(x, r[0]) for r in rows for x in sites.STATIONS])
    n = len(sites.STATIONS)
    z = np.concatenate(
        (
            top_skin(street, xy[: 3 * n]),
            top_skin(walk, xy[3 * n : 5 * n]),
            grade(xy[5 * n :]),
        )
    )
    datum = site["frame"]["origin"][2]
    if not np.array_equal(np.rint((z - datum) * 1000), np.array(rows)[:, 1:].ravel()):
        raise ValueError("Grade sample changed")
    front = [(x, y) for x in np.linspace(2, 6, 21) for y in np.linspace(-0.3, 0.3, 21)]
    dz = (
        np.array([sites.grade(site, x, y) for x, y in front]) + datum - grade(en(front))
    )
    # Verify the actual entrance stations as well as the generic face grid.
    # A change to the side door can otherwise move the step outside that grid.
    contacts = {}
    for name, path in approaches.items():
        x, y, _ = path["walk"]
        sample = [(x + dx, y) for dx in (-0.55, 0, 0.55)]
        walk_z = top_skin(walk, en(sample)) - datum
        x, y, toe_z = path["toe"]
        foot_z = np.asarray(grade(en([(x + dx, y) for dx in (-0.55, 0, 0.55)]))) - datum
        if min(toe_z - foot_z) <= 0 or max(toe_z - foot_z) > 0.18:
            raise ValueError("Step misses the source terrain")
        contacts[name] = {
            "walk_error_m": round(
                float(max(abs(walk_z - [sites.grade(site, *p) for p in sample]))), 4
            ),
            "first_rise_m": round(float(max(toe_z - foot_z)), 4),
        }
    return {
        "samples": len(z),
        "entry_grid": len(front),
        "max_entry_error_mm": round(float(abs(dz).max() * 1000), 2),
        "approach_contacts": contacts,
    }


def compare(site, rows, record):
    plan = record["plan"]
    source = sh.Polygon([sites.local(site, [*p, 0])[:2] for p in plan["footprint"]])
    proposed = sh.Polygon(site["footprint"])
    plates = [sh.Polygon(f["footprint"]) for f in site["floors"]]
    patches = [sh.Polygon(t) for r in site["roofs"] for t in r["faces"]]
    roof = sh.union_all(patches)
    envelope = sh.union_all(plates)
    if (
        roof.symmetric_difference(envelope).area > 1e-6
        or sum(p.area for p in patches) - roof.area > 1e-6
    ):
        raise ValueError("Roof gap or overlapping faces")
    neighbors = sh.transform(
        sh.geometry.shape(record["neighbors"]),
        lambda xy: np.array([sites.local(site, [*p, 0])[:2] for p in xy]),
    )
    pts = np.array([sites.local(site, p) for p in record["xyz"]])
    # Same 0.35 m inset and 2.2 m clearance as r11/experiment.py.
    # Retain mixed returns at the steps to expose residual uncertainty.
    inside = sh.contains_xy(source.buffer(-0.35), *pts[:, :2].T)
    high = pts[:, 2] + site["frame"]["origin"][2] > plan["ground"] + 2.2
    description = build.read(sites.HERE / "buildings.json")[site["id"]]
    paths = build.assemble(site, description)["approaches"]
    for path in paths.values():
        strip = sh.LineString([path["walk"][:2], path["door_plane"][:2]]).buffer(
            0.55, cap_style="flat"
        )
        if not neighbors.disjoint(strip):
            raise ValueError("Approach intersects the original neighborhood")
    return {
        "address": site["address"],
        "original_placements": len(rows),
        "original_overlap_m2": round(source.intersection(neighbors).area, 6),
        "new_overlap_m2": envelope.intersection(neighbors).area,
        "footprint_iou": round(
            source.intersection(proposed).area / source.union(proposed).area, 6
        ),
        "max_outline_shift_mm": round(source.hausdorff_distance(proposed) * 1000, 2),
        "grade": check_grades(site, plan["context"]["tile"][2:], paths),
        "roof_absolute_errors": roof_errors(site, rows, pts[inside & high]),
        "confidence": site["source"],
    }


def audit():
    source = (sites.R11 / "inputs.json").read_bytes()
    if sha256(source).hexdigest() != INPUT_SHA:
        raise ValueError("Unexpected R11 study inputs")
    records = json.loads(source)
    models = sites.load_sites()
    prior = sites.comparator(models)
    return {k: compare(s, prior[k], records[k]) for k, s in models.items()}


if __name__ == "__main__":
    result = audit()
    sites.OUT.mkdir(parents=True, exist_ok=True)
    (sites.OUT / "site-results.json").write_text(
        json.dumps(result, indent=2, allow_nan=False), encoding="utf-8"
    )
    print(json.dumps(result, indent=2))
