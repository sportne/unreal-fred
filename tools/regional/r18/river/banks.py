"""R18A. Grade the streamed river against the published continuous walk surface."""

from pathlib import Path
from hashlib import sha256
import json
import sys

ROOT = Path(__file__).resolve().parents[4]
SAVED = ROOT / "Saved"
SOURCE = SAVED / "R18/geo"
OUT = SAVED / "R18River"
sys.path.insert(0, str(SAVED / "regional-rollout/R9/sites/lib"))
import numpy as np
import shapely as sh
from riverbed import clear_backdrop, refine
from shore_detail import pack


TILES = (1, 2, 315, 320, 321)
SECTIONS = (3, 4, 5, 11, 12, 13, 14, 21, 22, 23, 30, 31, 38, 39, 46, 47)
BOUNDARY = SAVED / "phase4c/builds/geo_b4/boundary/boundary_local.geojson"


def geometry():
    return {
        f["properties"]["name"]: sh.geometry.shape(f["geometry"])
        for f in json.loads(BOUNDARY.read_bytes())["features"]
    }


def stage(x, y):
    # 3DEP cross-stream low quantile in NAVD88 m plus the original 5 cm freeboard.
    # In the upper bend the gradient is largely longitudinal, towards the east.
    north = y + np.clip((y - 1520) / 200, 0, 1) * (-620 - x) * 0.32
    return 0.05 + np.interp(
        north,
        [
            -1600,
            -1320,
            -1000,
            -850,
            -690,
            -610,
            -450,
            -370,
            -130,
            30,
            110,
            270,
            430,
            590,
            750,
            910,
            1070,
            1230,
            1390,
            1550,
            1630,
            1710,
            1810,
            1990,
        ],
        [
            -0.039,
            -0.037,
            -0.023,
            -0.016,
            -0.003,
            0.043,
            0.115,
            0.131,
            0.145,
            0.208,
            0.235,
            0.274,
            0.323,
            0.359,
            0.394,
            0.448,
            0.496,
            0.520,
            0.552,
            0.571,
            0.616,
            0.674,
            0.717,
            0.78,
        ],
    )


def fade(x):
    t = np.clip(x, 0.0, 1.0)
    return t * t * (3 - 2 * t)


def curve(ring):
    pts = sh.get_coordinates(sh.line_interpolate_point(ring, np.arange(0, ring.length, 0.5)))
    kernel = np.exp(-0.5 * (np.arange(-32, 33) / 8) ** 2)
    return np.stack(
        [np.convolve(np.pad(v, 32, mode="wrap"), kernel / kernel.sum(), mode="valid") for v in pts.T], axis=1
    )


def distance_tree(poly):
    segments = []
    for r in sh.get_rings(poly):
        a = sh.get_coordinates(r)
        segments.append(np.stack((a[:-1], a[1:]), axis=1))
    return sh.STRtree(sh.linestrings(np.concatenate(segments)))


# Gently domed shoals. Approximate spines and widths in metres from the two
# aerial references. Keep the elongated bars separate from the travel limits.
BARS = (
    ((-682, 1727), (-636, 1715), (-576, 1695), 19, 0.34),
    ((-389, 1375), (-363, 1300), (-354, 1210), 10, 0.17),
    ((-267, 1088), (-246, 980), (-190, 855), 16, 0.26),
    ((32, 544), (66, 508), (95, 485), 11, 0.18),
    ((49, 376), (72, 357), (109, 329), 13, 0.21),
    ((412, -203), (440, -281), (491, -411), 18, 0.28),
    ((522, -487), (545, -527), (567, -563), 9, 0.16),
)


