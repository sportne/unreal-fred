"""Planting in the George–Hanover transient comparison. All dimensions in metres."""

from functools import cache

from . import public, yards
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
    """Blocks01 loam, grates and tilted planting over either C1 or C2."""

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
        path = "/Game/Blocks02/SM_Plant_" + self.name
        rows.append(
            kit.actor(self.name, path, self.xyz, "planting surface", self.evidence)
        )
        geometry[path] = self.parts
        rows.extend(self.rows)


@cache
def flowers(tint):
    """Use the same folded spray locations, with a warmer center on the pink trees."""
    if tint == "white":
        return kit.blossoms()
    faces = []
    for xyz, uv, cols in kit.blossoms()[low.PALETTE]:
        color = [(r, g * 0.39, b * 0.57) for r, g, b in cols]
        faces.append((xyz, uv, color))
    return {low.PALETTE: faces}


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

    mesh, raw, _ = kit.model(habit != "street")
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
    if habit in ("white", "pink"):
        key = "/Game/Blocks02/SM_Plant_" + habit
        shapes[key] = flowers(habit)
        bed.rows.append(
            kit.actor(
                name + "_flower", key, xyz, "flowering crown", bed.evidence, scale, yaw
            )
        )
    return bed


def lawns():
    # Continue the grass to each edge of the public group's crossing paths.
    church = sh.box(-90.3, -154.8, -70, -132.2).difference(yards.PATH)
    yield (
        "DGarden",
        church,
        DATA["groups"]["DGarden"],
        [
            (-89.4, -133.15, 1.05),
            (-88.36, -133.26, 1.18),
            (-87.37, -133.13, 0.95),
            (-86.4, -133.03, 0.74),
            (-89.33, -134.42, 1.26),
            (-89.24, -135.54, 1.05),
            (-88.51, -134.17, 0.64),
            (-88.03, -133.9, 0.38),
            (-87.64, -133.95, 0.42),
            (-86.93, -133.79, 0.36),
            (-86.5, -133.69, 0.46),
            (-85.86, -133.54, 0.35),
            (-88.47, -135.19, 0.47),
            (-88.36, -135.6, 0.37),
            (-88.7, -136.02, 0.44),
            (-89.21, -136.35, 0.58),
            (-89.25, -146.58, 1.21),
            (-88.04, -146.54, 1.05),
            (-87.14, -146.74, 0.86),
            (-89.12, -147.67, 0.95),
            (-88.15, -147.34, 0.45),
            (-87.67, -147.32, 0.34),
            (-87.29, -147.42, 0.39),
            (-86.76, -147.32, 0.39),
            (-86.44, -147.06, 0.33),
            (-71.05, -153.52, 1.33),
            (-72.27, -153.76, 1.11),
            (-73.33, -153.69, 1.04),
            (-74.29, -153.52, 0.85),
            (-74.95, -153.75, 0.67),
            (-71.23, -152.21, 1.21),
            (-71.33, -151.14, 0.88),
            (-72.02, -152.72, 0.72),
            (-72.71, -152.74, 0.43),
            (-73.17, -152.83, 0.4),
            (-73.71, -152.88, 0.46),
            (-74.27, -152.72, 0.33),
            (-77.27, -142.32, 0.96),
            (-76.39, -142.26, 0.78),
            (-77.44, -141.5, 0.63),
            (-76.64, -141.62, 0.39),
            (-76.23, -141.62, 0.45),
            (-75.89, -141.99, 0.42),
            (-73.12, -133.03, 0.86),
            (-72.24, -133.22, 1.06),
            (-71.24, -133.41, 1.11),
            (-72.74, -133.94, 0.43),
            (-73.21, -133.69, 0.39),
            (-71.98, -134, 0.34),
        ],
    )

    # Plant the gap between the paved courts on Princess Anne.
    verge = sh.box(-90.3, -172.85, -88.19, -168.05)
    yield (
        "DPorch",
        verge,
        "Small church planting by the entrance.",
        [
            (-89.39, -171.76, 1.05),
            (-89.3, -170.6, 1.14),
            (-89.24, -169.29, 1.17),
            (-89.84, -171.07, 0.39),
            (-89.84, -170.06, 0.43),
            (-89.89, -169.74, 0.33),
        ],
    )

    # Leave a clear strip along the south side between the three enclosures.
    lane = sh.box(13, -160.5, 47.42, -154.38)
    for x in (22, 29.5, 37):
        lane = lane.difference(sh.box(x - 2.2, -156.98, x + 2.2, -154.02))
    yield (
        "ELane",
        lane,
        "Grass alley behind the Caroline shops.",
        [
            (13.9, -155.38, 1.01),
            (14.92, -155.52, 0.83),
            (15.77, -155.31, 0.74),
            (14.55, -156.24, 0.41),
            (14.96, -156.16, 0.48),
            (15.48, -156.07, 0.38),
            (25.23, -155.14, 0.73),
            (26.08, -155.24, 0.88),
            (26.74, -155.82, 0.41),
            (32.52, -155.37, 0.97),
            (33.53, -155.47, 0.84),
            (33.94, -156.04, 0.47),
            (46.39, -155.64, 1.21),
            (45.28, -155.43, 1.04),
            (46.53, -156.79, 0.91),
            (45.72, -156.63, 0.47),
            (45.34, -156.36, 0.44),
            (44.95, -156.13, 0.41),
        ],
    )
    north = sh.union_all(
        [
            sh.box(70.1, -154.5, 90.15, -148),
            sh.box(88.00, -148, 90.15, -143.0),
            sh.box(88.00, -137.24, 90.15, -132.25),
            sh.box(80.46, -133.73, 88.00, -132.25),
        ]
    )
    yield (
        "ENorth",
        north,
        DATA["groups"]["ENorth"],
        [
            (71.28, -153.37, 1.35),
            (72.53, -153.44, 1.22),
            (73.61, -153.52, 0.86),
            (71.15, -152.1, 1.13),
            (71.41, -151.06, 0.95),
            (72.1, -152.61, 0.53),
            (72.5, -152.59, 0.40),
            (73, -152.7, 0.32),
            (73.42, -152.79, 0.43),
            (85.27, -153.48, 0.92),
            (86.16, -153.35, 0.88),
            (86.85, -153.56, 0.68),
            (85.37, -152.83, 0.36),
            (86.62, -152.78, 0.43),
            (86.24, -152.63, 0.38),
            (89.21, -147.14, 0.96),
            (89, -146.05, 1.11),
            (89.13, -145.06, 0.71),
            (89.65, -144.6, 0.39),
            (89.55, -144.2, 0.37),
            (89.10, -144.34, 0.45),
            (89.01, -135.92, 1.16),
            (89.15, -135.05, 0.89),
            (89.67, -135.65, 0.34),
            (84.66, -133.02, 0.77),
            (85.54, -133.03, 0.86),
            (86.4, -133.07, 0.74),
            (86.99, -132.92, 0.39),
            (87.48, -132.97, 0.45),
            (87.29, -133.39, 0.39),
        ],
    )
    yield (
        "ESouth",
        sh.box(69.5, -209.5, 91.94, -203.6),
        DATA["groups"]["ESouth"],
        [
            (90.88, -208.38, 1.18),
            (89.67, -208.44, 1.09),
            (88.65, -208.57, 0.83),
            (90.9, -207.15, 1.13),
            (90.73, -206.09, 0.94),
            (90.83, -205.22, 0.69),
            (89.78, -207.52, 0.5),
            (89.99, -206.94, 0.45),
            (89.91, -206.48, 0.39),
            (75.67, -204.72, 1.14),
            (74.52, -204.64, 1.23),
            (73.36, -204.51, 0.82),
            (76.65, -204.57, 0.75),
            (76.18, -205.35, 0.47),
            (75.61, -205.53, 0.36),
            (74.92, -205.44, 0.47),
            (74.41, -205.54, 0.39),
        ],
    )


def lawn(name, area, evidence, plants):
    bed = Bed(name, area, evidence)
    bed.surface(area, kit.SOD, 0.008)
    kit.drift(bed, "border", plants)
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
