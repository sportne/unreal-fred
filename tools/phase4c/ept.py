"""Bounded, sparse EPT sampling (coarse octree levels only) for roof and canopy heights.

python tools/phase4c/ept.py estimate <depth>
python tools/phase4c/ept.py fetch <depth> [cap_MB]
Never downloads full-resolution clouds: only nodes at depth <= <depth> intersecting the playable+near extent.
Cache: Saved/phase4c/raw/ept/<survey>/ (separate cache key per survey; pilot cache is read-only, reused when present).
"""
import json
import sys
from concurrent.futures import ThreadPoolExecutor

import common  # noqa: F401
import shapely as sh
from shapely.geometry import shape

from common import LIDAR, OUT, RAW, np, read_json, to_lonlat, to_local, fetch, write_json

SURVEYS = {"2_B22": "https://usgs-lidar-public.s3.amazonaws.com/VA_NorthernVA_2_B22/",
           "3_B22": "https://usgs-lidar-public.s3.amazonaws.com/VA_NorthernVA_3_B22/"}
R = 6378137.0


REGION = sys.argv[4] if len(sys.argv) > 4 else "near"


def region(name=None):
    name = name or REGION
    if name == "i95":
        # I-95 river bridges (scenery): 60 m around I-95 centrelines within 400 m of the NHD river
        import layers
        river = sh.union_all([w["geom"] for w in layers.water_nhd() if "area" in w["layer"] and w["props"].get("FTYPE") in (460, 431)])
        segs = [r["geom"] for r in layers.roads() if "95" in (r["name"] or "") and r["geom"].distance(river) < 400]
        return sh.union_all(segs).intersection(river.buffer(400)).buffer(60)
    bd = {f["properties"]["name"]: shape(f["geometry"]) for f in read_json(OUT / "boundary/boundary_local.geojson")["features"]}
    if name == "play":
        return bd["playable_draft"].buffer(20)
    sc = {f["properties"]["name"]: shape(f["geometry"]) for f in read_json(OUT / "boundary/scenery_local.geojson")["features"]}
    return sh.union_all([bd["playable_draft"], sc["scenery_near"]]).buffer(20)


def merc(xy_local):
    ll = to_lonlat(xy_local)
    lon, lat = np.radians(ll[..., 0]), np.radians(ll[..., 1])
    return np.stack([R * lon, R * np.arcsinh(np.tan(lat))], -1)


def cached(survey, key):
    # reuse the pilot caches read-only where they are the same survey
    if survey == "2_B22" and (LIDAR / key).exists():
        return LIDAR / key
    return fetch(SURVEYS[survey] + key, RAW / "ept" / survey / key, max_bytes=40_000_000)


def nodes(survey, depth):
    info = json.loads(cached(survey, "ept.json").read_bytes())
    b = info["bounds"]
    reg = region()
    regm = sh.Polygon(merc(np.asarray(reg.exterior.coords)))
    sel = {}
    pending = ["0-0-0-0"]
    while pending:
        sub = pending.pop()
        for key, count in json.loads(cached(survey, f"ept-hierarchy/{sub}.json").read_bytes()).items():
            lvl, x, y, z = map(int, key.split("-"))
            if lvl > depth:
                continue
            w = (b[3] - b[0]) / 2 ** lvl
            box = sh.box(b[0] + x * w, b[1] + y * w, b[0] + (x + 1) * w, b[1] + (y + 1) * w)
            if not box.intersects(regm):
                continue
            if count == -1:
                pending.append(key)
            elif count:
                sel[key] = count
    return info, sel


def read_node(args):
    import laspy
    survey, key = args
    p = cached(survey, f"ept-data/{key}.laz")
    las = laspy.read(p)
    lon = np.degrees(np.asarray(las.x) / R)
    lat = np.degrees(np.arctan(np.sinh(np.asarray(las.y) / R)))
    xy = to_local(np.column_stack([lon, lat]))
    keep = (las.withheld == 0) & ((np.asarray(las.ClassFlags).astype(int) & 4) == 0) & ~np.isin(las.classification, [7, 18])
    return np.column_stack([xy[keep], np.asarray(las.z)[keep], np.asarray(las.classification)[keep]]).astype(np.float32)


def main():
    mode = sys.argv[1]
    ds = [int(v) for v in sys.argv[2].split(",")]
    depths = dict(zip(SURVEYS, ds if len(ds) > 1 else ds * 2))
    depth = "_".join(map(str, depths.values()))
    cap = float(sys.argv[3]) if len(sys.argv) > 3 else 400
    rep = {}
    for s in SURVEYS:
        info, sel = nodes(s, depths[s])
        rep[s] = dict(nodes=len(sel), points=int(sum(sel.values())), est_MB=round(sum(sel.values()) * 13 / 1e6, 1))
    print(json.dumps(rep))
    if mode != "fetch":
        return
    total = sum(v["est_MB"] for v in rep.values())
    assert total <= cap, f"estimated {total} MB exceeds cap {cap} MB"
    pts = []
    for s in SURVEYS:
        _, sel = nodes(s, depths[s])
        with ThreadPoolExecutor(6) as ex:
            for a in ex.map(read_node, [(s, k) for k in sorted(sel)]):
                pts.append(np.column_stack([a, np.full(len(a), 2 if s == "2_B22" else 3, np.float32)]))
    allp = np.vstack(pts)
    reg = region()
    inside = sh.contains_xy(reg, allp[:, 0], allp[:, 1])
    allp = allp[inside]
    tag = f"ept_d{depth}" + ("" if REGION == "near" else f"_{REGION}")
    np.save(OUT / "work" / f"{tag}.npy", allp)
    rep["kept_points"] = int(len(allp)); rep["depth"] = depth; rep["region"] = REGION
    rep["density_per_100m2"] = round(len(allp) / reg.area * 100, 2)
    write_json(OUT / "work" / f"{tag}.json", rep)
    print(json.dumps(rep))


if __name__ == "__main__":
    main()
