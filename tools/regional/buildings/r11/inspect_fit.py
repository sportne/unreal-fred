"""Independent offline checks of placed R9 triangles in world ENZ metres.

Plan overlaps assume opaque neighbors of unknown height. Grade and eave
samples cannot establish collision, watertightness or a route to the street.
All tolerances below are screening choices for this trial.
"""

import json
import sys
from functools import cache
from pathlib import Path

ROLLOUT = Path(__file__).resolve().parents[4] / "Saved/regional-rollout"
sys.path.append(str(ROLLOUT / "R9/sites/lib"))
import numpy as np
import shapely as sh

OPENINGS = {"fitted_door", "fitted_window", "r9_sash", "r9_display"}
ROOFS = {"r9_hip", "r9_shed", "roof_slate"}


@cache
def stock():
    meshes = json.loads((ROLLOUT / "R9/kit/transfer.json").read_bytes())["meshes"]
    return {
        k: np.array([t[1:] for t in v["tri"]]).reshape(-1, 3, 5)[:, :, :3] for k, v in meshes.items()
    }


def axes(p):
    a = np.radians(p["yaw"])
    c, s = np.cos(a), np.sin(a)
    return np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]])


def intersects(tris, lo, hi):
    """Exact triangle vs axis-aligned box using the separating axis theorem."""
    mask = ((tris.max(1) >= lo) & (tris.min(1) <= hi)).all(1)
    if not mask.any():
        return mask
    v = tris[mask] - (hi + lo) / 2
    edges = v - np.roll(v, 1, axis=1)
    normal = np.cross(edges[:, 0], edges[:, 1])
    cross = np.cross(edges[:, :, None], np.eye(3)).reshape(-1, 9, 3)
    directions = np.concatenate([normal[:, None], cross], axis=1)
    radius = abs(directions) @ ((hi - lo) / 2)
    proj = directions @ v.transpose(0, 2, 1)
    mask[mask] = ((proj.min(2) <= radius) & (proj.max(2) >= -radius)).all(1)
    return mask


def eave_gaps(rows, meshes, roof):
    """Sample top wall strips and gable slopes against the roof skin.

    Include gable infill at panel tops. At complex junctions a lower roof
    can mask a gap. Report apparent separation as a review flag.
    """
    tops = {}
    points, slopes, buried, attic = [], [], [], []
    for p, tri in zip(rows, meshes):
        if "/attic/front/panel/" in p["id"] and p["mesh"] == "wall_unit":
            attic.append(tri)
        if p["mesh"] == "wall_unit" and "/panel/" in p["id"]:
            key = p["id"].split("/panel/")[0]
            if key not in tops or tri[..., 2].max() > tops[key][..., 2].max():
                tops[key] = tri
        if p["mesh"] == "gable":
            left, right, peak = tri[0]
            # Only the two interior half-rakes can terminate behind the attic panel.
            for end, tag in ((left, "/attic/right"), (right, "/attic/left")):
                (buried if p["id"].endswith(tag) else slopes).append((end + peak) / 2)
            slopes.append(peak)
    for tri in tops.values():
        ends = tri.reshape(-1, 3)
        a, b = np.unique(ends[ends[:, 2] == ends[:, 2].max()], axis=0)
        points.extend([a * t + b * (1 - t) for t in (0.1, 0.5, 0.9)])
    if not len(roof):
        return []
    # Include gable infill and integral rake faces, including vertical triangles.
    caps = [t for p, t in zip(rows, meshes) if p["mesh"] == "gable" or p["id"].endswith("/fill")]
    sill = [t for p, t in zip(rows, meshes) if "/attic/front/panel/0/" in p["id"]]
    skin = np.concatenate([roof, *caps, *sill])
    interior = np.concatenate([roof, *attic]) if attic else roof
    return [
        pt.round(3).tolist()
        for pts, target in ((points, skin), (slopes, roof), (buried, interior))
        for pt in pts
        if not intersects(target, pt - 0.04, pt + 0.04).any()
    ]


