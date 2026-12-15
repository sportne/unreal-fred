"""Bounded public retrievals for Phase 4C into Saved/phase4c/raw.

Each source runs independently; a failure is recorded and the others continue.
Usage: python tools/phase4c/retrieve.py [source ...]
"""
import json
import sys
import time
from urllib.parse import urlencode

from common import RAW, OUT, write_json, fetch, read_json

# Scenery query window (WGS 84). Generous around the River / US 1 / VA 3 area.
BBOX = (-77.530, 38.255, -77.405, 38.350)
UTM = "EPSG:26918"   # NAD83 / UTM 18N for DEM export requests

ARC = {
    "vgin_rcl": "https://vginmaps.vdem.virginia.gov/arcgis/rest/services/VA_Base_Layers/VBMP_RCL/FeatureServer/5",
    "vgin_bldg": "https://vginmaps.vdem.virginia.gov/arcgis/rest/services/VA_Base_Layers/VA_Building_Footprints/FeatureServer/0",
    "narn_rail": "https://services.arcgis.com/xOi1kZaI0eWDREZv/ArcGIS/rest/services/NTAD_North_American_Rail_Network_Lines/FeatureServer/0",
    "nbi": "https://services.arcgis.com/xOi1kZaI0eWDREZv/ArcGIS/rest/services/NTAD_National_Bridge_Inventory/FeatureServer/0",
}
NHD = "https://hydro.nationalmap.gov/arcgis/rest/services/nhd/MapServer"
DEM = "https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer"


def envelope(b=BBOX):
    return dict(geometry=",".join(map(str, b)), geometryType="esriGeometryEnvelope",
                inSR=4326, spatialRel="esriSpatialRelIntersects")


def query_layer(name, url, where="1=1", fields="*", page=1000, bbox=BBOX, cap=40000):
    meta = fetch(url + "?f=json", RAW / name / "layer.json")
    base = dict(where=where, outFields=fields, outSR=4326, f="geojson",
                geometryPrecision=7, **envelope(bbox))
    cnt = fetch(url + "/query?" + urlencode({**base, "returnCountOnly": "true", "f": "json"}),
                RAW / name / "count.json")
    total = read_json(cnt)["count"]
    assert total <= cap, (name, total)
    maxrc = read_json(meta).get("maxRecordCount") or page
    page = min(page, maxrc)
    feats = []
    for off in range(0, total, page):
        p = fetch(url + "/query?" + urlencode({**base, "resultOffset": off, "resultRecordCount": page,
                                               "orderByFields": read_json(meta).get("objectIdField", "OBJECTID")}),
                  RAW / name / f"page_{off:06}.geojson")
        feats.extend(read_json(p)["features"])
    return dict(count=total, retrieved=len(feats))


def vgin_rcl():
    return query_layer("vgin_rcl", ARC["vgin_rcl"])


def vgin_bldg():
    # Outside the city only; the city pages are already cached under Saved/research/review.
    return query_layer("vgin_bldg_outside", ARC["vgin_bldg"], where="FIPS <> '51630'",
                       fields="OBJECTID,FIPS,BLDGHEIGHT,NUMSTORIES")


def narn_rail():
    return query_layer("narn_rail", ARC["narn_rail"])


def nbi():
    return query_layer("nbi", ARC["nbi"])


def nhd():
    root = read_json(fetch(NHD + "?f=json", RAW / "nhd" / "service.json"))
    res = {}
    for lyr in root.get("layers", []):
        nm = lyr["name"].lower()
        if any(k in nm for k in ("flowline", "area", "waterbody")) and "large" in nm:
            key = "nhd_" + "".join(c if c.isalnum() else "_" for c in nm)
            try:
                res[key] = query_layer(key, f"{NHD}/{lyr['id']}", page=500)
            except Exception as e:  # keep going
                res[key] = f"failed: {e!r}"
    return res


