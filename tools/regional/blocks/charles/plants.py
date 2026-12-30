"""Ground-fitted planting between Charles and Princess Anne. Dimensions in metres."""

from functools import cache
from random import Random

from . import public
from .public import GRID, HERE, np, sh

# isort: split
from blocks import plants as kit
from streetscene import lowplants as low

DATA = kit.load(HERE / "plants.json")
NOTE = (
    " March 2026 visual reference. Plant sizes, positions and ground limits estimated."
)
require = kit.require


class Bed(kit.Bed):
    """Blocks01 loam, grates and tilted planting on C1."""

    def __init__(self, name, area, evidence, layer="ground"):
        self.name, self.evidence = name, evidence + NOTE
        self.uv = np.array(area.centroid.coords[0])
        self.xy = self.uv @ GRID
        self.shape = sh.transform(area, lambda coords: coords @ GRID)
        self.rows, self.parts = [], {}
        radius = max(np.linalg.norm(sh.get_coordinates(area) - self.uv, axis=1))
        self.world = dict(public.patch(self.xy, radius + 1))[layer]
        self.terrain = sh.polygons(self.world[:, :, :2] @ GRID.T)
        self.xyz = np.r_[self.xy, self.height([self.xy])[0]]

    def test(self, outline):
        require(self.shape.contains(outline), self.name + " outside planted area")

    def finish(self, rows, geometry):
        path = "/Game/Blocks03/SM_Plant_" + self.name
        rows.append(
            kit.actor(self.name, path, self.xyz, "planting surface", self.evidence)
        )
        geometry[path] = self.parts
        rows.extend(self.rows)


@cache
def evergreen():
    """Fold the dark Lee leaf sprays into an upright taper around one stem."""
    parts = {low.PALETTE: [], low.LEAF: []}
    rng = Random(318904)
    low.stem(parts, (0, 0, -7), (0, 0, 337), 7)
    for i in range(208):
        t = (i + rng.random()) / 208
        az = i * 2.4 + rng.uniform(-0.23, 0.23)
        reach = (1 - t**1.95) * rng.uniform(47, 65)
        base = (0, 0, 28 + t * 284)
        mid = low.add(base, low.radial(az, reach * 0.54, 11))
        low.stem(parts, base, mid, 1.12)
        for j, p in enumerate([mid, low.add(base, low.radial(az, reach * 0.22, 4))]):
            low.spray(
                parts,
                p,
                az + j * 0.38,
                0.61 + t * 0.66 + rng.uniform(-0.31, 0.2),
                rng.uniform(36, 52),
                rng.uniform(36, 57),
                rng.uniform(-0.7, 0.7),
                3 if t < 0.89 or j else 0,
            )
    return parts


