"""Desktop preview of individually fitted planting around Market Square.

Run python -B tools/regional/blocks/plants.py with the local rollout inputs.
Survey coordinates in this file point toward Sophia (+u) and Amelia (+v).
"""

import sys
from functools import cache
from math import cos, sin, tau
from pathlib import Path
from random import Random

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import itertools

from blocks import street_ground as street
from streetscene import lowplants as low
from streetscene.understory import (
    SIZE,
    _heights,
    basis,
    load,
    np,
    plan,
    project,
    require,
    sh,
    tilt,
)

SAVED = street.ROLL.parent
FRAME = np.array([[2.0, 1.0], [-1.0, 2.0]]) / np.sqrt(5)
SOD = "/Game/MarketSquare/Exteriors_3L1/MI_3L_Sod"
SOIL = "/Game/MarketSquare/StreetLife/M_MS_Soil"
BRICK = "/Game/MarketSquare/Detail/M_MS_Brick"
STONE = (0.30, 0.276, 0.23)
IRON = (0.031, 0.035, 0.033)


def point(uv):
    return np.asarray(uv) @ FRAME


def actor(
    key,
    mesh,
    xyz,
    role,
    evidence,
    scale=(1.0, 1.0, 1.0),
    yaw_deg=0.0,
    pitch_deg=0.0,
    roll_deg=0.0,
):
    return {
        "id": "Plant_" + key,
        "mesh": mesh,
        "xyz_cm": ((np.asarray(xyz) - [0, 0, 10]) * [100, -100, 100]).tolist(),
        "rotation": [pitch_deg, yaw_deg, roll_deg],
        "scale": list(scale),
        "role": role,
        "evidence": evidence,
    }


@cache
def buildings():
    data = load(SAVED / "phase4c/c1/blender/publish/current.json")
    triangles = np.concatenate(
        [
            np.asarray(m["vertices"])[m["faces"]]
            for m in data["meshes"]
            if m["kind"].startswith("building")
        ]
    )
    return sh.STRtree(plan(triangles))


@cache
def trunks():
    raw = np.fromfile(street.ROLL / "R8i/trunks.bin", "<f8").reshape(-1, 6)
    require(len(raw) == 337813, "Recheck R8i trunks")
    return raw[np.linalg.norm(raw[:, :2], axis=1) < 20000, :2] / [100, -100]


def distance(tree, shape):
    return shape.distance(tree.geometries[tree.nearest(shape)])


def ground(xy, radius, surface):
    # Keep the C1 and protected 3M4 obstacles, even where R3 z is unavailable.
    layers = dict(street.patch(xy, radius))
    world = layers.pop(surface)
    paving = {k: sh.STRtree(plan(v)) for k, v in layers.items()}
    return world, paving