def dem():
    """3DEP dynamic elevation export in UTM 18N, NAVD 88 m, float32 uncompressed TIFF tiles."""
    from common import transformer
    from pyproj import Transformer
    t = Transformer.from_crs("EPSG:4326", UTM, always_xy=True)
    xs, ys = t.transform([BBOX[0], BBOX[2], BBOX[0], BBOX[2]], [BBOX[1], BBOX[1], BBOX[3], BBOX[3]])
    x0, x1 = int(min(xs) // 100 * 100), int(-(-max(xs) // 100) * 100)
    y0, y1 = int(min(ys) // 100 * 100), int(-(-max(ys) // 100) * 100)
    res = {}
    meta = fetch(DEM + "?f=json", RAW / "dem" / "service.json")
    for cell, tsz in ((4, 1000), ):
        span = cell * tsz
        tiles = []
        for ty in range(y0, y1, span):
            for tx in range(x0, x1, span):
                params = dict(bbox=f"{tx},{ty},{tx + span},{ty + span}", bboxSR=26918, imageSR=26918,
                              size=f"{tsz},{tsz}", format="tiff", pixelType="F32",
                              noData=-9999, noDataInterpretation="esriNoDataMatchAny",
                              interpolation="RSP_BilinearInterpolation", compression="None", f="image")
                p = fetch(DEM + "/exportImage?" + urlencode(params),
                          RAW / "dem" / f"dem{cell}m_{tx}_{ty}.tif", max_bytes=8_000_000)
                tiles.append(p.name)
        res[f"{cell}m"] = dict(tiles=len(tiles), origin=[x0, y0], extent=[x1, y1])
    return res


def dem_core():
    """1 m-cell export (finest 3DEP) only for the playable core, in 2 km tiles."""
    from pyproj import Transformer
    t = Transformer.from_crs("EPSG:4326", UTM, always_xy=True)
    core = (-77.492, 38.278, -77.444, 38.327)
    xs, ys = t.transform([core[0], core[2], core[0], core[2]], [core[1], core[1], core[3], core[3]])
    x0, x1 = int(min(xs) // 100 * 100), int(-(-max(xs) // 100) * 100)
    y0, y1 = int(min(ys) // 100 * 100), int(-(-max(ys) // 100) * 100)
    cell, tsz = 2, 1000
    span = cell * tsz
    n = 0
    for ty in range(y0, y1, span):
        for tx in range(x0, x1, span):
            params = dict(bbox=f"{tx},{ty},{tx + span},{ty + span}", bboxSR=26918, imageSR=26918,
                          size=f"{tsz},{tsz}", format="tiff", pixelType="F32",
                          noData=-9999, noDataInterpretation="esriNoDataMatchAny",
                          interpolation="RSP_BilinearInterpolation", compression="None", f="image")
            fetch(DEM + "/exportImage?" + urlencode(params), RAW / "dem" / f"dem{cell}m_{tx}_{ty}.tif",
                  max_bytes=8_000_000)
            n += 1
    return dict(tiles=n, cell=cell, origin=[x0, y0], extent=[x1, y1])


SOURCES = dict(vgin_rcl=vgin_rcl, narn_rail=narn_rail, nbi=nbi, nhd=nhd, dem=dem,
               dem_core=dem_core, vgin_bldg=vgin_bldg)

if __name__ == "__main__":
    names = sys.argv[1:] or list(SOURCES)
    status_path = OUT / "retrieval_status.json"
    status = read_json(status_path) if status_path.exists() else {}
    for n in names:
        t0 = time.time()
        try:
            r = SOURCES[n]()
            status[n] = dict(ok=True, result=r, seconds=round(time.time() - t0, 1),
                             at=time.strftime("%Y-%m-%dT%H:%M:%S"))
        except Exception as e:
            status[n] = dict(ok=False, error=repr(e)[:500], at=time.strftime("%Y-%m-%dT%H:%M:%S"))
        print(n, json.dumps(status[n])[:400], flush=True)
        write_json(status_path, status)