@cache
def model(habit):
    if habit != "cedar":
        return kit.model(habit != "street")
    raw = np.array([tri for slot in evergreen().values() for tri, _, _ in slot])
    return (
        "/Game/Blocks03/SM_Plant_Upright",
        raw.reshape(-1, 3) / [100, -100, 100],
        np.arange(raw.size // 3).reshape(-1, 3),
    )


def tree(entry, shapes):
    name, u, v, angle, sx, sy, sz, habit = entry
    group = name.rstrip("0123456789")
    uv = np.array([u, v])
    well = len(group) == 2
    radius = 0.49 if well else 0.73
    area = sh.Point(uv).buffer(radius, quad_segs=12)
    z, layer = public.surface(uv @ GRID)
    require(layer in public.WALK, name + " in road")
    bed = Bed(name, area, DATA["groups"][group], layer)
    if well:
        kit.grate(bed, uv, radius)
    else:
        bed.surface(area, kit.SOIL, 0.015)

    mesh, raw, _ = model(habit)
    if habit == "cedar":
        shapes[mesh] = evergreen()
    yaw = angle - 26.56505118
    scale = [sx, sy, sz]
    frame = kit.basis({"yaw_deg": yaw, "pitch_deg": 0, "roll_deg": 0})
    xyz = np.r_[bed.xy, z + 0.012]
    roots = (raw[raw[:, 2] < -0.055] * [sx, -sy, sz]) @ frame + xyz
    depth = bed.height(roots[:, :2]) + 0.015 - roots[:, 2]
    sink = max(0, 0.011 - min(depth))
    require(max(depth) + sink < 0.17, name + " tree base")
    xyz[2] -= sink
    bed.rows.append(
        kit.actor(name + "_tree", mesh, xyz, "street tree", bed.evidence, scale, yaw)
    )
    if habit == "white":
        key = "/Game/Blocks03/SM_Plant_" + habit
        shapes[key] = kit.blossoms()
        bed.rows.append(
            kit.actor(
                name + "_flower", key, xyz, "flowering crown", bed.evidence, scale, yaw
            )
        )
    return bed


# Short drifts. The larger blossoms stand behind a lower fringe of rushes.
def drift(u, v, angle=0, scale=1):
    frame = np.array([[0, 1], [-1, 0]]) if angle == 90 else np.eye(2)
    if angle == 180:
        frame *= -1
    return [
        (*([u, v] + np.array([x, y]) @ frame * scale), size * scale)
        for x, y, size in (
            (0, 0, 0.82),
            (0.84, 0.09, 1.01),
            (1.72, 0.02, 0.85),
            (2.42, -0.07, 0.64),
            (0.19, -0.56, 0.42),
            (0.66, -0.64, 0.39),
            (1.12, -0.6, 0.43),
            (1.63, -0.55, 0.39),
            (1.98, -0.5, 0.35),
        )
    ]


BORDERS = {
    "FCourt": [
        *drift(-184.02, 75.36, 90, 1.08),
        *drift(-179.26, 77.93, 0, 1.23),
        *drift(-168.81, 74.85, 0, 1.1),
        *drift(-159.1, 78.12),
        *drift(-154.11, 63.06, 90, 1.23),
        *drift(-150.97, 71.32, 180),
    ],
    "FHouse": [*drift(-170.98, 108.28, 0, 1.1), *drift(-161.1, 108.22, 180)],
    "FIsland": [*drift(-151.58, 58.82), *drift(-147.46, 53.03, 180)],
    "FStrip": [
        *drift(-112.78, 73.03, 0, 0.89),
        *drift(-112.9, 86.11, 0, 0.9),
        *drift(-110.56, 90.87, 180, 0.89),
        *drift(-112.83, 102.58, 0, 0.91),
    ],
    "FMedian": [*drift(-130.58, 68.18, 90), *drift(-130.54, 90.92, 90)],
    "FRow": [*drift(-140.19, 64.62), *drift(-132.5, 64.49, 0, 0.92)],
    "GCourt": [*drift(-139.22, -13.94, 0, 0.91), *drift(-122.3, -10.36, 180, 0.76)],
    "GLot": [*drift(-159.15, -78.91, 0, 0.94)],
    "GRow": [*drift(-145.36, -81.82, 0, 0.93), *drift(-119.83, -81.93, 0, 0.96)],
}


# Start, count, module height, and direction for the clipped hedge runs.
HEDGES = {
    "FCourt": [(-177.9, 76.13, 3, 1.02, 0), (-154.26, 67.11, 5, 1.14, 90)],
    "FHouse": [(-171.04, 110.28, 4, 0.82, 0), (-164.6, 110.27, 4, 0.87, 0)],
    "GRow": [(-148.55, -83.01, 10, 0.86, 0), (-129.97, -83.01, 15, 0.89, 0)],
}


def lawns():
    # Keep the crossings through the lots and the side drive at 904 clear.
    for name, bounds in {
        "FCourt": (-185, 73.65, -148, 79),
        "FIsland": (-152.5, 52, -146.5, 60),
        "FRow": (-141, 63, -110, 66),
        "FHouse": (-172, 107, -160, 111),
        "FStrip": (-113.75, 67, -109.7, 109),
        "FMedian": (-131.5, 67, -128, 109),
        "GCourt": (-125, -15, -121.65, -9.52),
        "GLot": (-160, -80, -156, -76),
        "GRow": (-149.5, -83.5, -112, -80.5),
    }.items():
        area = sh.box(*bounds)
        if name == "FCourt":
            area = area.union(sh.box(-155, 62, -150, 76))
        if name in ("FStrip", "FMedian"):
            area = area.difference(sh.box(-140, 87, -105, 90))
        if name == "GCourt":
            area = area.union(sh.box(-140, -15, -136, -9.52))
        if name == "FRow":
            area = area.difference(sh.box(-121.75, 62, -115.75, 67))
        if name == "GRow":
            area = area.difference(sh.box(-137, -84, -131, -80))
        yield name, area, DATA["groups"][name], BORDERS[name]


def lawn(name, area, evidence, plants):
    bed = Bed(name, area, evidence)
    bed.surface(area, kit.SOD, 0.008)
    if name == "FStrip":
        # A low mulch border grounds the first drift in views across Princess Anne.
        edge = sh.LineString([(-112.76, 72.88), (-110.69, 72.88)]).buffer(0.64)
        require(area.contains(edge), "Mulch beyond Princess Anne lawn")
        bed.surface(edge, kit.SOIL, 0.015)
    kit.drift(bed, "border", plants)
    for j, (u, v, count, height, angle) in enumerate(HEDGES.get(name, [])):
        for i in range(count):
            center = (u, v + i * 1.18) if angle else (u + i * 1.18, v)
            bed.plant(
                f"hedge{j}_{i}", center, low.HEDGE, (1.22, 0.69, height), angle, 0.008
            )
    return bed


@cache
def build():
    rows, shapes = [], {}
    for spec in lawns():
        lawn(*spec).finish(rows, shapes)
    for entry in DATA["trees"]:
        tree(entry, shapes).finish(rows, shapes)
    require(len(rows) == len({r["id"] for r in rows}), "Duplicate planting ID")
    return rows, shapes


def placements():
    return build()[0]


def geometry():
    return build()[1]
