"""R18 canal in the local William and Caroline frame, metres above NAVD 88.

The controls describe the model, not geographic observations. See README.md.
"""

import json
import sys
from collections import defaultdict
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
ROLL = ROOT / "Saved/regional-rollout"
OUT = ROOT / "Saved/R18Canal/geo"
sys.path.insert(0, str(ROLL / "R9/sites/lib"))
import itertools

import numpy as np
import shapely as sh

# Nominal station along USGS 123120367/366, fitted channel center, half-width
# and estimated pool elevation. Bend and width adjusted for 3DEP low points,
# the published ground, the road deck widths and the Princess Anne forebay.
CONTROLS = [
    (590, -2344, 1491, 5.1, 15.34),
    (650, -2311, 1441, 6.7, 15.34),
    (690, -2288, 1408, 6.4, 15.31),
    (735, -2263, 1370, 6.3, 15.14),
    (810, -2219, 1309, 8.0, 15.14),
    (870, -2183, 1260, 7.6, 15.14),
    (930, -2140, 1218, 7.5, 15.14),
    (990, -2092, 1181, 7.8, 15.14),
    (1080, -2019, 1129, 7.7, 15.14),
    (1140, -1969, 1095, 7.6, 15.14),
    (1170, -1941, 1084, 7.9, 15.14),
    (1200, -1911, 1076, 8.2, 15.14),
    (1260, -1851, 1072, 8.1, 15.14),
    (1350, -1761, 1067, 7.4, 15.14),
    (1410, -1701, 1063, 8.0, 15.14),
    (1440, -1672, 1056, 7.9, 15.14),
    (1470, -1647, 1041, 7.8, 15.14),
    (1530, -1601, 1002, 7.9, 15.14),
    (1590, -1558, 963, 7.7, 15.14),
    (1650, -1520, 917, 7.8, 15.14),
    (1710, -1492, 864, 7.5, 15.14),
    (1770, -1473, 807, 7.6, 15.14),
    (1800, -1462, 779, 7.3, 15.14),
    (1830, -1447, 750, 7.5, 15.14),
    (1860, -1430, 726, 7.6, 15.14),
    (1890, -1410, 703, 7.7, 15.14),
    (1920, -1386, 682, 7.8, 15.14),
    (1980, -1334, 648, 7.6, 15.14),
    (2040, -1283, 617, 7.6, 15.14),
    (2100, -1232, 586, 7.8, 15.14),
    (2160, -1181, 554, 7.5, 15.14),
    (2220, -1129, 524, 6.2, 15.14),
    (2280, -1078, 493, 7.2, 15.14),
    (2340, -1026, 463, 7.5, 15.10),
    (2400, -975, 431, 7.8, 15.04),
    (2430, -948, 416, 7.5, 14.99),
    (2460, -916, 414, 8.0, 14.98),
    (2500, -877, 427, 7.6, 14.96),
    (2550, -830, 442, 7.5, 14.95),
    (2610, -773, 459, 7.7, 14.94),
    (2670, -713, 465, 7.3, 14.93),
    (2700, -683, 468, 7.7, 14.92),
    (2730, -655, 479, 7.6, 14.91),
    (2760, -638, 503, 7.7, 14.83),
    (2790, -632, 532, 8.6, 14.81),
    (2850, -634, 593, 8.9, 14.79),
    (2910, -632, 653, 8.6, 14.78),
    (2940, -625, 683, 7.7, 14.78),
    (2970, -613, 711, 7.2, 14.78),
    (3000, -600, 736, 7.9, 14.78),
    (3030, -579, 756, 10.5, 14.78),
    (3060, -551, 768, 10.5, 14.78),
    (3082, -531, 777, 9.4, 14.78),
    (3090, -524, 781, 6.2, 14.78),
]

MATERIALS = {
    "pool": "CanalWater",
    "waterline": "/Game/World/Regional/Bridges/MI_Bridge_Waterline",
    "gravel": "/Game/World/Regional/Bridges/MI_Bridge_Joint",
    "towpath": "/Game/MarketSquare/Streets/MI_3M_Asphalt",
    "concrete": "/Game/World/Regional/Bridges/MI_Bridge_Aged",
    "steel": "/Game/World/Regional/Bridges/MI_Bridge_Girder",
    "iron": "/Game/World/Regional/Bridges/MI_Bridge_Iron",
    "slab": "/Game/MarketSquare/Streets/3M4/MI_3M_SiteSlab",
    "earth": "/Game/RegionalGround/MI_Ground_C{}",
}


