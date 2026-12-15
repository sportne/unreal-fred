"""Derive the visual-only scenery extent from bare-earth sightlines out of the playable area.

Bare earth ignores buildings and trees, so visibility is overestimated (conservative for scenery).
Writes Saved/phase4c/boundary/scenery.json and scenery_local.geojson.
"""
import json

import common  # noqa: F401
import shapely as sh
from shapely.geometry import mapping, shape

from common import OUT, np, read_json, write_json
from grid import dem_grid, cell_centers

EYE = 1.7
MAXR = 5000.0
NEAR = 1200.0


def main():
    z, B, step = dem_grid(10)
    H, W = z.shape
    zf = np.where(np.isfinite(z), z, np.nanmedian(z))
    feats = read_json(OUT / "boundary/boundary_local.geojson")["features"]
    play = shape(next(f for f in feats if f["properties"]["name"] == "playable_draft")["geometry"])
    vps = [play.exterior.interpolate(s) for s in np.arange(0, play.exterior.length, 150)]
    minx, miny, maxx, maxy = play.bounds
    for x in np.arange(minx, maxx, 400):
        for y in np.arange(miny, maxy, 400):
            p = sh.Point(x, y)
            if play.contains(p):
                vps.append(p)
    vis = np.zeros((H, W), bool)
    angles = np.radians(np.arange(0, 360, 0.5))
    rs = np.arange(step, MAXR, step / 2)
    for p in vps:
        c0 = (p.x - B[0]) / step - 0.5; r0 = (B[3] - p.y) / step - 0.5
        if not (0 <= c0 < W and 0 <= r0 < H):
            continue
        ze = zf[int(r0), int(c0)] + EYE
        cc = c0 + np.outer(np.sin(angles), rs) / step
        rr = r0 - np.outer(np.cos(angles), rs) / step
        ok = (cc >= 0) & (cc < W - 1) & (rr >= 0) & (rr < H - 1)
        ci = np.clip(np.round(cc).astype(int), 0, W - 1); ri = np.clip(np.round(rr).astype(int), 0, H - 1)
        zz = zf[ri, ci]
        ang = (zz - ze) / rs[None, :]
        runmax = np.maximum.accumulate(np.where(ok, ang, -np.inf), axis=1)
        seen = ok & (ang >= runmax - 1e-6)
        vis[ri[seen], ci[seen]] = True
    X, Y = cell_centers(B, step)
    # Polygonize visible cells coarsely at 50 m
    k = 5
    hv = vis[: H // k * k, : W // k * k].reshape(H // k, k, W // k, k).mean((1, 3)) > 0.05
    polys = []
    for r in range(hv.shape[0]):
        for c in range(hv.shape[1]):
            if hv[r, c]:
                x0 = B[0] + c * k * step; y1 = B[3] - r * k * step
                polys.append(sh.box(x0, y1 - k * step, x0 + k * step, y1))
    visible = sh.union_all(polys).buffer(60).buffer(-30)
    near = play.buffer(NEAR)
    scen = sh.union_all([visible.intersection(play.buffer(MAXR)), near]).difference(play)
    scen = scen.intersection(sh.box(*B)).buffer(0)
    tier_near = scen.intersection(near)
    tier_far = scen.difference(near)
    write_json(OUT / "boundary/scenery_local.geojson", dict(type="FeatureCollection", features=[
        dict(type="Feature", properties=dict(name="scenery_near", rule=f"within {NEAR:.0f} m of playable edge: terrain, roads, building masses, tree cover"), geometry=mapping(tier_near)),
        dict(type="Feature", properties=dict(name="scenery_far", rule=f"bare-earth visible from playable viewpoints within {MAXR:.0f} m: terrain, coarse massing / canopy"), geometry=mapping(tier_far)),
    ]), compact=True)
    np.save(OUT / "work/visible10.npy", vis)
    rep = dict(status="PROPOSED scenery extent (visual only, no collision/navigation)",
               viewpoints=len(vps), eye_m=EYE, max_range_m=MAXR, near_m=NEAR,
               near_km2=round(tier_near.area / 1e6, 2), far_km2=round(tier_far.area / 1e6, 2),
               bounds=[round(v) for v in scen.bounds],
               visible_fraction_of_world=round(float(vis.mean()), 3),
               caveat="bare-earth; DEM extent clips sightlines at the world bbox (flag if visible cells touch the bbox)",
               touches_world_edge=bool(vis[0].any() or vis[-1].any() or vis[:, 0].any() or vis[:, -1].any()))
    write_json(OUT / "boundary/scenery.json", rep)
    print(json.dumps(rep, indent=1))


if __name__ == "__main__":
    main()
