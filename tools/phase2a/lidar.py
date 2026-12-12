"""Cache 2022 USGS 3DEP EPT data and extract the 186 m Market Square frame."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import sys
import time
from urllib.request import urlopen

CACHE = Path(__file__).resolve().parents[2] / "Saved/research/lidar"
sys.path.insert(0, str(CACHE / "packages"))

import laspy
import numpy as np

SOURCE = "https://usgs-lidar-public.s3.amazonaws.com/VA_NorthernVA_2_B22/"
R = 6378137
ORIGIN = np.array([-77.45962408, 38.30369769])
SCALE = np.array([87469.00659678514, 111002.2313198129])
CENTER = np.array([-18, -76])
HALF = 93


def fetch(key):
    dest = CACHE / key
    if not dest.exists():
        dest.parent.mkdir(parents=True, exist_ok=True)
        for attempt in range(3):
            try:
                with urlopen(SOURCE + key, timeout=25) as response:
                    data = response.read()
                dest.write_bytes(data)
                break
            except OSError:
                if attempt == 2:
                    raise
                time.sleep(2)
    return dest


def nodes():
    info = json.loads(fetch("ept.json").read_bytes())
    assert info["srs"]["horizontal"] == "3857"
    bounds = info["bounds"]
    corner = np.radians(ORIGIN + (CENTER + np.array([[-HALF], [HALF]])) / SCALE)
    (x0, y0), (x1, y1) = R * np.column_stack(
        (corner[:, 0], np.arcsinh(np.tan(corner[:, 1]))))
    pending = ["0-0-0-0"]
    selected = {}
    while pending:
        subtree = pending.pop()
        for key, count in json.loads(fetch(f"ept-hierarchy/{subtree}.json").read_bytes()).items():
            level, x, y, z = map(int, key.split("-"))
            width = (bounds[3] - bounds[0]) / 2**level
            left, bottom = bounds[0] + x * width, bounds[1] + y * width
            if left > x1 or bottom > y1 or left + width < x0 or bottom + width < y0:
                continue
            if count == -1:
                pending.append(key)
            elif count:
                selected[key] = count
    return sorted(selected.items())


def tile(item):
    key, count = item
    las = laspy.read(fetch(f"ept-data/{key}.laz"))
    assert len(las) == count
    lon = np.degrees(np.asarray(las.x) / R)
    lat = np.degrees(np.arctan(np.sinh(np.asarray(las.y) / R)))
    xy = (np.column_stack((lon, lat)) - ORIGIN) * SCALE
    keep = (np.abs(xy - CENTER) <= HALF).all(axis=1)
    return np.column_stack((xy[keep], las.z[keep], las.classification[keep],
                            las.withheld[keep], las.gps_time[keep], las.ClassFlags[keep]))


def main():
    selection = nodes()
    with ThreadPoolExecutor(max_workers=6) as pool:
        points = np.vstack(list(pool.map(tile, selection)))
    # Preserve all flags for the downstream terrain and roof filters.
    np.save(CACHE / "returns.npy", points)
    print(len(selection), "EPT nodes,", len(points), "returns")


if __name__ == "__main__":
    main()