def shoals(x, y):
    level = np.full_like(x, -20.0)
    for a, b, c, width, crest in BARS:
        for start, end, half in ((a, b, 0), (b, c, 1)):
            u, v = np.subtract(end, start)
            s = ((x - start[0]) * u + (y - start[1]) * v) / (u * u + v * v)
            lateral = ((y - start[1]) * u - (x - start[0]) * v) / np.hypot(u, v)
            along = s + half - 1
            # Slight asymmetry where the edge faces the current.
            r = np.hypot(along, lateral / width + 0.09 * np.sin(x * 0.15 + y * 0.07))
            r += 0.045 * np.sin(0.33 * x - 0.27 * y) + 0.09 * np.sin(0.058 * x + 0.13 * y)
            h = crest - 0.32 * r * r - 0.44 * np.maximum(r - 1, 0)
            level = np.maximum(level, np.where((s >= -0.15) & (s <= 1.15), h, -20.0))
    return level


class Reach:
    def __init__(self):
        bd = geometry()
        self.bank = bd["river_reach"]
        self.smooth = sh.Polygon(curve(self.bank.exterior), [curve(r) for r in self.bank.interiors]).buffer(0)
        self.index = distance_tree(self.smooth)
        self.raw = distance_tree(self.bank)
        self.coarse = self.bank.buffer(13)
        self.islands = bd["islands"]
        for shape in (self.smooth, self.bank, self.islands, self.coarse):
            sh.prepare(shape)

    def grade(self, xyz, water=False):
        x, y, z = xyz.T
        # The existing bridge cuts are not physical banks. Taper to the
        # original sheets outside them. Never lower an elevated road or curb.
        limit = fade((y + 1570) / 45) * fade((x - 0.47 * y + 1900) / 45)
        level = stage(x, y)
        inside = sh.contains_xy(self.bank, x, y)
        if water:
            return z + (level - z) * limit

        points = sh.points(x, y)
        # A continuous grade shared by the terrain, bed and both versions of
        # the R8g ground, including the old sub-centimetre bevel vertices.
        raw = sh.distance(self.raw.geometries[self.raw.nearest(points)], points)
        d = sh.distance(self.index.geometries[self.index.nearest(points)], points)
        d[sh.contains_xy(self.smooth, x, y)] *= -1
        shore = 0.155 * (d + 1.46)
        shore = np.maximum(shore, np.where(inside, 0.032 - 0.20 * raw, 0.032 + 0.12 * raw))
        # Restore the surveyed inland surface quickly beyond the toe.
        old = z - level
        weight = np.where(inside, fade((10 - raw) / 6), fade((5 - raw) / 4))
        # Suppress hydro-flattened pockets and abrupt spurs on island tips.
        island = sh.contains_xy(self.islands, x, y)
        shore = np.where(island, np.maximum(shore, raw * 0.25), shore)
        profile = old + (shore - old) * weight
        # Preserve the dry bank (including root seats) where the DEM is steep.
        profile = np.where(inside, profile, np.maximum(profile, old - 0.12 - 2 * fade((2.6 - raw) / 1.6)))
        # A few old upper-channel samples rise above the hydro-flattened
        # surface 9–14 m offshore. Keep this channel continuously wet.
        profile = np.where(inside, np.minimum(profile, np.maximum(-0.52, 0.43 - 0.14 * raw)), profile)
        profile = np.where(inside, np.maximum(profile, shoals(x, y)), profile)
        # Falmouth rock shelves and the open slope at Old Mill.
        for u, v in ((-867, 1759), (-850, 1759), (-877, 1824), (-905, 1845), (-989, 1776)):
            shelf = -0.06 - 0.105 * np.maximum(0, np.hypot(x - u, y - v) - 4.0)
            profile = np.where(inside, np.maximum(profile, shelf), profile)
        mill = fade((15 - abs(0.8 * (x + 586) - 0.6 * (y - 1598))) / 9) * fade((22 - abs(y - 1598)) / 10)
        profile += mill * (0.16 + 0.123 * d - profile)
        # Dry crest and sloped twin launch at 207 Sophia. Coordinates are
        # visual estimates. The ramp falls with its original bank and bed.
        dx, dy = x - 553.0, y + 804.0
        s, t = 0.925 * dx + 0.38 * dy, -0.38 * dx + 0.925 * dy
        ramp = fade((12 - abs(t)) / 6) * fade((s + 11) / 9) * fade((28 - s) / 6)
        profile += ramp * (1.55 - 0.084 * s - profile)
        return z + (profile - old) * limit

    def edit(self, tris, water):
        original = tris.reshape(-1, 3)
        x, y, z = original.T
        mask = (x >= -1060) & (x <= 937) & (y >= -1570) & (y <= 1930) & (z < 5.8)
        ids = np.flatnonzero(mask)
        xyz, inv = np.unique(original[ids], axis=0, return_inverse=True)
        take = sh.contains_xy(self.coarse, xyz[:, 0], xyz[:, 1])
        updated = xyz[:, 2].copy()
        updated[take] = self.grade(xyz[take], water)
        original[ids, 2] = updated[inv]


