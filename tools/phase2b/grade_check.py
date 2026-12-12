"""Compare the pre-edit 2B grid with a rebuilt surfaces.json. No Unreal needed."""
import json
from collections import Counter
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "Saved/phase2b"
sys.path.insert(0, str(ROOT / "tools/phase2a"))
import terrain as T
import buildings
import numpy as np
import shapely as sh
from scipy.spatial import cKDTree

MATERIALS = ("road", "alley", "sidewalk", "square", "ground")
LIMIT = .5602
PROBES = {
    "photo_3_recess": (29.8, 91.6),
    "photo_3_high_patch": (32, 94.5),
    "alley_north_corner": (50.25, 30),
    "alley_mouth": (8, 42),
    "alley_exit": (48, 42),
    "square": (64, 42),
    "terrace_lower": (69, 41),
    "terrace_upper": (74, 41),
    "north_lower": (85, 22.5),
    "north_upper": (91, 22.5),
    "church_hall": (70.8, 69.7),
    "church_link": (61, 69.7),
    "church_nave": (61, 90.5),
    "george_sidewalk": (55, 112),
}


def location(u, v):
    # Approximate screening labels. Real transitions still need field checks.
    if 49.25 <= u <= 50.25 and 25 <= v <= 33:
        return "Provisional break north of alley"
    if 84 <= u <= 94 and 19 <= v <= 26.25:
        return "North steps flank or landing tie-in"
    if 67 <= u <= 78 and 37 <= v <= 45:
        return "Terrace steps flank or landing tie-in"
    if 67 <= u <= 78 and 26 <= v <= 56:
        return "Terrace grade break outside modeled flight"
    if 45 <= u <= 54 and 25 <= v <= 38:
        return "Alley north corner, possible interpolation artifact"
    if 48 <= u <= 92 and 110 <= v <= 116:
        return "George by church, check wall or grade break"
    if 78 <= u <= 92 and 55 <= v <= 59:
        return "South museum passage, check steps"
    if 51 <= u <= 78 and 56 <= v <= 59:
        return "Square by church, check boundary"
    if 75 <= u <= 94 and 8 <= v < 19:
        return "Upper plaza toward William, check grade break"
    if 9 <= u <= 50 and 37 <= v <= 45:
        return "Caroline alley"
    return "Review against local observations"


def grades(mesh, solid):
    tri = np.asarray(mesh["vertices"])[mesh["faces"]]
    uv = tri[:, :, :2] @ T.AXES.T
    # Even a narrow exposed sliver counts. Do not use a centroid test at walls.
    exposed = ~sh.covers(solid, sh.polygons(uv))
    tri, uv = tri[exposed], uv[exposed]
    n = np.cross(tri[:, 1]-tri[:, 0], tri[:, 2]-tri[:, 0])
    assert (n[:, 2] > 0).all(), mesh["name"]
    slope = np.linalg.norm(n[:, :2], axis=1) / n[:, 2]
    centers = uv.mean(axis=1)
    # Require the entire triangle in the exception strip, allowing 0.1 mm
    # for decimal rounding of the east and north coordinates in the export.
    strip = ((uv >= np.array([49.25, 25]) - .0001) &
             (uv <= np.array([50.25, 33]) + .0001)).all(axis=(1, 2))
    steep = slope > LIMIT
    report = dict(triangles=len(tri), buried=int((~exposed).sum()),
                  above_limit_in_strip=int((steep & strip).sum()),
                  above_limit_elsewhere=int((steep & ~strip).sum()),
                  max_outside_strip=round(float(slope[~strip].max()), 6),
                  above_0_3=int((slope > .3).sum()),
                  above_0_5=int((slope > .5).sum()), max_grade=round(float(slope.max()), 5))
    # Report every distinct peak at least three meters apart.
    peaks, used = [], np.zeros(len(tri), dtype=bool)
    for i in np.argsort(-slope):
        if peaks and slope[i] <= .3:
            break
        if used[i]:
            continue
        used |= np.linalg.norm(centers-centers[i], axis=1) < 3
        peaks.append(dict(uv=centers[i].round(2).tolist(), grade=round(float(slope[i]), 5),
                          area=location(*centers[i])))
    print(mesh["kind"], report, peaks[0])
    return dict(**report, peaks=peaks, above_0_5_by_area=dict(
        Counter(location(*p) for p in centers[slope > .5])))


