"""Courtyard paths, rear service lane, access aprons and Sophia parking."""

from functools import cache

from . import street
from .public import (
    GRAVEL,
    GRID,
    Surface,
    actor,
    central,
    kit,
    np,
    patch,
    sh,
    surface,
)

# isort: split
from streetscene import lowplants as low

NOTE = (
    "EagleView 26 March 2026 plan and obliques, 17 March 2026 south. "
    "Edges, dimensions, stalls and fittings estimated."
)

# The two crossing paths align with the hipped building's west entrance,
# and with the steps from the upper walk toward the court. Keep lawn panels
# available for planting on either side, and the door landing unobstructed.
PATH = sh.union_all(
    [
        sh.box(-90.3, -145.54, -68.95, -143.26),
        sh.box(-80.35, -155.7, -78.25, -132.2),
        sh.box(-70.55, -147.74, -68.95, -141.05),
    ]
)
FORECOURT = sh.union_all(
    [
        # Carry the same walk around the steps to the inset wall and leave
        # the planted rectangle exactly open against its paving edges.
        sh.box(-90.3, -184.02, -85.58, -167.6).difference(
            sh.box(-90.3, -172.85, -88.19, -168.05)
        ),
        sh.box(-90.3, -195.0, -87.91, -183.7),
        sh.box(-90.3, -168.0, -87.8, -157.42),
    ]
)
LANE = sh.union_all(
    [
        sh.box(-55.25, -235.0, -50.8, -132.2),
        sh.box(-55.49, -156.21, -49.47, -132.2),
        sh.box(-68.6, -203.58, -50.8, -185.62),
        sh.box(-88.3, -203.46, -68.6, -197.65),
        sh.box(-68.62, -185.62, -63.03, -155.3),
        sh.box(-68.62, -157.65, -50.8, -152.15),
        sh.box(-57.5, -210.77, -50.8, -203.58),
    ]
).difference(sh.box(-55.25, -185.42, -54.22, -157.84))

# The upper lot is reached between 106 and 102 George and from Sophia
# across the walk. Keep the two R8i stems in the green area to the north.
ASPHALT = sh.Polygon(
    [
        (59.15, -132.25),
        (69.1, -132.25),
        (69.1, -145.0),
        (70.0, -145.0),
        (70.0, -154.6),
        (92.05, -154.6),
        (92.05, -170.8),
        (47.45, -170.8),
        (47.45, -154.2),
        (59.15, -154.2),
    ]
)
DIVIDER = sh.box(50.28, -171.44, 84.9, -170.8)
GRAVEL_LOT = sh.Polygon(
    [
        (47.45, -170.8),
        (92.05, -170.8),
        (92.05, -203.45),
        (69.25, -203.45),
        (69.25, -235.7),
        (61.8, -235.7),
        (61.8, -206.45),
        (43.1, -206.45),
        (43.1, -175.93),
        (47.45, -175.93),
    ]
).difference(DIVIDER)
SERVICE = sh.union_all(
    [
        sh.box(69.25, -235.7, 76.35, -222.7),
        sh.box(69.25, -222.7, 74.53, -215.75),
        sh.box(42.8, -235.7, 61.8, -214.8),
        sh.box(51.93, -216.0, 61.8, -206.45),
        sh.box(87.26, -141.84, 90.15, -138.57),
        sh.box(40.99, -206.45, 43.1, -176.0),
    ]
)

# The two curb returns across Hanover end short of the crosswalks. Resurface
# the bare corner triangles up to the extant concrete and brick, only here.
RETURNS = sh.union_all(
    [
        sh.Polygon(
            [
                (5, -247.1),
                (9.84, -247.1),
                (9.82, -249.55),
                (7.32, -251.74),
                (5, -251.74),
            ]
        ),
        sh.Polygon(
            [
                (-5, -247.0),
                (-9.64, -247.0),
                (-9.66, -249.38),
                (-7.39, -252.37),
                (-5, -252.37),
            ]
        ),
    ]
)


def markings():
    """One row of twelve, four stalls on the west side and two wider bays."""
    lines = []

    def stroke(*points):
        lines.append(
            sh.LineString(points).buffer(0.05, cap_style="flat", join_style="mitre")
        )

    def bays(x, y, n, pitch, depth, turn=False):
        def p(s, t):
            return (x + t, y + s) if turn else (x + s, y + t)

        for i in range(n + 1):
            stroke(p(i * pitch, 0), p(i * pitch, depth))
        stroke(p(0, 0), p(n * pitch, 0))

    bays(53.8, -170.28, 12, 2.73, 5.18)
    bays(48.0, -165.52, 4, 2.70, 5.14, True)
    # The north entry has a striped aisle between two broader spaces.
    for y in (-142.65, -147.39):
        bays(68.71, y, 1, 3.12, -5.02, True)
    for x in np.arange(63.75, 67.60, 0.71):
        stroke((x, -144.27), (x + 1.04, -142.65))
    stroke((68.71, -144.27), (68.71, -142.65))
    return sh.union_all(lines)


