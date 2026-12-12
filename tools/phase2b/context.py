"""Build off-block silhouettes from the VGIN city and USGS EPT caches."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/phase2a"))
from buildings import CACHE, ORIGIN, ROT, SCALE, mesh, shell
import lidar
import laspy
import numpy as np
import shapely as sh

OUT = ROOT / "Saved/phase2b/context.json"
REVIEW = ROOT / "Saved/research/review"
PILOT = sh.box(0, 0, 100.6, 120.9)
EXTENT = sh.box(-55, -55, 155.6, 175.9)

# Read frontages in 2–3 m bands. Split at sustained changes in roof elevation.
# Each tuple divides a source polygon along u or v in the street frame.
BREAKS = {
    2317350: (1, [26.5, 35.4, 43, 53.1, 61.5, 72.4, 76, 82, 98, 106.7]),
    2317360: (0, [16, 30, 39, 46.5, 64.5]),
    2317343: (0, [63, 74]),
    2317271: (0, [23.5, 39.5]),
    2317315: (1, [28.5, 35.5]),
    2317336: (0, [116, 129, 144]),
    2317291: (0, [-17]),
}


def footprints():
    total = json.loads((REVIEW / "roofs_count.json").read_bytes())["count"]
    vicinity = sh.box(-77.463, 38.301, -77.457, 38.306)
    for offset in range(0, total, 1000):
        page = json.loads((REVIEW / f"roofs_{offset}.json").read_bytes())
        for rec in page["features"]:
            if not rec["geometry"]:
                continue
            a = sh.geometry.shape(rec["geometry"])
            if not a.intersects(vicinity):
                continue
            poly = sh.transform(a, lambda xy: ((xy - ORIGIN) * SCALE) @ ROT.T)
            if not poly.intersects(PILOT) and poly.intersects(EXTENT):
                yield rec["properties"]["OBJECTID"], poly.intersection(EXTENT)


def returns():
    # The LAZ nodes retain points beyond the 186 m crop in returns.npy.
    for key, size in lidar.nodes():
        data = laspy.read(CACHE / "ept-data" / f"{key}.laz")
        assert len(data) == size, key
        lon = np.degrees(np.asarray(data.x) / lidar.R)
        lat = np.degrees(np.arctan(np.sinh(np.asarray(data.y) / lidar.R)))
        uv = ((np.column_stack([lon, lat]) - ORIGIN) * SCALE) @ ROT.T
        keep = ((uv >= (-70, -70)) & (uv <= (171, 191))).all(axis=1)
        keep &= ((data.ClassFlags.astype(int) & 4) == 0) & (data.withheld == 0)
        keep &= ~np.isin(data.classification, [7, 18])
        if keep.any():
            yield np.column_stack([uv[keep], data.z[keep], data.classification[keep]])


def sections(fid, poly):
    axis, offsets = BREAKS.get(fid, (0, []))
    limits = [-60, *offsets, 180]
    for lo, hi in zip(limits, limits[1:]):
        cut = sh.box(lo, -60, hi, 180) if axis == 0 else sh.box(-60, lo, 180, hi)
        for part in sh.get_parts(poly.intersection(cut)):
            if part.area >= 40:
                yield part


def build(fid, section, part, points):
    u, v, z, cls = points.T
    nearby = (cls == 2) & sh.contains_xy(part.buffer(8), u, v)
    grade = float(np.median(z[nearby]))
    assert np.isfinite(grade), (fid, section)
    inside = (cls != 2) & sh.contains_xy(part.buffer(-0.55), u, v)
    roof = inside & (z > grade + 2.5)
    # Favor the street-facing end of deep shops with long rear extensions.
    if fid in BREAKS:
        distance = np.hypot(u - u.clip(0, 100.6), v - v.clip(0, 120.9))
        front = roof & (distance < part.distance(PILOT) + 11)
        if front.sum() >= 30:
            roof = front
    count = int(roof.sum())
    provisional = count < 25 or count < part.area * 0.10
    if provisional:
        top = grade + (4.0 if part.area < 100 else 8.0)
    else:
        top = float(np.percentile(z[roof], 60))
    top = round(top, 1)
    vertices, faces = shell(part, 5, None, np.array([top, 0, 0]))
    item = mesh(f"Context_{fid}_{section:02}", "low" if provisional else "medium",
                vertices, faces, source=fid, returns=count, provisional=provisional,
                grade_m=round(grade, 1), top_m=top)
    item["kind"] = "context"
    return item


def main():
    points = np.concatenate(list(returns()))
    feature = json.loads((ROOT / "data/market-square.geojson").read_bytes())["features"][0]
    boundary = sh.transform(sh.geometry.shape(feature["geometry"]),
                            lambda xy: ((xy - ORIGIN) * SCALE) @ ROT.T)
    items, polys = [], []
    for fid, poly in footprints():
        for i, part in enumerate(sections(fid, poly), 1):
            assert part.distance(boundary) > 9, (fid, i)
            polys.append(part)
            items.append(build(fid, i, part, points))
    assert abs(sh.union_all(polys).area - sum(p.area for p in polys)) < 0.01
    assert set(BREAKS) <= {m["evidence"]["source"] for m in items}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(dict(meshes=items), separators=(",", ":")) + "\n")
    print(len(items), "silhouettes,", len({m["evidence"]["source"] for m in items}),
          "footprints,", sum(m["evidence"]["provisional"] for m in items), "provisional")


if __name__ == "__main__":
    main()
