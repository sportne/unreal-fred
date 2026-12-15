"""100 m coverage audit across the playable draft and scenery extent + DEM vs ground checks.

Writes Saved/phase4c/coverage/{grid.json, coverage.json, dem_checks.json}.
Classes distinguish missing data from genuine open space; every unresolved class gets a fallback + confidence.
"""
import json

import common  # noqa: F401
import shapely as sh
from shapely.geometry import shape

import dem
import layers
from common import LIDAR, OUT, ROOT, np, read_json, to_local, write_json
from grid import WORLD

CELL = 100
CV = OUT / "coverage"
AXES = np.array([[-2, -1], [1, -2]]) / np.sqrt(5)


def wesm_polys():
    import shapefile
    from pyproj import CRS, Transformer
    out = {}
    for nm in ("VA_NorthernVA_2_B22", "VA_NorthernVA_3_B22", "VA_NorthernVA_1_B22"):
        crs = CRS.from_wkt((LIDAR / f"{nm}.prj").read_text())
        t = Transformer.from_crs(crs, "EPSG:4326", always_xy=True)
        r = shapefile.Reader(str(LIDAR / nm))
        g = sh.union_all([shape(s.__geo_interface__).buffer(0) for s in r.shapes()])
        g = sh.transform(g, lambda a: np.column_stack(t.transform(a[:, 0], a[:, 1])))
        out[nm] = sh.transform(g, lambda a: to_local(a)).buffer(0)
    return out


def overture_buildings():
    import overture
    from shapely import wkb
    t = overture.table("building", ["id", "height", "num_floors", "geometry", "sources"])
    gs = [sh.transform(wkb.loads(g.as_py()), lambda a: to_local(a)) for g in t.column("geometry")]
    gs = [g if g.is_valid else sh.make_valid(g).buffer(0) for g in gs]
    return gs, t.column("height").to_pylist(), t.column("num_floors").to_pylist()


def main():
    CV.mkdir(parents=True, exist_ok=True)
    bfe = read_json(OUT / "boundary/boundary_local.geojson")["features"]
    play = shape(next(f for f in bfe if f["properties"]["name"] == "playable_draft")["geometry"])
    sfe = read_json(OUT / "boundary/scenery_local.geojson")["features"]
    near = shape(sfe[0]["geometry"]); far = shape(sfe[1]["geometry"])
    river = shape(next(f for f in bfe if f["properties"]["name"] == "river_nhd")["geometry"])
    allwater = sh.union_all([w["geom"] for w in layers.water_nhd()]).buffer(0)
    city = sh.transform(shape(read_json(ROOT / "Saved/research/review/city_0.json")["features"][0]["geometry"]), lambda a: to_local(a))
    wesm = wesm_polys()
    blds = layers.buildings()
    bt = sh.STRtree([b["geom"] for b in blds])
    og, oh, of = overture_buildings()
    ov_box = sh.Polygon(to_local(np.array([(-77.5329, 38.2684), (-77.4462, 38.2684), (-77.4462, 38.3269), (-77.5329, 38.3269)])))
    ot = sh.STRtree(og)
    roads = layers.roads(); rt = sh.STRtree([r["geom"] for r in roads])

    x0, y0, x1, y1 = WORLD
    cells = []
    for y in np.arange(y0, y1, CELL):
        for x in np.arange(x0, x1, CELL):
            box = sh.box(x, y, x + CELL, y + CELL)
            c = box.centroid
            if play.intersects(box):
                zone = "playable"
            elif near.intersects(box):
                zone = "scenery_near"
            elif far.intersects(box):
                zone = "scenery_far"
            else:
                continue
            cells.append((x, y, box, zone))
    # DEM validity per cell (sample 5x5)
    off = (np.arange(5) + 0.5) * CELL / 5
    rows = []
    for x, y, box, zone in cells:
        xx, yy = np.meshgrid(x + off, y + off)
        xy = np.column_stack([xx.ravel(), yy.ravel()])
        z2 = dem.sample(xy, 2); z4 = dem.sample(xy, 4)
        dem_ok = float(np.isfinite(np.where(np.isfinite(z2), z2, z4)).mean())
        bi = bt.query(box, predicate="intersects")
        b_area = sum(blds[i]["geom"].intersection(box).area for i in bi)
        b_src = sorted({blds[i]["src"] for i in bi})
        oi = ot.query(box, predicate="intersects")
        o_area = sum(og[i].intersection(box).area for i in oi)
        o_h = sum(1 for i in oi if oh[i] is not None or of[i] is not None)
        wfrac = allwater.intersection(box).area / box.area
        rfrac = river.intersection(box).area / box.area
        rlen = sum(roads[i]["geom"].intersection(box).length for i in rt.query(box, predicate="intersects"))
        in_city = city.intersection(box).area / box.area
        lidar = [k for k, g in wesm.items() if g.intersects(box)]
        # classification
        if wfrac > 0.9:
            cls, fb, conf = "water", "flat water plane at NHD/DEM level", "high"
        elif dem_ok < 0.99:
            cls, fb, conf = "terrain_gap", "fill from 4 m export / neighbouring tiles; flag", "low"
        elif b_area > 0:
            if o_area > 2.5 * b_area + 300:
                cls, fb, conf = "built_partial_gap", "VGIN under-represents Overture/OSM area here; check imagery before adding", "medium"
            else:
                cls, fb, conf = "built", "VGIN footprints", "high" if "vgin_city" in b_src else "medium"
        elif o_area > 150:
            cls, fb, conf = "missing_buildings", "Overture/OSM shows buildings that VGIN lacks; reference-only until terms reviewed", "low"
        elif not ov_box.contains(box):
            cls, fb, conf = "open_unverified", "terrain + roads; VGIN empty, no independent building source here", "low"
        else:
            cls, fb, conf = ("open_space" if rlen < 50 else "open_or_streets"), "terrain + roads only (both VGIN and Overture empty)", "medium"
        rows.append(dict(x=int(x), y=int(y), zone=zone, cls=cls, fallback=fb, confidence=conf, dem_valid=round(dem_ok, 2),
                         bldg_n=len(bi), bldg_area=round(b_area), bldg_src=b_src, ovt_area=round(o_area), ovt_with_height=o_h,
                         water=round(wfrac, 2), river=round(rfrac, 2), road_m=round(rlen), city=round(in_city, 2), lidar=lidar))
    write_json(CV / "grid.json", rows, compact=True)
    summ = {}
    for r in rows:
        s = summ.setdefault(r["zone"], {})
        s[r["cls"]] = s.get(r["cls"], 0) + 1
    lid = {}
    for r in rows:
        k = "+".join(sorted(x.split("_")[2] for x in r["lidar"])) or "none"
        lid.setdefault(r["zone"], {}).setdefault(k, 0)
        lid[r["zone"]][k] += 1
    # building counts per zone (whole features, by centroid)
    cnt = {"playable": {}, "scenery_near": {}, "scenery_far": {}}
    for b in blds:
        c = b["geom"].centroid
        z = "playable" if play.contains(c) else "scenery_near" if near.contains(c) else "scenery_far" if far.contains(c) else None
        if z:
            cnt[z][b["src"]] = cnt[z].get(b["src"], 0) + 1
    ov_cnt = {}
    for i, g in enumerate(og):
        c = g.centroid
        z = "playable" if play.contains(c) else "scenery_near" if near.contains(c) else "scenery_far" if far.contains(c) else None
        if z:
            e = ov_cnt.setdefault(z, dict(n=0, with_height=0))
            e["n"] += 1; e["with_height"] += int(oh[i] is not None or of[i] is not None)
    rcount = {}
    for r in roads:
        c = r["geom"].interpolate(0.5, normalized=True)
        z = "playable" if play.contains(c) else "scenery_near" if near.contains(c) else "scenery_far" if far.contains(c) else None
        if z:
            rcount[z] = rcount.get(z, 0) + 1
    rep = dict(cell_m=CELL, cells=len(rows), classes_by_zone=summ, lidar_workunits_by_zone=lid,
               vgin_buildings_by_zone=cnt, overture_buildings_by_zone=ov_cnt, vgin_road_segments_by_zone=rcount,
               notes=["VGIN outside-city query returned 21,327 of 21,354 records (27 missing pages/ordering); flagged",
                      "Overture buildings come from OSM (ODbL) / Microsoft ML; reference for gap detection and heights only until reuse is approved",
                      "Overture extract bbox ends at lon -77.446 / lat 38.327: east-bank and north scenery have no Overture cross-check (treated as 'no evidence', not open space)"])
    rep["dem_checks"] = dem_checks()
    write_json(CV / "coverage.json", rep)
    print(json.dumps(rep, indent=1)[:5000])


