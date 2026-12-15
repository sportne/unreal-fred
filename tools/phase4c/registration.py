"""Footprint-vs-LiDAR horizontal registration in detail (quadrants, low vs tall, authored 2B block).

Writes Saved/phase4c/alignment/registration.json. Read-only.
"""
import json

import common  # noqa: F401
import shapely as sh
from shapely.geometry import shape

import dem
import layers
from alignment import load_ept
from common import OUT, ROOT, np, read_json, write_json
from protect import mesh_polys


def search(polys, a, step=0.25, span=2.0):
    union = sh.union_all(polys)
    env = union.envelope.buffer(10)
    p = a[sh.contains_xy(env, a[:, 0], a[:, 1])]
    g = dem.best(p[:, :2])
    hi = p[(p[:, 2] - g > 3.0) & (p[:, 3] != 2)]
    lo = p[(np.abs(p[:, 2] - g) < 0.3) & (p[:, 3] == 2)]
    # only points near footprint edges are informative
    ring = union.boundary.buffer(3)
    hi = hi[sh.contains_xy(ring, hi[:, 0], hi[:, 1])]
    lo = lo[sh.contains_xy(ring, lo[:, 0], lo[:, 1])]
    best, grid = None, {}
    for dx in np.arange(-span, span + 1e-6, step):
        for dy in np.arange(-span, span + 1e-6, step):
            s = sh.contains_xy(union, hi[:, 0] - dx, hi[:, 1] - dy).mean() - sh.contains_xy(union, lo[:, 0] - dx, lo[:, 1] - dy).mean()
            grid[(round(dx, 2), round(dy, 2))] = s
            if best is None or s > best[1]:
                best = ((round(float(dx), 2), round(float(dy), 2)), float(s))
    z0 = grid[(0.0, 0.0)]
    return dict(n_polys=len(polys), edge_roof_returns=int(len(hi)), edge_ground_returns=int(len(lo)),
                best_shift_m=best[0], score_best=round(best[1], 4), score_zero=round(float(z0), 4),
                gain=round(best[1] - float(z0), 4))


def main():
    a, _ = load_ept()
    bd = {f["properties"]["name"]: shape(f["geometry"]) for f in read_json(OUT / "boundary/boundary_local.geojson")["features"]}
    play = bd["playable_draft"]
    blds = [b for b in layers.buildings() if play.contains(b["geom"].centroid) and b["geom"].area > 120]
    gb = {}
    for p in sorted((OUT / "greybox/tiles").glob("T_*.json")):
        for m in json.loads(p.read_bytes())["meshes"]:
            if m["kind"].startswith("building"):
                for o in m["objects"]:
                    gb[o["id"]] = o.get("height_m", 0)
    out = {}
    cx, cy = np.median([b["geom"].centroid.x for b in blds]), np.median([b["geom"].centroid.y for b in blds])
    for nm, f in {"NE": lambda c: c.x >= cx and c.y >= cy, "NW": lambda c: c.x < cx and c.y >= cy,
                  "SE": lambda c: c.x >= cx and c.y < cy, "SW": lambda c: c.x < cx and c.y < cy}.items():
        sel = [b["geom"] for b in blds if f(b["geom"].centroid)][::3]
        out[f"quadrant_{nm}"] = search(sel, a)
        print(nm, out[f"quadrant_{nm}"], flush=True)
    low = [b["geom"] for b in blds if 0 < gb.get(f"VGIN:{b['id']}", 0) <= 7][::3]
    tall = [b["geom"] for b in blds if gb.get(f"VGIN:{b['id']}", 0) >= 12]
    out["low_le_7m"] = search(low, a); print("low", out["low_le_7m"], flush=True)
    out["tall_ge_12m"] = search(tall, a); print("tall", out["tall_ge_12m"], flush=True)
    # authored pilot buildings (2B transfer, legacy linear frame -> tmerc) and VGIN footprints in the same area
    b2 = read_json(ROOT / "Art/MarketSquare-2B.json")
    auth = [mesh_polys(np.asarray(m["vertices"], float), m["faces"]) for m in b2["meshes"] if m["kind"] in ("building", "church", "museum")]
    out["authored_2B_buildings"] = search(auth, a); print("authored", out["authored_2B_buildings"], flush=True)
    ctx = [mesh_polys(np.asarray(m["vertices"], float), m["faces"]) for m in b2["meshes"] if m["kind"] == "context"]
    out["authored_2B_context"] = search(ctx, a); print("context", out["authored_2B_context"], flush=True)
    area = sh.union_all(ctx + auth).envelope.buffer(20)
    vg = [b["geom"] for b in layers.buildings() if area.contains(b["geom"].centroid)]
    out["vgin_same_area"] = search(vg, a); print("vgin same area", out["vgin_same_area"], flush=True)
    write_json(OUT / "alignment/registration.json", out)


if __name__ == "__main__":
    main()