def parallel():
    """Parallel markings on the near side of Hanover. Leave both exits clear."""
    ticks = []
    for start, n, pitch in (
        (-81.6, 4, 6.4),
        (-47.1, 5, 6.75),
        (13.1, 6, 6.95),
        (72.1, 2, 6.75),
    ):
        for x in start + np.arange(n + 1) * pitch:
            y = -239.96 - 0.0086 * x
            ticks.extend(
                (
                    sh.box(x - 0.9, y - 0.05, x + 0.9, y + 0.05),
                    sh.box(x - 0.05, y, x + 0.05, y + 0.91),
                )
            )
    return sh.union_all(ticks)


@cache
def _build():
    rows, shapes = [], {}
    for name, plan, mat in (
        ("D_Path", PATH, kit.BRICK),
        ("D_Forecourt", FORECOURT, kit.CONCRETE),
        ("D_Lane", LANE, kit.ASPHALT),
        ("E_Lot", ASPHALT, kit.ASPHALT),
        ("E_Median", DIVIDER, kit.CONCRETE),
        ("E_Gravel", GRAVEL_LOT, GRAVEL),
        ("E_Service", SERVICE, kit.ASPHALT),
        ("Hanover_Returns", RETURNS, kit.ASPHALT),
    ):
        area = plan.difference(sh.union_all(list(street.walks().values())))
        mesh = Surface("YD_" + name, "yard", NOTE)
        mesh.lay(area, ["ground"], mat)
        mesh.emit(rows, shapes)
    for name, area, label in (
        ("E_Stalls", markings(), "ground"),
        ("Hanover", parallel(), "Asphalt"),
    ):
        mesh = Surface("YD_" + name, "parking paint", NOTE)
        mesh.lay(area, [label], kit.STRIPE, lift=0.014 if label == "ground" else 0.006)
        mesh.emit(rows, shapes)
    for key, limits in APRONS.items():
        mesh = "/Game/Blocks02/SM_Apron_" + key
        origin, shapes[mesh] = apron(key, *limits)
        rows.append(actor("Street_" + key + "_Apron", "curb apron", mesh, origin, NOTE))
    fittings(rows, shapes)
    return rows, shapes


def placements():
    return _build()[0]


def geometry():
    return _build()[1]


# Stations along the observed access points. The earlier R2 curb is continuous
# here. These visual aprons follow the Blocks01 47 cm profile and 50 cm flares.
APRONS = {
    "ES_Lot": (-162.45, -154.80),
    "DH_Lane": (-55.45, -50.60),
    "EH_Exit": (61.55, 69.48),
}


def apron(key, lo, hi):
    if key.startswith("ES"):
        return kit._apron(lo, hi)
    # Rotate the section into the shallow east-west Hanover slope and
    # interpolate the actual crest, toe and intervening tile boundaries.
    basis = np.array([[0.0, -1.0], [1.0, 0.0]]) @ GRID
    mid = (hi + lo) / 2
    depth = 237.58 + 0.0086 * mid
    local = dict(patch([depth, mid] @ basis, (hi - lo) / 2 + 1))
    support = np.vstack([local["Curb"], local["Gutter"]])
    plan = sh.union_all(sh.polygons(local["Curb"][:, :, :2] @ basis.T))
    breaks = (support[:, :, :2] @ basis.T)[:, :, 1]
    seq = np.linspace(lo, hi, int(np.ceil((hi - lo) / 0.25)) + 1)
    s = np.unique(
        np.r_[
            seq, lo + 0.5, hi - 0.5, np.round(breaks[(breaks > lo) & (breaks < hi)], 3)
        ]
    )
    spans = np.stack(
        [np.c_[s * 0 + depth - 0.38, s], np.c_[s * 0 + depth + 0.3, s]], axis=1
    )
    limits = sh.bounds(sh.intersection(plan, sh.linestrings(spans)))
    if not np.allclose(limits[:, 2] - limits[:, 0], 0.18, atol=0.0001):
        raise ValueError("Check curb width " + key)
    d = limits[:, :1] + np.array([0.003, 0.1445, 0.1805, 0.473])
    grid = np.stack([d, np.broadcast_to(s[:, None], d.shape)], axis=2)
    xy = grid @ basis
    z = central._heights(support, xy.reshape(-1, 2)).reshape(d.shape)
    if not np.isfinite(z).all():
        raise ValueError("Check curb support " + key)
    fade = np.clip(np.minimum(s - lo, hi - s) / 0.5, 0, 1)
    slope = z[:, 1] + (0.036 / 0.3285) * (z[:, 3] - z[:, 1])
    z[:, 2] += np.maximum(0.0, slope - z[:, 2]) * fade
    p = np.dstack([xy, z + 0.003])
    origin = p.mean((0, 1))
    positions = ((p - origin) * [100, -100, 100]).reshape(-1, 3)
    tex = ((grid - grid[0, 0]) * [-1.0, 1.0] / 1.6).reshape(-1, 2)
    faces = []
    for a in range(len(positions) - 4):
        if a % 4 == 3:
            continue
        for indices in ([a, a + 1, a + 5], [a, a + 5, a + 4]):
            faces.append(
                (
                    positions[indices].tolist(),
                    tex[indices].tolist(),
                    [(1.0, 1.0, 1.0)] * 3,
                )
            )
    return ((origin - [0, 0, 10]) * [100, -100, 100]).tolist(), {kit.CONCRETE: faces}