def dem_checks():
    """DEM vs USGS classified ground (2022 EPT pilot crop) and NOAA 2023 on road strips near the pilot."""
    out = {}
    a = np.load(LIDAR / "returns.npy")
    keep = (a[:, 3] == 2) & (a[:, 4] == 0) & ((a[:, 6].astype(int) & 4) == 0)
    pts_lin = a[keep, :2]; zg = a[keep, 2]
    noaa = np.load(LIDAR / "noaa_uvz.npy")
    noaa_lin = noaa[:, :2] @ AXES; zn = noaa[:, 2]
    roads = layers.roads()
    road_area = sh.union_all([r["geom"].buffer(2.5) for r in roads if r["mtfcc"] in ("S1400", "S1200LOC", "S1200PRI")])
    for label, lin, z in (("usgs_ept_ground_2022", pts_lin, zg), ("noaa_2023_unclassified", noaa_lin, zn)):
        ll = lin / common.SCALE + common.ORIGIN
        xy = to_local(ll)
        on = sh.contains_xy(road_area, xy[:, 0], xy[:, 1])
        sel = np.where(on)[0]
        if len(sel) > 40000:
            sel = sel[np.linspace(0, len(sel) - 1, 40000).astype(int)]
        res = {}
        for cell in (2, 4):
            d = dem.sample(xy[sel], cell) - z[sel]
            d = d[np.isfinite(d)]
            if label.startswith("noaa"):
                # unclassified: use a 1 m grid low percentile proxy by trimming top 40%
                d = np.sort(d)[int(0.4 * len(d)):] if len(d) else d
            res[f"dem{cell}m_minus_points"] = dict(n=int(len(d)), p10=round(float(np.percentile(d, 10)), 3), p50=round(float(np.percentile(d, 50)), 3),
                                                  p90=round(float(np.percentile(d, 90)), 3), max_abs=round(float(np.abs(d).max()), 3),
                                                  share_over_0_25m=round(float((np.abs(d) > 0.25).mean()), 3)) if len(d) else "no overlap"
        out[label] = res
    out["note"] = ("Point sets cover only the pilot crop (186 m) - city-wide DEM validation needs further EPT sampling; "
                   "NOAA is unclassified so a trimmed upper subset approximates ground (DEM - point > 0 means DEM above points).")
    return out


if __name__ == "__main__":
    main()
