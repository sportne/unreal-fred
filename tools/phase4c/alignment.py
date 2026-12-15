"""Critical alignment audit (read-only on inputs). Writes Saved/phase4c/alignment/alignment.json.

1. Horizontal registration VGIN footprints vs USGS LiDAR: grid-search the shift that maximises
   elevated (roof) returns inside footprints. A peak away from (0,0) means a frame/datum offset.
2. DEM (3DEP export) vs sparse EPT classified ground across playable and near scenery, per 500 m tile,
   with outliers and seams, plus a horizontal DEM shift search on slopes.
3. Estimated bridge decks (greybox) vs EPT non-ground returns over water.
4. Grade separation at exits from bare-earth DEM profiles (a bridge leaves a dip in the upper road).
"""
import json
from collections import defaultdict

import common  # noqa: F401
import shapely as sh
from shapely.geometry import shape

import dem
import layers
from common import OUT, np, read_json, write_json

AD = OUT / "alignment"


def load_ept():
    import greybox
    a, src = greybox.load_ept()
    return a, src


def footprint_registration(a, play):
    blds = [b for b in layers.buildings() if play.contains(b["geom"].centroid) and b["geom"].area > 150]
    blds = blds[:: max(1, len(blds) // 1500)]
    union = sh.union_all([b["geom"].buffer(0) for b in blds])
    sel = sh.contains_xy(union.envelope.buffer(30), a[:, 0], a[:, 1])
    p = a[sel]
    g = dem.best(p[:, :2])
    hi = p[(p[:, 2] - g > 3.0) & (p[:, 3] != 2)]
    lo = p[(np.abs(p[:, 2] - g) < 0.3) & (p[:, 3] == 2)]
    prep = sh.prepared.prep(union) if hasattr(sh, "prepared") else None
    res = {}
    best = (None, -1)
    for dx in np.arange(-2.0, 2.01, 0.5):
        for dy in np.arange(-2.0, 2.01, 0.5):
            fin = sh.contains_xy(union, hi[:, 0] - dx, hi[:, 1] - dy).mean()
            gin = sh.contains_xy(union, lo[:, 0] - dx, lo[:, 1] - dy).mean()
            score = fin - gin
            res[f"{dx:+.1f},{dy:+.1f}"] = round(float(score), 4)
            if score > best[1]:
                best = ((float(dx), float(dy)), float(score))
    return dict(footprints=len(blds), roof_returns=int(len(hi)), ground_returns=int(len(lo)),
                best_shift_m=best[0], best_score=round(best[1], 4), score_at_zero=res["+0.0,+0.0"],
                note="score = share of elevated returns inside footprints minus share of ground returns inside; shift applied to footprints (east, north)")


def dem_vs_ground(a, play, near):
    gnd = a[a[:, 3] == 2]
    zone = np.where(sh.contains_xy(play, gnd[:, 0], gnd[:, 1]), 1, np.where(sh.contains_xy(near, gnd[:, 0], gnd[:, 1]), 2, 0))
    gnd, zone = gnd[zone > 0], zone[zone > 0]
    d = dem.best(gnd[:, :2]) - gnd[:, 2]
    ok = np.isfinite(d)
    gnd, zone, d = gnd[ok], zone[ok], d[ok]
    out = {}
    for z, nm in ((1, "playable"), (2, "near")):
        dd = d[zone == z]
        out[nm] = dict(n=int(len(dd)), p01=round(float(np.percentile(dd, 1)), 3), p10=round(float(np.percentile(dd, 10)), 3),
                       p50=round(float(np.percentile(dd, 50)), 3), p90=round(float(np.percentile(dd, 90)), 3),
                       p99=round(float(np.percentile(dd, 99)), 3), share_abs_gt_0_5m=round(float((np.abs(dd) > 0.5).mean()), 4))
    # per-tile medians (seams between DEM source tiles / surveys show as tile-level steps)
    tiles = defaultdict(list)
    for (x, y), v in zip(gnd[:, :2], d):
        tiles[(int(np.floor(x / 500)), int(np.floor(y / 500)))].append(v)
    tm = {f"{i:+03d}_{j:+03d}": round(float(np.median(v)), 3) for (i, j), v in tiles.items() if len(v) > 200}
    worst = sorted(tm.items(), key=lambda kv: -abs(kv[1]))[:8]
    out["tile_median_range_m"] = [min(tm.values()), max(tm.values())]
    out["worst_tiles"] = worst
    # horizontal DEM registration: shift the ground points and minimise robust spread on slopes
    gy = dem.best(gnd[:, :2] + [0, 1]) - dem.best(gnd[:, :2] - [0, 1])
    gx = dem.best(gnd[:, :2] + [1, 0]) - dem.best(gnd[:, :2] - [1, 0])
    slope = np.hypot(gx, gy) / 2
    s = gnd[(slope > 0.15) & (zone == 1)]
    s = s[:: max(1, len(s) // 20000)]
    best = None
    for dx in np.arange(-1.5, 1.51, 0.5):
        for dy in np.arange(-1.5, 1.51, 0.5):
            r = dem.best(s[:, :2] + [dx, dy]) - s[:, 2]
            mad = float(np.nanmedian(np.abs(r - np.nanmedian(r))))
            if best is None or mad < best[1]:
                best = ((float(dx), float(dy)), mad)
    out["slope_registration"] = dict(points=int(len(s)), best_shift_m=best[0], mad_at_best=round(best[1], 3),
                                     mad_at_zero=round(float(np.nanmedian(np.abs((dem.best(s[:, :2]) - s[:, 2]) - np.nanmedian(dem.best(s[:, :2]) - s[:, 2])))), 3),
                                     note="shift added to LiDAR xy before sampling DEM; (0,0) best = DEM and LiDAR co-registered")
    return out


def bridge_decks(a, river):
    out = []
    diag = read_json(OUT / "greybox/diagnostics.json")["bridges"]
    tiles = {}
    for p in sorted((OUT / "greybox/tiles").glob("T_*.json")):
        d = json.loads(p.read_bytes())
        for m in d["meshes"]:
            if m["kind"] in ("road", "rail"):
                for o in m["objects"]:
                    if o.get("bridge"):
                        v = np.asarray(m["vertices"]); f = np.asarray(m["faces"])[o["face_start"]:o["face_start"] + o["face_count"]]
                        tiles[o["id"]] = (o.get("name"), v[f].reshape(-1, 3))
    nonground = a[(a[:, 3] != 2) & (a[:, 3] != 9)]
    for oid, (name, vv) in sorted(tiles.items()):
        poly = sh.MultiPoint(vv[:, :2]).convex_hull
        over = poly.intersection(river)
        if over.area < 20:
            continue
        sel = sh.contains_xy(over, nonground[:, 0], nonground[:, 1])
        pts = nonground[sel]
        model = float(np.median(vv[sh.contains_xy(over.buffer(2), vv[:, 0], vv[:, 1]), 2])) if len(vv) else np.nan
        if len(pts) >= 5:
            # deck = dominant upper surface of returns over water (exclude birds/lights: use 30-70th pct of upper cluster)
            z = pts[:, 2]
            zup = z[z > np.percentile(z, 40)]
            obs = float(np.median(zup))
            out.append(dict(id=oid, name=name, returns=int(len(pts)), lidar_deck_m=round(obs, 2), model_deck_m=round(model, 2),
                            diff_m=round(model - obs, 2)))
        else:
            out.append(dict(id=oid, name=name, returns=int(len(pts)), model_deck_m=round(model, 2), lidar_deck_m=None,
                            diff_m=None, note="too few returns over water in the sparse sample"))
    return out


def grade_levels(exits, us1va3):
    """For grade-separated exits, compare bare-earth DEM dips along each road across the crossing."""
    roads = {r["id"]: r for r in layers.roads()}
    out = []
    for e in exits:
        if e["kind"] not in ("road_under", "road_over", "ramp", "rail", "trail") and "UNKNOWN" not in e["level"]:
            continue
        pt = sh.Point(*e["local_xy"])
        cross = None
        side = None
        if e["source"] == "VGIN_RCL":
            side = roads[int(e["source_ids"][0])]["geom"]
        elif e["source"] == "NTAD_NARN":
            side = next((r["geom"] for r in layers.rail() if str(r["id"]) == e["source_ids"][0]), None)
        if side is None:
            continue
        inter = side.intersection(us1va3)
        pts = [p for p in sh.get_parts(inter) if p.geom_type == "Point" and p.distance(pt) < 150]
        if not pts:
            out.append(dict(id=e["id"], name=e["name"], result="no physical crossing with US 1 / VA 3 centrelines within 150 m (edge crossing only)", level_was=e["level"]))
            continue
        cross = min(pts, key=lambda p: p.distance(pt))

        def dip(line):
            s0 = line.project(cross)
            ss = np.array([s0 - 40, s0 - 25, s0, s0 + 25, s0 + 40])
            ss = ss[(ss >= 0) & (ss <= line.length)]
            if len(ss) < 3:
                return None
            xy = np.array([line.interpolate(s).coords[0] for s in ss])
            z = dem.best(xy)
            zc = float(dem.best(np.array([[cross.x, cross.y]]))[0])
            ends = np.nanmean([z[0], z[-1]])
            return round(float(ends - zc), 2)
        main_line = min(sh.get_parts(us1va3), key=lambda g: g.distance(cross))
        d_main, d_side = dip(main_line), dip(side)
        zc = float(dem.best(np.array([[cross.x, cross.y]]))[0])
        if d_main is not None and d_main > 2.0 and (d_side is None or d_side < 1.0):
            res = "boundary road is on a structure (dip in bare earth) -> exit passes UNDER"
        elif d_side is not None and d_side > 2.0 and (d_main is None or d_main < 1.0):
            res = "exit road is on a structure -> exit passes OVER"
        elif d_main is not None and d_side is not None and abs(d_main) < 1 and abs(d_side) < 1:
            res = "no dip on either road: likely at grade (or culvert)"
        else:
            res = "ambiguous"
        out.append(dict(id=e["id"], name=e["name"], level_was=e["level"], dem_dip_mainline_m=d_main, dem_dip_exit_m=d_side,
                        ground_at_crossing_m=round(zc, 2), result=res, crossing_xy=[round(cross.x, 1), round(cross.y, 1)]))
    return out


def main():
    AD.mkdir(parents=True, exist_ok=True)
    bd = {f["properties"]["name"]: shape(f["geometry"]) for f in read_json(OUT / "boundary/boundary_local.geojson")["features"]}
    sc = {f["properties"]["name"]: shape(f["geometry"]) for f in read_json(OUT / "boundary/scenery_local.geojson")["features"]}
    play, near, river = bd["playable_draft"], sc["scenery_near"], bd["river_nhd"]
    a, src = load_ept()
    exits = read_json(OUT / "boundary/exits.json")
    us1va3 = sh.union_all([r["geom"] for r in layers.roads() if layers.route_class(r)])
    rep = dict(lidar_sample=src)
    rep["footprint_vs_lidar"] = footprint_registration(a, play)
    print("footprints", rep["footprint_vs_lidar"], flush=True)
    rep["dem_vs_lidar_ground"] = dem_vs_ground(a, play, near)
    print("dem", json.dumps(rep["dem_vs_lidar_ground"])[:800], flush=True)
    rep["bridge_decks"] = bridge_decks(a, river)
    print("bridges", rep["bridge_decks"], flush=True)
    rep["grade_levels"] = grade_levels(exits, us1va3)
    for g in rep["grade_levels"]:
        print("level", g, flush=True)
    write_json(AD / "alignment.json", rep)


if __name__ == "__main__":
    main()