def fittings(rows, shapes):
    """White perimeter wall, three small light enclosures and grey posts.

    Spring plan views show these silhouettes. Functions, sizes and modest
    panel details are interpretations. Anchor each group to the local grade.
    """
    ivory = (0.75, 0.71, 0.61)
    edge = (0.53, 0.49, 0.41)
    cap = (0.29, 0.28, 0.255)
    grey = (0.17, 0.18, 0.19)
    dark = (0.075, 0.08, 0.084)

    def begin(key, x, y):
        mesh = Surface("YD_" + key, "yard detail", NOTE)
        xy = [x, y] @ GRID
        mesh.origin = np.r_[xy, surface(xy)[0]]
        mesh.slots[low.PALETTE] = []
        return mesh

    def prism(mesh, points, low_z, high_z, color):
        xy = points @ GRID
        rings = [np.c_[xy, np.broadcast_to(z, len(points))] for z in (low_z, high_z)]
        p = ((np.concatenate(rings) - mesh.origin) * [100, -100, 100]).tolist()
        n = len(points)
        for i in range(n):
            j = (i + 1) % n
            low.solid(mesh.slots, p[i], p[j], p[n + j], color)
            low.solid(mesh.slots, p[i], p[n + j], p[n + i], color)
        for i in range(1, n - 1):
            low.solid(mesh.slots, p[n], p[n + i], p[n + i + 1], color)
            low.solid(mesh.slots, p[0], p[i + 1], p[i], color)

    def panel(mesh, x, y, w, d, z0, z1, color):
        prism(
            mesh,
            np.array([[x - w, y - d], [x + w, y - d], [x + w, y + d], [x - w, y + d]]),
            z0,
            z1,
            color,
        )

    x = 12.16
    wall = begin("E_Wall", x, -157.3)
    stations = np.linspace(-160.78, -154.18, 4)
    previous = surface([x, stations[0]] @ GRID)[0]
    for i, y in enumerate(stations):
        z = surface([x, y] @ GRID)[0]
        panel(wall, x, y, 0.171, 0.171, z - 0.065, z + 1.64, ivory)
        panel(wall, x, y, 0.196, 0.196, z + 1.639, z + 1.719, edge)
        if i:
            y0 = stations[i - 1]
            mid = (y0 + y) / 2
            dz = np.array([previous, previous, z, z])
            panel(wall, x, mid, 0.111, (y - y0) / 2 - 0.16, dz - 0.08, dz + 1.50, ivory)
            panel(
                wall, x, mid, 0.138, (y - y0) / 2 - 0.16, dz + 1.499, dz + 1.567, edge
            )
        previous = z
    wall.emit(rows, shapes)

    for i, x in enumerate((22.0, 29.5, 37.0)):
        y = -155.5
        body = begin("E_Enclosure" + str(i + 1), x, y)
        w = (1.65, 1.50, 1.78)[i]
        corners = [[x + a, y + b] @ GRID for a in (-1.9, 1.9) for b in (-1.26, 1.26)]
        z = max(surface(p)[0] for p in corners) + 0.065
        panel(body, x, y, 1.9, 1.26, z - 0.72, z, edge)
        panel(body, x, y, w, 0.99, z - 0.001, z + 0.14, dark)
        panel(body, x, y, w, 1.0, z + 0.139, z + 2.11, ivory)
        panel(body, x, y, w + 0.06, 1.055, z + 2.105, z + 2.21, cap)
        panel(body, x, y, w + 0.02, 1.015, z + 2.205, z + 2.25, edge)
        for s in (-1, 1):
            panel(
                body,
                x + s * (w - 0.1),
                y - 1.009,
                0.039,
                0.012,
                z + 0.14,
                z + 2.11,
                edge,
            )
            panel(
                body, x + s * 0.438, y - 1.018, 0.425, 0.023, z + 0.19, z + 2.05, edge
            )
            panel(
                body, x + s * 0.438, y - 1.047, 0.395, 0.012, z + 0.22, z + 2.02, ivory
            )
            panel(body, x + s * 0.085, y - 1.07, 0.015, 0.018, z + 0.94, z + 1.16, dark)
        body.emit(rows, shapes)

    group = begin("E_Posts", 91.55, -176.0)
    for y in (
        -163.9,
        -166.35,
        -168.8,
        -171.25,
        -181.15,
        -184.1,
        -187.05,
        -190.0,
        -192.95,
    ):
        x = 91.52
        z = surface([x, y] @ GRID)[0] + kit.LIFT
        angle = np.arange(12) * np.pi / 6
        ring = np.stack((np.cos(angle), np.sin(angle)), axis=1)
        for radius, a, b, color in (
            (0.104, -0.07, 0.089, dark),
            (0.084, 0.088, 0.87, grey),
            (0.085, 0.735, 0.768, edge),
            (0.09, 0.869, 0.914, cap),
        ):
            prism(group, [x, y] + ring * radius, z + a, z + b, color)
    group.emit(rows, shapes)