class Bed:
    """Clip every finish to the terrain faces. Average grade is inadequate at folds."""

    def __init__(self, name, area, evidence, surface="ground"):
        self.name = name
        self.evidence = evidence
        self.uv = np.asarray(area.centroid.coords[0])
        self.xy = point(self.uv)
        self.shape = sh.Polygon(point(area.exterior.coords))
        radius = max(np.linalg.norm(point(area.exterior.coords) - self.xy, axis=1))
        self.world, self.paving = ground(self.xy, radius + 5, surface)
        self.test(self.shape)
        self.parts = {}
        self.rows = []
        self.xyz = np.r_[self.xy, self.height([self.xy])[0]]
        # Intersections are computed in street axes so narrow, parallel strips
        # share exactly the same border. Do not extrapolate across a road gap.
        self.terrain = sh.polygons(self.world[:, :, :2] @ FRAME.T)

    def height(self, xy):
        z = _heights(self.world, xy)
        require(np.isfinite(z).all(), self.name + " missing terrain")
        return z

    def test(self, shape):
        require(distance(buildings(), shape) > 0.36, self.name + " touches buildings")
        for k, tree in self.paving.items():
            require(distance(tree, shape) > 0.04, self.name + " touches " + k)

    def surface(self, poly, material, lift, color=(1.0, 1.0, 1.0)):
        cuts = sh.intersection(self.terrain, poly)
        require(
            abs(sum(sh.area(cuts)) - poly.area) < 1e-6, self.name + " incomplete grade"
        )
        # Evaluate the parent plane explicitly at shared edges. A second
        # point-in-triangle query can lose a vertex to a rounding difference.
        pieces, owner = sh.get_parts(
            sh.constrained_delaunay_triangles(cuts), return_index=True
        )
        mask = sh.area(pieces) > 1e-8
        pieces = sh.orient_polygons(pieces[mask])
        uv = sh.get_coordinates(pieces).reshape(-1, 4, 2)[:, :3, :]
        xy = point(uv)
        a, b, c = self.world[owner[mask]].transpose(1, 0, 2)
        n = np.cross(b - a, c - a)
        dz = np.sum((xy - a[:, None, :2]) * n[:, None, :2], axis=2) / n[:, None, 2]
        z = (a[:, None, 2] - dz + lift)[:, :, None]
        local = (np.concatenate([xy, z], axis=2) - self.xyz) * [100, -100, 100]
        # The Market Square soil map has a brick edge. Sample only the loam.
        if material == SOIL:
            lo, hi = np.asarray(poly.bounds).reshape(2, 2)
            texture = 0.5 + (uv - (lo + hi) / 2) * [0.63, -0.63] / (hi - lo)
        elif material == BRICK:
            texture = uv * [-1.0, 1.0] / 2.4
            texture -= np.rint(texture.mean(axis=1, keepdims=True))
        else:
            texture = (uv - self.uv) * [1.0, -1.0] / 1.6
        faces = self.parts.setdefault(material, [])
        for xyz, tc in zip(local.tolist(), texture.tolist(), strict=True):
            faces.append((xyz, tc, [color] * 3))

    def finish(self, rows, geometry):
        mesh = "/Game/Blocks01/SM_Plant_" + self.name
        rows.append(actor(self.name, mesh, self.xyz, "planting surface", self.evidence))
        geometry[mesh] = self.parts
        rows.extend(self.rows)

    def plant(self, label, uv, kind, size, angle, lift):
        xy = point(uv)
        # Fit a local slope to the full root span of a hedge or a single crown.
        yaw = angle - 26.56505118
        sx, sy, _ = size
        half = (0.44 * sx, 0.17 * sy) if kind == low.HEDGE else (0.10 * sx, 0.10 * sy)
        probes = (
            xy
            + np.array([[-1, -1], [-1, 1], [1, 1], [1, -1], [0, 0]])
            * half
            @ basis({"yaw_deg": yaw, "pitch_deg": 0.0, "roll_deg": 0.0})[:2, :2]
        )
        slope = np.linalg.lstsq(
            probes - xy, self.height(probes) - self.height([xy])[0], rcond=None
        )[0]
        scale = np.array(size) / SIZE[kind]
        rotation = tilt(yaw, slope)
        # Check the tilted bounding box and all low stem bases against grade.
        frame = basis(rotation)
        roots = feet(kind) * scale @ frame
        dz = self.height(xy + roots[:, :2]) + lift - roots[:, 2]
        require(np.ptp(dz) < 0.045, self.name + " grade too rough for roots")
        xyz = np.r_[xy, min(dz) - 0.003]
        outline = project(dict(**rotation, xyz_m=xyz, scale=scale), SIZE[kind])
        self.test(outline)
        require(
            self.shape.contains(sh.MultiPoint(xy + roots[:, :2]).convex_hull),
            self.name + " roots outside bed",
        )
        require(
            sh.distance(outline, sh.points(trunks())).min() > 0.6,
            self.name + " on trunk",
        )
        self.rows.append(
            actor(
                self.name + "_" + label,
                kind,
                xyz,
                "low planting",
                self.evidence,
                scale,
                **rotation,
            )
        )


@cache
def feet(kind):
    groups = low.geometry(kind)
    vertices = np.array([p for xyz, _, _ in groups[low.PALETTE] for p in xyz])
    return np.unique(vertices[vertices[:, 2] < 0.01], axis=0) / 100


