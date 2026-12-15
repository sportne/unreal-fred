"""Compare the legacy linear pilot transform with the proposed city tmerc frame.

Writes Saved/phase4c/coordinates/coordinates.json (+ csv of test points).
Horizontal and vertical differences are reported separately; numerical round-trip
error is separated from source accuracy.
"""
import csv
import json

import common  # noqa: F401
import shapely as sh
from pyproj import Geod, Transformer

import dem
import layers
from common import (OUT, ROOT, TMERC, linear, np, to_local, to_lonlat, read_json, write_json)

CD = OUT / "coordinates"


def lonlat_of_linear(xy):
    return np.asarray(xy) / common.SCALE + common.ORIGIN


def main():
    CD.mkdir(parents=True, exist_ok=True)
    pts = []
    ring = read_json(ROOT / "data/market-square.geojson")["features"][0]["geometry"]["coordinates"][0]
    for i, c in enumerate(ring[:-1]):
        pts.append(("ring_v%d" % i, "pilot ring vertex (street join)", c))
    for f in read_json(ROOT / "data/footprints.geojson")["features"]:
        for i, c in enumerate(f["geometry"]["coordinates"][0][:-1:3]):
            pts.append((f"fp{f['properties'].get('OBJECTID')}_{i}", "pilot footprint vertex", c))
    # outer street joins: endpoints of RCL segments touching the ring (William, Caroline, George, Princess Anne)
    rl = layers.roads()
    rring = sh.Polygon(to_local(np.array(ring)))
    for r in rl:
        if r["geom"].distance(rring.exterior) < 1 and r["name"] in ("William St", "Caroline St", "George St", "Princess Anne St"):
            for k in (0, -1):
                ll = to_lonlat(np.array(r["geom"].coords[k]))
                pts.append((f"join_{r['id']}_{k}", f"{r['name']} segment end", list(ll)))
    bd = read_json(OUT / "boundary/boundary_report.json")["bounds"]
    for nm, (x, y) in {"play_sw": (bd[0], bd[1]), "play_ne": (bd[2], bd[3]), "play_nw": (bd[0], bd[3]), "play_se": (bd[2], bd[1]),
                       "scen_sw": (-6500, -4500), "scen_ne": (4500, 6000), "scen_nw": (-6500, 6000), "scen_se": (4500, -4500)}.items():
        pts.append((nm, "world extent corner", list(to_lonlat(np.array([x, y])))))
    ll = np.array([p[2][:2] for p in pts], float)
    old = linear(ll)
    new = to_local(ll)
    d = new - old
    back = to_lonlat(new)
    geod = Geod(ellps="WGS84")
    # round trip (numerical) error in meters
    _, _, rt = geod.inv(ll[:, 0], ll[:, 1], back[:, 0], back[:, 1])
    # true geodesic distance from origin vs planar distance in each frame
    az, baz, gd = geod.inv(np.full(len(ll), common.ORIGIN[0]), np.full(len(ll), common.ORIGIN[1]), ll[:, 0], ll[:, 1])
    pl_new = np.hypot(*new.T); pl_old = np.hypot(*old.T)
    # projection factors at test points
    from pyproj import Proj
    fac = Proj(TMERC).get_factors(ll[:, 0], ll[:, 1])
    rows = []
    for i, (pid, kind, _) in enumerate(pts):
        rows.append(dict(id=pid, kind=kind, lon=round(ll[i, 0], 8), lat=round(ll[i, 1], 8),
                         old_x=round(old[i, 0], 3), old_y=round(old[i, 1], 3), new_x=round(new[i, 0], 3), new_y=round(new[i, 1], 3),
                         dx=round(d[i, 0], 4), dy=round(d[i, 1], 4), dh=round(float(np.hypot(*d[i])), 4),
                         roundtrip_m=float(f"{rt[i]:.2e}"), geodesic_m=round(gd[i], 3),
                         dist_err_new=round(pl_new[i] - gd[i], 4), dist_err_old=round(pl_old[i] - gd[i], 4),
                         scale_k=round(float(fac.meridional_scale[i]), 8), convergence_deg=round(float(fac.meridian_convergence[i]), 5)))
    with open(CD / "points.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader(); w.writerows(rows)

    def stat(kind_pred):
        sel = [r for r in rows if kind_pred(r["kind"])]
        return dict(n=len(sel), max_dh_m=max(r["dh"] for r in sel), mean_dh_m=round(float(np.mean([r["dh"] for r in sel])), 4),
                    max_roundtrip_m=max(r["roundtrip_m"] for r in sel),
                    max_abs_dist_err_new_m=max(abs(r["dist_err_new"]) for r in sel),
                    max_abs_dist_err_old_m=max(abs(r["dist_err_old"]) for r in sel))

    # Datum handling check: WGS84 lon/lat -> UTM via EPSG:4326 vs treating as NAD83 (EPSG:4269)
    t84 = Transformer.from_crs("EPSG:4326", "EPSG:26918", always_xy=True)
    t83 = Transformer.from_crs("EPSG:4269", "EPSG:26918", always_xy=True)
    e1 = np.array(t84.transform(*common.ORIGIN)); e2 = np.array(t83.transform(*common.ORIGIN))

    # Vertical: compare pilot authored ground (3M4 site meshes, z + instance 10 m -> NAVD88) with DEM at same place
    vert = vertical_check()
    ue_max = max(abs(100 * new[:, 0]).max(), abs(100 * new[:, 1]).max())
    out = dict(
        status="PROPOSED frame; owner/coordinator acceptance pending",
        proposed_frame=TMERC,
        legacy_frame="x=(lon+77.45962408)*87469.00659678514, y=(lat-38.30369769)*111002.2313198129",
        ue_conversion="(100x, -100y, 100(z-10)) unchanged; z = NAVD 88 m",
        axes="+x east, +y true north at the anchor; grid convergence reported at each point",
        pilot_block=stat(lambda k: k.startswith("pilot")),
        street_joins=stat(lambda k: "segment end" in k or "ring" in k),
        world_corners=stat(lambda k: "corner" in k),
        float32_check=dict(max_abs_ue_cm=round(float(ue_max)), ulp_cm=float(np.spacing(np.float32(ue_max))),
                           note="float32 spacing at far corner; UE5 LWC uses doubles for actor transforms"),
        datum_note=dict(wgs84_vs_nad83_at_anchor_m=round(float(np.hypot(*(e1 - e2))), 3),
                        note="pyproj applies no WGS84<->NAD83(2011) shift by default here; source lon/lat (VGIN, NHD, NTAD) are treated alike. A ~1 m real datum offset is a SOURCE accuracy item, not numerical."),
        vertical=vert,
        recommendation=("Adopt tmerc for world layers; pilot assets keep their existing coordinates. "
                        "Inside the pilot the frames differ by < max_dh shown (sub-centimetre), so the block need not move. "
                        "Correct incoming layers, never the block."),
    )
    write_json(CD / "coordinates.json", out)
    print(json.dumps({k: out[k] for k in ("pilot_block", "street_joins", "world_corners", "float32_check", "datum_note", "vertical")}, indent=1))


def vertical_check():
    site = read_json(ROOT / "Saved/phase3m4/site/site.json")
    inst = {i["mesh"]: i["position"] for i in site["instances"]}
    out = {}
    for m in site["meshes"]:
        v = np.asarray(m["vertices"], float).reshape(-1, 3)
        pos = np.asarray(inst.get(m["name"], [0, 0, 0]))
        v = v + pos
        # these vertices are in the legacy linear frame -> convert to tmerc
        xy = to_local(lonlat_of_linear(v[:, :2]))
        sel = np.arange(len(v))[:: max(1, len(v) // 3000)]
        z_dem = dem.best(xy[sel])
        dz = v[sel, 2] - z_dem
        ok = np.isfinite(dz)
        if ok.sum():
            out[m["name"]] = dict(n=int(ok.sum()), p10=round(float(np.percentile(dz[ok], 10)), 3),
                                  p50=round(float(np.percentile(dz[ok], 50)), 3), p90=round(float(np.percentile(dz[ok], 90)), 3),
                                  max_abs=round(float(np.abs(dz[ok]).max()), 3))
    out["_note"] = ("authored z (vertex + instance offset, NAVD88 m) minus 3DEP DEM (2 m export, bilinear). Positive = authored above DEM. "
                    "Curbs/upstands and DEM smoothing contribute; road/ground medians are the meaningful figure.")
    return out


if __name__ == "__main__":
    main()