def inspect_fit(rows, neighbors, grade):
    issues, warnings = set(), set()
    result = {
        "triangles": 0,
        "windows": 0,
        "doors": 0,
        "obstructions": {},
        "distant_hits": {},
        "facing_neighbors": [],
        "encroachments": [],
        "detached": [],
        "rises_m": [],
    }
    if (
        not rows
        or len({r["id"] for r in rows}) != len(rows)
        or len({r["site"] for r in rows}) != 1
        or any(
            p["mesh"] not in stock()
            or min(p["scale"]) <= 0
            or not np.isfinite([*p["loc"], *p["scale"], p["yaw"]]).all()
            for p in rows
        )
    ):
        return dict(result, issues=["invalid placements"], warnings=[])

    meshes = [stock()[p["mesh"]] * p["scale"] @ axes(p) + p["loc"] for p in rows]
    tris = np.concatenate(meshes)
    owners = np.repeat(np.arange(len(rows)), list(map(len, meshes)))
    result["triangles"] = len(tris)
    roofs = [
        (p["mesh"] in ROOFS and "/porch/" not in p["id"])
        or (p["mesh"] == "molding" and "/roof/" in p["id"] and p["id"].endswith("/cap"))
        for p in rows
    ]
    kinds = np.array([p["mesh"] for p in rows])[owners]
    roof = tris[np.asarray(roofs)[owners]]
    canopy_parts = [
        p["mesh"] in {"r9_porch_roof", "r9_hood"} or (p["mesh"] in ROOFS and "/porch/" in p["id"])
        for p in rows
    ]
    canopies = tris[np.asarray(canopy_parts)[owners]]
    walls = kinds == "wall_unit"
    plans = [sh.MultiPoint(t.reshape(-1, 3)[:, :2]).convex_hull for t in meshes]
    bases, stairs, cover = [], [], []
    samples, bounds = [], []

    def probe(xy, z, kind):
        samples.extend(xy)
        bounds.extend([(z, kind)] * len(xy))

    inset = neighbors.buffer(-0.001)
    for p, tri, poly, is_roof in zip(rows, meshes, plans, roofs):
        key, mesh = p["id"], p["mesh"]
        # Broad phase only. Test actual projected faces, including vertical walls.
        if poly.intersects(neighbors) and any(
            sh.MultiPoint(t[:, :2]).convex_hull.intersects(inset) for t in tri
        ):
            result["encroachments"].append(key)
            issues.add("neighbor encroachment")
        if is_roof:
            cover.append(poly)
        elif mesh == "molding" and p["solid"]:
            probe(sh.get_coordinates(poly.segmentize(0.75)), tri[..., 2].min(), "footing")
            if "/steps/" in key or key.endswith("/landing") or "/porch/" in key:
                stairs.append((poly, tri[..., 2].max()))
                probe(sh.get_coordinates(poly.segmentize(0.4)), tri[..., 2].max(), "landing")
            else:
                bases.append(poly)

    for i, (p, tri) in enumerate(zip(rows, meshes)):
        key, mesh = p["id"], p["mesh"]
        if mesh not in OPENINGS:
            continue

        door = mesh == "fitted_door"
        result["doors" if door else "windows"] += 1
        frame = axes(p)
        origin = np.asarray(p["loc"])
        # The two jambs and head of each fitted part start at y=0.
        local = stock()[mesh] * p["scale"]
        edge = local[local[..., 1] == 0]
        w, _, h = edge.max(0)
        depth = local[..., 1].max()
        if depth < 0.06:
            issues.add("shallow reveal")
        relative = (tris - origin) @ frame.T
        lo = np.array([-w + 0.001, -2, 0.001])
        hi = np.array([w - 0.001, depth, h - 0.001])
        blocked = intersects(relative, lo, hi) & (owners != i)
        if blocked.any():
            result["obstructions"][key] = [rows[j]["id"] for j in np.unique(owners[blocked])]
            issues.add("blocked opening")
        limit = relative[..., 1].min()
        if limit < -2:
            lo[1], hi[1] = limit, -2
            distant = intersects(relative, lo, hi)
            if distant.any():
                result["distant_hits"][key] = [rows[j]["id"] for j in np.unique(owners[distant])]
                warnings.add("same-building sightline beyond 2 m")
        # Verify wall contact at both jambs, sill and head independent of casing.
        wall = relative[walls]
        for pt in np.array(
            [[w + 0.01, 0, h / 2], [-w - 0.01, 0, h / 2], [0, 0, -0.01], [0, 0, h + 0.01]]
        ):
            if not intersects(wall, pt - 0.002, pt + 0.002).any():
                issues.add("detached opening")
                result["detached"].append(key)
                break

        def world(xy, frame=frame, origin=origin):
            return np.asarray(xy) @ frame[:2, :2] + origin[:2]

        strip = sh.Polygon(world([[-w, 0], [-w, -3], [w, -3], [w, 0]]))
        if strip.intersection(neighbors).area > 0.001:
            result["facing_neighbors"].append(key)
            warnings.add("neighbor within 3 m of opening")
        if not door:
            # The sill projects beyond the aperture and can meet a lower roof.
            sill = local[local[..., 2] < 0]
            lo, hi = sill.min(0), sill.max(0)
            hi[2] = 0
            if any(intersects((part - origin) @ frame.T, lo, hi).any() for part in (roof, canopies)):
                issues.add("roof clips sill")
            probe(
                world([[x, y] for x in (lo[0], 0, hi[0]) for y in (lo[1], 0)]),
                origin[2] + lo[2],
                "sill",
            )
            continue

        # Follow the straight approach through landing and treads in door space.
        approach = []
        for plan, top in stairs:
            pts = (sh.get_coordinates(plan) - origin[:2]) @ frame[:2, :2].T
            left, front = pts.min(0)
            right, back = pts.max(0)
            if left < 0 < right and front < -0.01:
                approach.append((-back, -front, left, right, top))
        last, level = 0, tri[..., 2].min()
        x0, x1 = -w, w
        if not approach or abs(level - min(approach)[4]) > 0.005:
            issues.add("entry threshold lacks landing")
        for start, end, x0, x1, z in sorted(approach):
            rise = float(level - z)
            if (
                abs(last - start) > 0.01
                or not -0.005 <= rise <= 0.22
                or x0 > -w + 0.001
                or x1 < w - 0.001
            ):
                issues.add("entry landing or tread mismatch")
            result["rises_m"].append(round(rise, 4))
            last, level = end, z
        probe(world([[x, -last] for x in (x0, 0, x1)]), level, "toe")

    if result["doors"] != 1:
        issues.add("expected one entry")
    if not result["windows"]:
        issues.add("missing windows")
    gap = sh.union_all(bases).difference(sh.union_all(cover).buffer(0.001)).area
    result["unroofed_m2"] = round(gap, 5)
    if gap > 0.01 or not cover or not bases:
        issues.add("roof or base coverage")
    result["eave_gap_samples"] = eave_gaps(rows, meshes, roof)
    if result["eave_gap_samples"]:
        warnings.add("possible roof separation")
    try:
        terrain = grade(np.asarray(samples).tolist())
        if len(terrain) != len(samples) or not np.isfinite(terrain).all():
            raise ValueError("missing terrain")
        for kind in ("sill", "footing", "toe", "landing"):
            diffs = [float(z - g) for (z, k), g in zip(bounds, terrain) if k == kind]
            if not diffs:
                continue
            result[kind + "_above_grade_m"] = [round(min(diffs), 4), round(max(diffs), 4)]
            if kind == "landing" and min(diffs) < -0.005:
                issues.add("buried step or landing")
            if kind == "toe" and (min(diffs) < -0.005 or max(diffs) > 0.22):
                issues.add("entry rise at grade")
            if kind == "sill" and min(diffs) < 0.07:
                issues.add("low sill")
            if kind == "footing" and max(diffs) > 0.005:
                issues.add("floating footing")
    except ValueError:
        issues.add("grade unavailable")
    return dict(result, issues=sorted(issues), warnings=sorted(warnings))