def drift(bed, key, centers, lift=0.008):
    rand = Random(bed.name + key).uniform
    for i, (u, v, d) in enumerate(centers):
        kind = low.SHRUB if d > 0.55 else low.CLUMP
        bed.plant(
            f"{key}_{i}",
            (u, v),
            kind,
            (d, d * rand(0.86, 1.08), d * rand(0.64, 0.98)),
            rand(0, 360),
            lift,
        )


def gate(bed):
    """Two gently stepped rails and a pair of taller posts at the opening."""
    bed.parts.setdefault(low.PALETTE, [])
    v = 111.15

    def beam(x0, x1, bottom, top, width, color=IRON):
        uv = np.array(
            [[x0, v - width], [x1, v - width], [x1, v + width], [x0, v + width]]
        )
        xy = point(uv)
        z = bed.height(xy)
        a = np.column_stack([xy, z + bottom])
        b = np.column_stack([xy, z + top])
        pts = ((np.concatenate([a, b]) - bed.xyz) * [100, -100, 100]).tolist()
        for i, j, k, l in [
            (4, 5, 6, 7),
            (0, 1, 5, 4),
            (1, 2, 6, 5),
            (2, 3, 7, 6),
            (3, 0, 4, 7),
            (3, 2, 1, 0),
        ]:
            low.solid(bed.parts, pts[i], pts[j], pts[k], color)
            low.solid(bed.parts, pts[i], pts[k], pts[l], color)

    for a, b in [(-46.9, -35.6), (-33.7, -24.1)]:
        xs = np.linspace(a, b, 1 + round((b - a) / 1.8))
        for x in xs:
            h = 1.22 if x in (-35.6, -33.7) else 1.02
            beam(x - 0.055, x + 0.055, -0.025, h, 0.055)
            beam(x - 0.074, x + 0.074, h - 0.01, h + 0.03, 0.074, (0.068, 0.067, 0.057))
        for x, y in itertools.pairwise(xs):
            for z in (0.20, 0.83):
                beam(x, y, z, z + 0.038, 0.017)
            for t in np.linspace(x, y, 13)[1:-1]:
                beam(t - 0.011, t + 0.011, 0.13, 0.95, 0.011)