class Grade:
    """The topmost support at each plan point, in the local frame."""

    @classmethod
    def existing(cls):
        west = ROLL / "R3/grade/SM_WP_C319_terrain_block_xyz.npy"
        assert sha256(west.read_bytes()).hexdigest() == (
            "72b59735f7b6b7666bc271f79596a922b9cc3cb8063d21d9212338ebd43c9746"
        )
        source = ROOT / "Saved/R18/geo"
        spec = json.loads((source / "index.json").read_bytes())["SM_WP_C320_terrain_block"]
        path = source / spec["file"]
        assert (
            sha256(path.read_bytes()).hexdigest()
            == spec["sha"]
            == ("0aa7f79edc7c5a27c2286715171211e75d2b5e4d24d6e9f3775e0a894465738d")
        )
        east = np.fromfile(path, "<f8").reshape(-1, 3, 3)
        assert len(east) == spec["triangles"]
        return cls(np.concatenate((np.load(west), east)))

    def __init__(self, t):
        # Discard vertical curbs before projection.
        n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        self.tris = t[np.abs(n[:, 2]) > 1.0e-6]
        self.tree = sh.STRtree(sh.polygons(self.tris[:, :, :2]))

    def __call__(self, xy):
        pos = xy.reshape(-1, 2)
        i, j = self.tree.query(sh.points(pos), predicate="intersects")
        a, b, c = self.tris[j].transpose(1, 0, 2)
        n = np.cross(b - a, c - a)
        z = a[:, 2] - ((pos[i] - a[:, :2]) * n[:, :2]).sum(axis=1) / n[:, 2]
        result = np.full(len(pos), np.nan)
        np.fmax.at(result, i, z)
        return result.reshape(xy.shape[:-1])


def channel(stations):
    s, x, y, width, level = np.asarray(CONTROLS, float).T
    p = np.column_stack((x, y))
    v = np.gradient(p, s, axis=0)
    i = np.searchsorted(s[1:], stations)
    length = (s[i + 1] - s[i])[:, None]
    u = (stations - s[i])[:, None] / length
    curve = (
        p[i] + (3 - 2 * u) * u**2 * (p[i + 1] - p[i]) + length * u * (1 - u) * ((1 - u) * v[i] - u * v[i + 1])
    )
    d = np.gradient(curve, axis=0)
    right = d[:, ::-1] * [1, -1] / np.linalg.norm(d, axis=1)[:, None]
    return curve, right, np.interp(stations, s, width), np.interp(stations, s, level)


def strip(a, b):
    q = np.stack([a[:-1], a[1:], b[1:], b[:-1]], axis=1)
    return q[:, [[0, 1, 2], [0, 2, 3]]].reshape(-1, 3, 3)


def xyz(p, z):
    return np.column_stack([p, np.broadcast_to(z, len(p))])