def observations():
    src = np.load(T.LIDAR / "returns.npy")
    valid = (src[:, 3] == 2) & (src[:, 4] == 0) & ((src[:, 6].astype(int) & 4) == 0)
    uv = src[valid, :2] @ T.AXES.T
    inside = ((uv >= T.GRID.min(axis=0)) & (uv <= T.GRID.max(axis=0))).all(axis=1)
    return uv[inside], src[valid, 2][inside]


def evaluate(path, uv, z, solid, original=False):
    print(path.name)
    if original and not path.exists():
        import surfaces
        meshes = surfaces.build(original=True)["meshes"]
    else:
        meshes = json.loads(path.read_bytes())["meshes"]
    layers = {m["kind"]: m for m in meshes if m["kind"] in (*MATERIALS, "stairs")
              and m.get("collision", True)}
    assert all(layers[k]["visible"] for k in MATERIALS)
    xyz = np.unique(np.vstack([m["vertices"] for m in layers.values()]), axis=0)
    distance, ids = cKDTree(xyz[:, :2] @ T.AXES.T).query(T.GRID)
    assert distance.max() < .001 and len(np.unique(ids)) == len(xyz) == len(T.GRID)
    heights = xyz[ids, 2]
    # Test the hidden walkable ramps too. The visible stair risers have no collision.
    stats = {k: grades(layers[k], solid) for k in (*MATERIALS, "stairs")}
    # In-sample agreement with the same observations used to build the terrain.
    # Use the continuous ramp height in place of visible treads for these residuals.
    residual = T.surface(uv, heights) - z
    classes = T.classify(uv)
    errors = {}
    for k in ("all", *MATERIALS):
        e = residual if k == "all" else residual[classes == k]
        errors[k] = dict(count=len(e), bias_m=round(float(e.mean()), 4),
                         mae_m=round(float(abs(e).mean()), 4),
                         p95_abs_m=round(float(np.percentile(abs(e), 95)), 4))
    print("Ground returns", errors["all"])
    return dict(grades=stats, residuals_by_grid_material=errors), heights


def wall_profile(before, after):
    """Same plan points in both meshes, independent of the NOAA heights."""
    cloud = np.load(T.LIDAR / "noaa_uvz.npy")
    cloud = cloud[(cloud[:, 1] >= 91.6) & (cloud[:, 1] < 93.6)]
    bounds = [29.8, 30.8, 31.8, 32.8, 33.8, 34.8, 36]
    rows = []
    for left, right in zip(bounds, bounds[1:]):
        points = cloud[(cloud[:, 0] >= left) & (cloud[:, 0] < right)]
        row = dict(u_min=left, u_max=right, count=len(points),
                   noaa_p10_m=round(float(np.percentile(points[:, 2], 10)), 3))
        for key, heights in (("before_m", before), ("after_m", after)):
            row[key] = round(float(np.median(T.surface(points[:, :2], heights))), 3)
        rows.append(row)
    return rows


def main():
    uv, z = observations()
    _, outlines = buildings.inputs()
    solid = sh.union_all(list(outlines.values()))
    sh.prepare(solid)
    baseline, before = evaluate(OUT / "before-terrain.json", uv, z, solid, original=True)
    current, after = evaluate(OUT / "surfaces.json", uv, z, solid)
    xy = np.array(list(PROBES.values()))
    d, ids = cKDTree(uv).query(xy, k=8)
    probes = {}
    for i, (a, b) in enumerate(zip(T.surface(xy, before), T.surface(xy, after))):
        name = list(PROBES)[i]
        probes[name] = dict(uv=PROBES[name], before_m=round(float(a), 4),
                            after_m=round(float(b), 4), delta_m=round(float(b-a), 4),
                            nearest_distance_m=round(float(d[i, 0]), 3),
                            nearest8_median_z_m=round(float(np.median(z[ids[i]])), 3))
        print(name, probes[name])
    failures = sum(s["above_limit_elsewhere"] for s in current["grades"].values())
    report = dict(before=baseline, after=current, controls=probes,
                  grade_limit=LIMIT, exposed_violations=failures,
                  changed_over_1cm=int((abs(after-before) > .01).sum()),
                  max_change_m=round(float(abs(after-before).max()), 4))
    if (T.LIDAR / "noaa_uvz.npy").exists():
        report["wall_profile"] = wall_profile(before, after)
    (OUT / "grade-check.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    if failures:
        raise SystemExit(f"{failures} exposed triangles exceed {LIMIT:.2%} outside the break")


if __name__ == "__main__":
    main()