def garden():
    shape = sh.box(-47.0, 94.75, -24.1, 111.50)
    bed = Bed(
        "A_Amelia",
        shape,
        "Amelia garden, March 26 oblique. Gate, paths, beds and fence estimated.",
    )
    gate(bed)
    outer = sh.Polygon(
        [(-34.65, 106.45), (-29.1, 101.8), (-34.65, 97.2), (-40.2, 101.8)]
    )
    island = outer.buffer(-1.43, join_style="mitre")
    paths = sh.union_all(
        [
            outer.difference(island),
            sh.box(-35.48, 105.1, -33.82, 111.5),
            sh.box(-30.3, 101.08, -24.1, 102.52),
        ]
    )
    bed.surface(shape.difference(paths).difference(island), SOD, 0.008)
    # The original R2 sidewalk stops on both sides of this opening.
    # Continue only over bare terrain and meet both slabs at their exact edges.
    # The dropped section also replaces the gutter. Clip at the asphalt
    # boundary instead of ending the brick at the adjoining curb backs.
    throat = sh.box(-35.48, 111.5, -33.82, 114.17).union(
        sh.box(-39, 114.17, -31, 116.2)
    )
    join = sh.union_all(sh.intersection(bed.terrain, throat))
    require(
        join.geom_type == "Polygon"
        and join.contains(sh.box(-38.0, 114.3, -31.6, 115.85))
        and join.bounds[3] < 116.2,
        "Check Amelia slab and driveway limits",
    )
    bed.surface(paths.union(join), BRICK, 0.008)
    bed.surface(island, SOIL, 0.011)
    for side, (a, b) in enumerate([(-46.4, -35.9), (-33.45, -24.45)]):
        xs = np.linspace(a, b, 10)
        for i, (x, y) in enumerate(itertools.pairwise(xs)):
            bed.plant(
                f"hedge_{side}_{i}",
                ((x + y) / 2, 110.52),
                low.HEDGE,
                (y - x + 0.09, 0.76, 0.72 + 0.05 * cos(i)),
                180 * (i % 2),
                0.008,
            )
    drift(
        bed,
        "island",
        [
            (-34.7, 102.6, 1.03),
            (-35.4, 101.7, 1.10),
            (-34.4, 101.4, 0.92),
            (-33.6, 102.2, 0.88),
            (-33.2, 101.5, 0.68),
            (-34.7, 100.56, 0.72),
            (-35.47, 100.7, 0.43),
            (-36.5, 101.8, 0.45),
            (-36.15, 102.35, 0.44),
            (-32.55, 101.8, 0.36),
            (-33.68, 101.05, 0.43),
        ],
        0.011,
    )
    drift(
        bed,
        "cottage",
        [
            (-25.6, 109.3, 0.94),
            (-25.1, 108.4, 1.14),
            (-25.5, 107.35, 0.96),
            (-25.9, 106.7, 0.66),
            (-26.5, 107.8, 0.47),
            (-26.1, 108.2, 0.38),
            (-25.8, 106.1, 0.4),
            (-25.45, 105.86, 0.34),
            (-25.23, 104.89, 0.41),
        ],
    )
    drift(
        bed,
        "wall",
        [
            (-26.4, 95.7, 1.04),
            (-27.5, 95.5, 1.1),
            (-28.45, 95.85, 1.32),
            (-29.65, 95.7, 1.03),
            (-30.6, 95.7, 0.70),
            (-29.2, 96.56, 0.45),
            (-29.5, 96.53, 0.43),
            (-28.6, 96.8, 0.38),
            (-28.8, 97.04, 0.36),
        ],
    )
    return bed


def church():
    for name, a, b, end in [("left", 101.6, 105.8, 104.7), ("right", 92.7, 97.0, 93.8)]:
        area = sh.box(-89.45, a, -87.38, b)
        bed = Bed(
            "A_Church_" + name,
            area,
            "Observed boxed hedge flanking the paired red doors. "
            "Estimated lawn limits and upright evergreen.",
        )
        bed.surface(area, SOD, 0.008)
        limits = np.linspace(a + 0.12, b - 0.12, 5)
        for i, (start, stop) in enumerate(itertools.pairwise(limits)):
            bed.plant(
                "hedge_" + str(i),
                (-88.99, (start + stop) / 2),
                low.HEDGE,
                (stop - start + 0.10, 0.73, 0.84),
                90 + 180 * (i % 2),
                0.008,
            )
        # Upright clipped foliage by the outer end behind the lower hedge.
        bed.plant("evergreen", (-88.05, end), low.HEDGE, (0.85, 0.85, 1.54), 90, 0.008)
        yield bed


def yards():
    yield garden()
    yield from church()
    # Keep the small corner of lawn open toward Sophia.
    c = sh.box(86.5, -111.2, 91.46, -107.2)
    verge = Bed(
        "C_George", c, "George and Sophia lawn corner, shape and dimensions estimated."
    )
    verge.surface(c, SOD, 0.008)
    drift(
        verge,
        "corner",
        [(87.0, -107.65, 0.38), (87.4, -107.71, 0.28), (87.33, -108.08, 0.31)],
    )
    yield verge

    b = sh.Polygon(
        [
            (56, 34.8),
            (74.5, 34.8),
            (74.5, 46.4),
            (55.5, 46.4),
            (54.8, 44.5),
            (54.8, 40.5),
            (56, 39.7),
        ]
    )
    lawn = Bed(
        "B_SophiaGarden",
        b,
        "B yard, mapped and observed turf, estimated perimeter and planting",
    )
    lawn.surface(b, SOD, 0.008)
    drift(
        lawn,
        "south",
        [
            (72.6, 35.55, 0.93),
            (73.55, 35.8, 1.12),
            (73.75, 36.67, 0.81),
            (73.04, 36.32, 0.39),
            (72.35, 36.19, 0.41),
            (71.93, 35.80, 0.34),
            (70.70, 35.38, 0.33),
            (70.42, 35.60, 0.27),
            (73.70, 37.52, 0.46),
        ],
    )
    drift(
        lawn,
        "north",
        [
            (56.20, 45.5, 0.84),
            (57.12, 45.75, 0.69),
            (55.92, 44.78, 0.43),
            (56.55, 44.98, 0.44),
            (57.85, 45.66, 0.33),
            (57.47, 45.30, 0.45),
        ],
    )
    yield lawn


