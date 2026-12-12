"""Check observed 2022 USGS ground against independent 2023 NOAA returns.

Run python tools/phase2b/noaa_check.py after tools/phase2a/lidar.py.
The first run fetches full-resolution COPC ranges for the pilot only.
NOAA Virginia Rivers survey, CC0, https://www.fisheries.noaa.gov/inport/item/79282
"""
import json
from itertools import pairwise
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
LIDAR = ROOT / "Saved/research/lidar"
sys.path[:0] = [str(ROOT / "tools/phase2a"), str(LIDAR / "packages")]

import laspy
from laspy.copc import Bounds
import numpy as np
from pyproj import Transformer
import shapely
from lidar import ORIGIN, SCALE

TILE = ("https://noaa-nos-coastal-lidar-pds.s3.amazonaws.com/laz/geoid18/13998/"
        "Rappahannock/20231117_809500e_4245500n.copc.laz")
AXES = np.array([[-2, -1], [1, -2]]) / np.sqrt(5)


def noaa():
    path = LIDAR / "noaa_uvz.npy"
    if path.exists():
        return np.load(path)
    feature = json.loads((ROOT / "data/market-square.geojson").read_bytes())["features"][0]
    pilot = shapely.transform(shapely.geometry.shape(feature["geometry"]),
                              Transformer.from_crs(4326, 6346, always_xy=True).transform,
                              interleaved=False)
    lo, hi = np.array(pilot.bounds).reshape(2, 2)
    with laspy.CopcReader.open(TILE, http_num_threads=6) as reader:
        assert [c.to_epsg() for c in reader.header.parse_crs().sub_crs_list] == [6346, 5703]
        assert (lo >= reader.header.mins[:2]).all() and (hi <= reader.header.maxs[:2]).all()
        pts = reader.query(bounds=Bounds(lo, hi))
    mask = shapely.contains_xy(pilot, pts.x, pts.y) & (pts.withheld == 0)
    assert mask.any() and (pts.classification[mask] == 1).all()
    ll = Transformer.from_crs(6346, 4326, always_xy=True).transform(pts.x[mask], pts.y[mask])
    uv = ((np.column_stack(ll) - ORIGIN) * SCALE) @ AXES.T
    data = np.column_stack((uv, pts.z[mask]))
    np.save(path, data)
    return data


def usgs():
    a = np.load(LIDAR / "returns.npy")
    keep = (a[:, 3] == 2) & (a[:, 4] == 0) & ((a[:, 6].astype(int) & 4) == 0)
    return np.column_stack((a[keep, :2] @ AXES.T, a[keep, 2]))


def registration(surveys):
    """Compare observations on 1 m roadway cells without fitting either surface."""
    # Interior lane strips away from intersections, defined before considering z.
    streets = {
        "Caroline": [(1, y) for y in range(10, 110)],
        "Princess Anne": [(98, y) for y in range(10, 110)],
        "William": [(x, 1) for x in range(10, 90)],
        "George": [(x, 119) for x in range(10, 90)],
    }
    bins = []
    for data in surveys:
        grid = {cell: [] for cells in streets.values() for cell in cells}
        for cell, z in zip(map(tuple, np.floor(data[:, :2]).astype(int)), data[:, 2]):
            if cell in grid:
                grid[cell].append(z)
        bins.append(grid)
    print("\nNOAA [P10 P25 P50] minus USGS P50 in matched road cells (m)")
    pooled = []
    for name, cells in streets.items():
        differences = []
        for cell in cells:
            g, n = (grid[cell] for grid in bins)
            if len(g) >= 3 and len(n) >= 8:
                differences.append(np.percentile(n, [10, 25, 50]) - np.median(g))
        print(name, len(differences), "cells, median", np.median(differences, axis=0).round(3))
        pooled.extend(differences)
    print("All", len(pooled), "cells, P10 / P50 / P90")
    print(np.percentile(pooled, [10, 50, 90], axis=0).round(3))


def window(surveys, u0, u1, v0, v1):
    return tuple(a[(a[:, 0] >= u0) & (a[:, 0] < u1) &
                   (a[:, 1] >= v0) & (a[:, 1] < v1)] for a in surveys)


def report(label, pair):
    g, n = (data[:, 2] for data in pair)
    middle = f"{np.median(g):.3f}" if g.size else "    --"
    levels = np.percentile(n, [0, 10, 25, 50, 100]).round(3) if n.size else "--"
    print(f"{label:20} {len(g):3} {middle:>7}  {len(n):4}", levels)


def main():
    surveys = (usgs(), noaa())
    print(len(surveys[1]), "NOAA class 1 returns, pilot only, 17 Nov 2023")
    registration(surveys)
    print("\nObserved m NAVD88     USGS n P50   NOAA n [min P10 P25 P50 max]")
    recess = window(surveys, 29.8, 36, 91.6, 96.3)
    report("George recess", recess)
    for r in (1, 2):
        report(f"inside radius {r} m", tuple(
            a[np.hypot(a[:, 0] - 29.8, a[:, 1] - 91.6) <= r] for a in recess))
    # Separate the wall strip from the exposed surface so overhead hits are visible.
    for v0, v1 in [(91.6, 93.6), (93.6, 96.3)]:
        print(f"Recess profile v=[{v0},{v1})")
        for u0, u1 in pairwise([29.8, 30.8, 31.8, 32.8, 33.8, 34.8, 36]):
            report(f"u=[{u0:.1f},{u1:.1f})", window(recess, u0, u1, v0, v1))
    deltas = []
    for u in (14, 22, 30, 38, 45):
        print(f"Alley cross-section u=[{u-1.5},{u+1.5})")
        strip = window(surveys, u-1.5, u+1.5, 37, 45)
        for v in range(37, 45):
            pair = window(strip, u-1.5, u+1.5, v, v+1)
            report(f"v=[{v},{v+1})", pair)
            if 40 <= v < 44 and all(len(a) for a in pair):
                g, n = pair
                deltas.append(np.median(n[:, 2]) - np.median(g[:, 2]))
    print("Alley v=[40,44)", len(deltas), "bins, absolute median differences,"
          " P50 and max", np.percentile(np.abs(deltas), [50, 100]).round(3))
    report("Church corner", window(surveys, 61, 66, 70, 76))
    print("NE profile v=[29.3,30.7)")
    for u in range(46, 53):
        report(f"u=[{u},{u+1})", window(surveys, u, u+1, 29.3, 30.7))
    print("NOAA is unclassified. Low percentiles can include noise or objects above ground.")


if __name__ == "__main__":
    main()