class Canal:
    def __init__(self):
        self.grade = Grade.existing()
        self.s = np.arange(590.0, 3091.0, 2.0)
        self.p, self.r, self.w, self.h = channel(self.s)
        self.h -= 1.25 * (1 - np.clip((self.s - 590) / 35, 0, 1)) ** 2
        self.parts = defaultdict(list)
        self.walks = {}
        self.decks = []

    def add(self, material, faces, *, oriented=False):
        t = np.asarray(faces)
        n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        if not oriented:
            assert (np.abs(n[:, 2]) > 0.00001).all(), material
            neg = n[:, 2] < 0
            t[neg] = t[neg, ::-1]
        self.parts[material].append(t)

    def build(self):
        # Hide the upstream end in the existing silt bed. The other end meets
        # a solid headwall. Side overlap is buried in the two bank toes.
        sides = []
        for sign in (-1, 1):
            wobble = 0.23 * np.sin(self.s * 0.17 + sign) + 0.12 * np.sin(self.s * 0.39 * sign)
            width = self.w + wobble
            xy = self.p + self.r * (sign * (width + 0.65))[:, None]
            sides.append(xyz(xy, self.h))
            self.bank(sign, width)
        self.add("pool", strip(*sides))
        self.crossings()

    def bank(self, sign, width):
        s = self.s
        h = self.h

        def at(distance):
            return self.p + self.r * (sign * (width + distance))[:, None]

        # Low shelf, wet soil and irregular edge. Overlap the ground on
        # both sides of the shelf. The existing ground wins wherever higher.
        toe = xyz(at(-0.8), h - 0.39)
        lip = xyz(at(0.45), h + 0.18 + 0.04 * np.sin(s * 0.47))
        apron = xyz(at(1.65), h + 0.36 + 0.08 * np.cos(s * 0.33))
        root = xyz(at(-1.8), np.fmin(self.grade(at(-1.8)) - 0.35, h - 0.62))
        self.add("earth", strip(root, toe))
        self.add("waterline", strip(toe, lip))
        self.add("gravel", strip(lip, apron))
        # The towpath travels east on the right bank and switches at the
        # small footbridge by Fall Hill. Leave road approaches undisturbed.
        runs = [(694, 1680), (1756, 2490), (2512, 2756)] if sign == 1 else [(2776, 3090)]
        center = self.w - width + 4.65
        if sign == -1:
            center += np.interp(
                s,
                [2776, 2800, 2910, 2940, 2990, 3020, 3080, 3090],
                [0, 1.1, 0.8, -0.4, -0.4, 1, 2.2, 3.8],
            )
        half = 1.36
        edge1, edge2 = at(center - half), at(center + half)
        axis = (edge1 + edge2) / 2
        pavement = np.zeros(len(s) - 1, bool)
        ground = self.grade(at(10.5))
        # Fill the outer slope back down through existing terrain.
        outer = xyz(at(10.5), np.fmin(ground - 0.4, h - 0.25))
        shoulder = np.repeat((h + 0.15)[:, None], 3, axis=1)
        for start, end in runs:
            i = np.where((s >= start) & (s <= end))[0]
            a, b = i[[0, -1]]
            pavement[a:b] = True
            samples = np.stack((edge1[i], axis[i], edge2[i]), axis=1)
            old = self.grade(samples)
            assert np.isfinite(old).all(), start
            top = np.maximum(old.max(axis=1) + 0.04, np.where(s[i] < 2670, 16.12, h[i] + 1.10))
            # Smooth crest, limiting grades on the playable walk. A local
            # high spot in the old triangulation must not split the paving.
            for direction in (1, -1):
                x = top[::direction]
                for j in range(1, len(x)):
                    x[j] = max(x[j], x[j - 1] - 0.14)
            top = np.convolve(np.pad(top, 2, mode="edge"), [0.12, 0.2, 0.36, 0.2, 0.12], mode="valid") + 0.044
            # Land the full width on the existing crossfall. The intake
            # has its own sloping end panel beyond the last station.
            blend = np.minimum(1.0, (s[i] - start) / 8)
            if end != 3090:
                blend = np.minimum(blend, (end - s[i]) / 8)
            shoulder[i] = old + 0.025 + blend[:, None] * (top[:, None] - old - 0.025)
            # A diagonal on the old grid can stand proud between stations.
            # Lift both ends of that one panel by its measured shortfall.
            u = np.arange(1, 8)[None, :, None] / 8
            probes = axis[i[:-1], None] + u * np.diff(axis[i], axis=0)[:, None]
            surface = shoulder[i[:-1], 1, None] + u[:, :, 0] * np.diff(shoulder[i, 1])[:, None]
            lift = np.maximum(0.0, (self.grade(probes) - surface).max(axis=1) + 0.018)
            shoulder[i] += np.maximum(np.r_[lift, 0], np.r_[0, lift])[:, None]
            self.walks[start] = xyz(axis[i], shoulder[i, 1])
        near = xyz(edge1, shoulder[:, 0])
        mid = xyz(axis, shoulder[:, 1])
        far = xyz(edge2, shoulder[:, 2])
        self.add("earth", strip(apron, near))
        for middle in [strip(near, mid), strip(mid, far)]:
            self.add("towpath", middle[pavement.repeat(2)])
            self.add("earth", middle[~pavement.repeat(2)])
        self.add("earth", strip(far, outer))

        # Bury the two last bank sections into the grade behind the intake.
        row = np.stack([v[-1] for v in (root, toe, lip, apron, near, mid, far, outer)])
        tail = row + [4.9, 2.8, 0]
        tail[:, 2] = np.fmin(self.grade(tail[:, :2]) - 0.15, tail[:, 2] - 0.32)
        self.add("earth", strip(row, tail))

    def crossings(self):
        # Two open-sided footbridges. Retain the original road spans,
        # including their parapets, clearance, abutments and collision.
        self.bridge(1756, 2168, [-1168.0, 561.4, 16.94])
        self.bridge(2776, 2788, [-619.9, 526.3, 16.28])
        # Screen and low headwall on the curb side of the forebay. End the
        # visible canal here. Nothing continues over the mill or the road.
        o, r = self.p[-1], self.r[-1]
        fwd = np.array([-r[1], r[0]])

        def point(side, depth, height):
            return np.r_[o + r * side + fwd * depth, height]

        for x in [-5.7, 5.7]:
            self.beam("concrete", point(x, 0, 13.85), point(x, 0, 15.8), 1.28, 1.28)
        self.beam("waterline", point(-7.5, 0.12, 14.54), point(7.5, 0.12, 14.54), 0.86, 1.96)
        self.beam("slab", point(-7.65, 0.12, 15.59), point(7.65, 0.12, 15.59), 1.02, 0.16)
        for x in np.linspace(-5.05, 5.05, 28):
            self.beam("iron", point(x, -1.21, 14.55), point(x, -0.4, 15.54), 0.085, 0.075)
        for d, z in [(-0.58, 15.37), (-1.03, 14.87)]:
            self.beam("steel", point(-5.36, d, z), point(5.36, d, z), 0.135, 0.11)

    def beam(self, key, a, b, width, height):
        direction = b - a
        direction /= np.linalg.norm(direction)
        side = np.array([-direction[1], direction[0], 0.0])
        if np.linalg.norm(side) < 1.0e-7:
            side[:] = [1, 0, 0]
        side /= np.linalg.norm(side)
        up = np.cross(direction, side) * height / 2
        side *= width / 2
        ring = np.array([-side - up, side - up, side + up, -side + up])
        verts = np.concatenate([a + ring, b + ring])
        quads = np.array([[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]])
        self.add(key, verts[quads[:, [[0, 1, 2], [0, 2, 3]]]].reshape(-1, 3, 3), oriented=True)

    def bridge(self, base, station, target):
        a = self.walks[base][(station - base) // 2].copy()
        a[2] += 0.025
        b = np.asarray(target)
        direction = b - a
        length = np.linalg.norm(direction[:2])
        along = direction / length
        side = np.array([-along[1], along[0], 0.0])

        def at(u, v, z):
            return a + u * along + v * side + [0, 0, z]

        self.decks.append((a, b))
        self.beam("slab", at(0, 0, -0.115), at(length, 0, -0.115), 2.58, 0.23)
        for x in (1.94, length - 1.55):
            self.beam("concrete", at(x - 0.45, 0, -1.19), at(x + 0.45, 0, -1.19), 2.71, 1.92)
        for sign in (-1, 1):
            v = sign * 1.19
            sections = np.linspace(1.3, length - 0.72, 13)
            for z, w, h in [
                # Keep the girder 25 mm inside the slab fascia. At 200 mm
                # wide its outer face coincides with the slab for 140 mm.
                (-0.26, 0.15, 0.34),
                (0.09, 0.15, 0.18),
                (0.53, 0.055, 0.06),
                (1.10, 0.11, 0.1),
            ]:
                self.beam("steel", at(sections[0], v, z), at(sections[-1], v, z), w, h)
            for x in sections:
                self.beam("steel", at(x, v, 0.1), at(x, v, 1.09), 0.09, 0.09)
            for i, (x, y) in enumerate(itertools.pairwise(sections)):
                if i % 2:
                    x, y = y, x
                self.beam("steel", at(x, v, 0.16), at(y, v, 1.05), 0.065, 0.075)


def clip_tile(t, tile):
    """Split the two western approaches at the original C319/C320 seam."""
    side = (t[:, :, 0] + 2000) * (-1 if tile == 319 else 1)
    result = list(t[(side >= 0).all(axis=1)])
    crosses = (side.min(1) < 0) & (side.max(1) > 0)
    for tri, d in zip(t[crosses], side[crosses]):
        ring = []
        for j, b in enumerate(tri):
            a = tri[j - 1]
            if d[j] * d[j - 1] < 0:
                v = a + (b - a) * (d[j - 1] / (d[j - 1] - d[j]))
                v[0] = -2000
                ring.append(v)
            if d[j] >= 0:
                ring.append(b)
        for j in range(2, len(ring)):
            result.append([ring[0], ring[j - 1], ring[j]])
    return np.asarray(result)


def write_meshes(canal):
    index = {}
    for tile in (319, 320):
        for solid, role, label in [
            (False, "Pool", "water_pass"),
            (True, "Banks", "riverbed_block"),
        ]:
            name = f"Canal_{role}_C{tile}"
            slots = []
            chunks = []
            for key, parts in canal.parts.items():
                if (key == "pool") != (role == "Pool"):
                    continue
                mat = MATERIALS[key].format(tile)
                assert key == "pool" or (ROOT / "Content" / (mat[6:] + ".uasset")).is_file()
                t = clip_tile(np.concatenate(parts), tile)
                if len(t):
                    slots.append([mat, len(t)])
                    chunks.append(t)
            data = np.concatenate(chunks)
            assert np.isfinite(data).all()
            a, b, d = data.transpose(1, 0, 2)
            assert np.linalg.norm(np.cross(b - a, d - a), axis=1).min() > 1.0e-7
            file = name + ".bin"
            data.astype("<f8").tofile(OUT / file)
            index[name] = {
                "file": file,
                "label": f"SM_WP_C{tile}_{label}",
                "slots": slots,
                "collision": solid,
            }
            print(name, len(data), data.min(axis=(0, 1)), data.max(axis=(0, 1)))
    (OUT / "index.json").write_text(json.dumps(index, indent=2) + "\n")


def conflicts(canal):
    # Use exact installed collision centres. Reject the edge of the pool
    # buried in existing ground, as well as the submerged bank overlap.
    cyl = np.fromfile(ROLL / "R8i/trunks.bin", "<f8").reshape(-1, 6)
    xy = cyl[:, :2] / [100, -100]
    centers = sh.points(xy)
    near = sh.dwithin(centers, sh.LineString(canal.p), 24)
    xy, centers = xy[near], centers[near]
    radius = cyl[near, 3:5].max(axis=1) * 0.5
    walk = sh.union_all(
        [sh.LineString(p[:, :2]).buffer(1.36, cap_style="flat") for p in canal.walks.values()]
    )
    deck = sh.union_all(
        [sh.LineString([a[:2], b[:2]]).buffer(1.29, cap_style="flat") for a, b in canal.decks]
    )
    path = sh.dwithin(centers, walk.union(deck), radius)
    height = Grade(np.concatenate(canal.parts["pool"]))(xy)
    edge = sh.LineString(canal.p)
    distance = sh.line_locate_point(edge, centers)
    lengths = np.r_[0, np.cumsum(np.linalg.norm(np.diff(canal.p, axis=0), axis=1))]
    wet = (canal.grade(xy) < height - 0.025) & (
        sh.distance(edge, centers) < np.interp(distance, lengths, canal.w) - 0.65
    )
    targets = {
        tuple(np.round(p, 2)): "towpath" if b else "water" for p, b in zip(xy[wet | path], path[wet | path])
    }
    assert len(targets) == (wet | path).sum()
    rows = json.loads((ROLL / "R5a/trees/placements.json").read_bytes())["placements"]
    trees = {}
    for row in rows:
        key = row["x"], row["y"]
        if key in targets:
            x, y = key
            base = {k: row[k] for k in ("id", "x", "y", "z", "height_m", "trunk_m")}
            trees[row["id"]] = dict(
                **base, reason=targets[key], collision=f"R8dTrunk_{int(x // 150)}_{int(-y // 150)}"
            )
    assert len(trees) == len(targets)
    for name, field in [("verified", "near"), ("verified_far", "far")]:
        for entry in json.loads((ROLL / f"R5a/{name}.json").read_bytes()).values():
            if not entry["collision"]:
                for key in entry["ids"]:
                    if key in trees:
                        assert field not in trees[key]
                        trees[key][field] = entry["actor"]
    assert all(t["near"].replace("R5Tree_", "R5Far_") == t["far"] for t in trees.values())
    (OUT / "trees.json").write_text(json.dumps(list(trees.values()), indent=2) + "\n")
    print("Conflicts in pool and on trail", wet.sum(), path.sum())


if __name__ == "__main__":
    assert __debug__
    OUT.mkdir(parents=True, exist_ok=True)
    canal = Canal()
    canal.build()
    write_meshes(canal)
    conflicts(canal)