@cache
def model(broad):
    name = "BroadTree" if broad else "StreetTree"
    (mesh,) = load(SAVED / f"phase4a1/transfer/{name}.json")["meshes"]
    return (
        "/Game/Streetscape/" + mesh["name"],
        np.array(mesh["vertices"]),
        np.asarray(mesh["faces"]),
    )


@cache
def blossoms():
    """Small cream flower clusters centered on the BroadTree's folded sprays."""
    rng = Random(20260326)
    _, vertices, faces = model(True)
    src = load(SAVED / "phase4a1/transfer/BroadTree.json")["meshes"][0]
    sprays = faces[np.asarray(src["slots"]) == 1].reshape(-1, 12, 3)
    parts = {low.PALETTE: []}
    for spray in sprays:
        if rng.random() < 0.24:
            continue
        # Cluster flowers on the outer half of each spray so that they reach
        # its silhouette, leaving gaps between groups of spring blossom.
        for j in rng.sample((5, 7, 9, 10, 11), 3):
            p = vertices[spray[j]].mean(0) * [100, -100, 100]
            a, r = rng.random() * tau, rng.uniform(7.6, 11.4)
            tint = rng.uniform(0.87, 1.0)
            pink = (tint, 0.97 * tint, 0.93 * tint)
            ring = [
                p + [r * cos(t), r * sin(t), r * (0.34 + 0.92 * sin(t + a))]
                for t in (a + i * tau / 5 for i in range(5))
            ]
            for i in range(5):
                low.solid(
                    parts,
                    p.tolist(),
                    ring[i - 1].tolist(),
                    ring[i].tolist(),
                    ((0.76, 0.61, 0.41), pink, (0.97, 0.95, 0.89)),
                    True,
                )
    return parts


def grate(bed, uv, width):
    # Separate strips leave loam visible between the radial bars of the grate.
    dot = sh.Point(uv)
    rim = dot.buffer(width, quad_segs=12)
    bed.surface(rim, SOIL, 0.015)
    steel = rim.difference(dot.buffer(width - 0.038, quad_segs=12))
    for r in (0.235, 0.36):
        steel = steel.union(dot.buffer(r).difference(dot.buffer(r - 0.022)))
    spokes = []
    for i in range(28):
        a = tau * i / 28
        side = np.array([-sin(a), cos(a)]) * 0.011
        axis = np.array([cos(a), sin(a)])
        lo, hi = uv + 0.226 * axis, uv + (width - 0.02) * axis
        spokes.append(sh.Polygon([lo - side, hi - side, hi + side, lo + side]))
    bed.surface(steel.union(sh.union_all(spokes)), low.PALETTE, 0.022, IRON)


