"""Zoomed diagnostic render: python tools/phase4c/zoom.py x0 y0 x1 y1 out.png [px_per_m]"""
import sys

import common  # noqa: F401
import shapely as sh
from shapely.geometry import shape

import layers
from common import OUT, np, read_json
from grid import dem_grid
from render import Map, hillshade

x0, y0, x1, y1 = map(float, sys.argv[1:5])
out = sys.argv[5]
s = float(sys.argv[6]) if len(sys.argv) > 6 else 0.6
z, B, step = dem_grid(10)
m = Map((x0, y0, x1, y1), s)
c0, c1 = int((x0 - B[0]) / step), int((x1 - B[0]) / step)
r0, r1 = int((B[3] - y1) / step), int((B[3] - y0) / step)
sub = z[r0:r1, c0:c1]
hs = hillshade(sub, step)
rgb = np.stack([hs * 150 + 90] * 3, -1)
rgb[..., 2] += np.where(sub < 8, 50, 0)
m.raster(np.clip(rgb, 0, 255).astype(np.uint8))
f = {x["properties"]["name"]: shape(x["geometry"]) for x in read_json(OUT / "boundary/boundary_local.geojson")["features"]}
for w in layers.water_nhd():
    col = {460: (70, 130, 230, 120), 431: (0, 200, 200, 120), 336: (200, 0, 200, 120)}.get(w["props"].get("FTYPE"), (100, 100, 255, 60))
    m.geom(w["geom"], fill=col, outline=(0, 0, 120))
m.geom(f["playable_draft"], fill=(0, 200, 0, 50), outline=(0, 120, 0), width=2)
bb = sh.box(x0, y0, x1, y1)
for r in layers.roads():
    if r["geom"].intersects(bb):
        c = layers.route_class(r)
        m.geom(r["geom"], outline={"US1": (220, 0, 0), "VA3": (0, 0, 220)}.get(c, (90, 90, 90)), width=2 if c else 1)
for r in layers.rail():
    m.geom(r["geom"], outline=(0, 0, 0), width=2)
for b in layers.bridges():
    if b["geom"].intersects(bb):
        m.geom(b["geom"], fill=(255, 140, 0), r=4)
        m.text(b["geom"].coords[0], f" NBI {b['facility'][:18]}/{b['feature'][:18]}", font=m.small, fill=(150, 70, 0))
for e in read_json(OUT / "boundary/exits.json"):
    p = sh.Point(*e["local_xy"])
    if p.intersects(bb):
        m.geom(p, fill=(255, 0, 255), r=5)
        m.text(e["local_xy"], f"  {e['id']} {e['name']} [{e['kind']}]", font=m.small)
m.save(OUT / "work" / out)