def read(row):
    t = np.fromfile(SOURCE / row["file"], "<f8").reshape(-1, 3, 3)
    assert sha256(t).hexdigest() == row["sha"]
    return t


def write(folder, label, t, **fields):
    folder.mkdir(exist_ok=True, parents=True)
    assert np.isfinite(t).all() and t.shape[1:] == (3, 3)
    name = label + ".bin"
    t.astype("<f8", copy=False).tofile(folder / name)
    return dict(file=name, triangles=len(t), sha=sha256(t).hexdigest(), **fields)


def index(folder, records):
    (folder / "index.json").write_text(json.dumps(records, indent=1) + "\n", encoding="utf8")


def generate():
    reach = Reach()
    data = json.loads((SOURCE / "index.json").read_bytes())
    output = {}
    meshes = {}
    clearance = []
    labels = [
        f"SM_WP_C{k}_{kind}" for k in TILES for kind in ("water_pass", "riverbed_block", "terrain_block")
    ]
    labels += [f"R8gTerrain_C320_{k:02}" for k in SECTIONS]
    for label in labels:
        row = data[label]
        t = read(row)
        bed = label.endswith("riverbed_block")
        if bed:
            t = refine(t, reach, shoals)
        before = t[:, :, 2].copy()
        reach.edit(t, label.endswith("water_pass"))
        dz = abs(t[:, :, 2] - before)
        changed = dz.max(1) > 1e-7
        if not changed.any():
            continue
        if not bed:
            slots = np.repeat(*np.array(row["indices"]).T)
            assert not slots[changed].any(), label
        if label.startswith("SM_WP_C320"):
            clearance.append(t[changed])
        fields = {}
        if bed:
            assert (np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])[:, 2] > 0).all()
            # Hide the old stair-step material join as well as the water edge.
            x, y, z = t.transpose(2, 0, 1)
            land = ((z - stage(x, y)).max(1) > -0.16) & (shoals(x.mean(1), y.mean(1)) < -0.08)
            land &= sh.contains_xy(reach.coarse, x.mean(1), y.mean(1))
            ground = data[label.replace("riverbed", "terrain")]["materials"][0]
            fields = dict(
                remesh=True, slots=[[row["materials"][0], int((~land).sum())], [ground, int(land.sum())]]
            )
            t = np.concatenate((t[~land], t[land]))
        meshes[label] = t
        output[label] = write(OUT / "geo", label, t, **fields)
        print(label, changed.sum(), round(dz.max(), 3), flush=True)
    patches = {label: read(row) for label, row in data.items() if label.startswith("R8gDistant_C320_")}
    for label, t in clear_backdrop(clearance, patches):
        output[label] = write(OUT / "geo", label, t)
        print(label, len(t))
    index(OUT / "geo", output)
    pack(meshes, stage, shoals, OUT / "extra", write, index)
    return meshes


if __name__ == "__main__":
    generate()