def tree_beds(geometry):
    data = load(HERE / "plants.json")
    crowns = []
    for name, u, v, angle, sx, sy, sz in data["trees"]:
        group = name[:2]
        evidence = data["groups"][group] + " Estimated well, base, height and habit."
        slot = group == "BS"
        bloom = name in data["flowering"]
        uv = np.array([u, v])
        radius = 0.57 if bloom else 0.49
        shape = (
            sh.box(u - 0.59, v - 1.93, u + 0.59, v + 1.93)
            if slot
            else sh.Point(uv).buffer(radius, quad_segs=12)
        )
        bed = Bed(
            name, shape, evidence, "SiteSidewalk" if group in ("AW", "CC") else "ground"
        )
        if slot:
            soil = shape.buffer(-0.083, join_style="mitre")
            bed.surface(soil, SOIL, 0.009)
            bed.surface(shape.difference(soil), low.PALETTE, 0.014, STONE)
            sign = -1 if name.endswith("2") else 1
            drift(
                bed,
                "tuft",
                [
                    (u - 0.09, v + sign * 1.50, 0.42),
                    (u + 0.13, v + sign * 1.16, 0.34),
                    (u - 0.14, v + sign * 0.86, 0.33),
                    (u + 0.08, v - sign * 1.23, 0.48),
                ],
                0.009,
            )
        else:
            grate(bed, uv, radius)
        mesh, raw, faces = model(bloom or name in data["spreading"])
        scale = (sx, sy, sz)
        yaw = angle - 26.56505118
        xyz = bed.xyz + [0, 0, 0.012]
        # Blender local +Y points left. A positive Unreal yaw turns clockwise.
        tree = (raw * [sx, -sy, sz]) @ basis(
            {"yaw_deg": yaw, "pitch_deg": 0.0, "roll_deg": 0.0}
        ) + xyz
        seat = tree[raw[:, 2] < -0.055]
        sink = max(0.0, 0.005 - min(bed.height(seat[:, :2]) - seat[:, 2]))
        tree[:, 2] -= sink
        xyz[2] -= sink
        test_tree(bed, tree, faces, raw, crowns)
        bed.rows.append(
            actor(name + "_tree", mesh, xyz, "street tree", evidence, scale, yaw)
        )
        if bloom:
            key = "/Game/Blocks01/SM_Plant_Blossom"
            geometry[key] = blossoms()
            bed.rows.append(
                actor(
                    name + "_flower", key, xyz, "flowering crown", evidence, scale, yaw
                )
            )
        yield bed


def test_tree(bed, tree, faces, raw, crowns):
    def check(test, reason):
        require(test, bed.name + " " + reason)

    seat = tree[raw[:, 2] < -0.055]
    depth = bed.height(seat[:, :2]) + 0.009 - seat[:, 2]
    check(depth.min() > 0.008 and depth.max() < 0.16, "root seat")
    check(np.linalg.norm(trunks() - bed.xy, axis=1).min() > 8, "near old trunk")
    crown = sh.MultiPoint(tree[:, :2]).convex_hull
    check(distance(buildings(), crown) > 0.36, "branch reaches exterior")
    check(all(crown.distance(other) > 0.25 for other in crowns), "crown overlap")
    crowns.append(crown)
    # Including faces crossing the limit makes this conservative for both
    # branches and sprays. Add a vertical allowance for nearby uphill paving.
    tri = tree[faces]
    for key, obstacles in bed.paving.items():
        road = key in ("Road", "Asphalt", "Gutter", "Curb")
        height = 4.6 if road else 2.4
        low = tri[tri[:, :, 2].min(axis=1) < bed.xyz[2] + height + 0.30]
        outline = sh.MultiPoint(low[:, :, :2].reshape(-1, 2)).convex_hull
        check(distance(obstacles, outline) > 0.09, f"low branch over {key}")
    check(distance(buildings(), bed.shape) > 1.50, "pedestrian pinch point")
    for r in load(HERE / "street.json")["fixtures"]:
        p = sh.Point(point(r["xy"]))
        check(
            p.distance(bed.shape) > 0.50 and p.distance(crown) > 0.32, "near " + r["id"]
        )


@cache
def build():
    rows, geometry = [], {}
    for bed in yards():
        bed.finish(rows, geometry)
    for bed in tree_beds(geometry):
        bed.finish(rows, geometry)
    require(len({r["id"] for r in rows}) == len(rows), "Repeated planting ID")
    return rows, geometry


def placements():
    return build()[0]


def geometry():
    return build()[1]


if __name__ == "__main__":
    from collections import Counter

    print(Counter(row["role"] for row in placements()))
    print(
        "New surface triangles",
        sum(len(f) for g in geometry().values() for f in g.values()),
    )
