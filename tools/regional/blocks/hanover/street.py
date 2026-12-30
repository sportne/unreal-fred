"""Hanover and George street finishes and fixtures, in Blocks01 coordinates."""

import json
from functools import cache
from math import atan2, degrees

from .public import (
    GRID,
    HERE,
    WALK,
    Surface,
    actor,
    central,
    footprints,
    kit,
    np,
    patch,
    sh,
    surface,
)

OUT = {
    "DG": (0, 1),
    "DC": (1, 0),
    "DH": (0, -1),
    "DP": (-1, 0),
    "EG": (0, 1),
    "EC": (-1, 0),
    "EH": (0, -1),
    "ES": (1, 0),
}
VIEWS = {"C": "Caroline", "G": "George", "H": "Hanover", "P": "Princess", "S": "Sophia"}
DATA = json.loads((HERE / "street.json").read_bytes())
PARTS = kit.PARTS


def frame(key, x, y):
    out = OUT[key[:2]] @ GRID
    return [x, y] @ GRID, np.array([-out[1], out[0]]), out


@cache
def walks():
    # C1 overlaps a millimeter of the regional road at Caroline. Give the
    # bevel priority so the resurfaced walk does not flicker through its lip.
    road = sh.union_all(footprints("Road"))
    return {
        key: sh.box(*bounds).difference(road)
        for key, (_, _, bounds) in DATA["walks"].items()
    }


def seat(key, kind, xy, along, out):
    """Measure the entire base on the actual surface, including crossfall."""
    z, label = surface(xy)
    if label not in WALK:
        raise ValueError(f"{key} stands on {label}")
    radius = PARTS[kind][1]
    foot = kit.rect(xy, along, out, radius, -radius, radius)
    tri = dict(patch(xy, radius * 1.5))[label]
    cuts = sh.intersection(sh.polygons(tri[:, :, :2]), foot)
    if foot.difference(sh.union_all(cuts)).area > 1e-7:
        raise ValueError("Incomplete seat " + key)
    points = xy + (sh.get_coordinates(cuts) - xy) * 0.999995
    heights = central._heights(tri, points)
    if not np.isfinite(heights).all():
        raise ValueError("Missing pedestal grade " + key)
    if kind == "lamp" and np.ptp(heights) > 0.030:
        # A PlazaShoe has a sloping base with a horizontal circular top.
        # Scale it to cover the 292 mm casting, then align its uphill side.
        grade = np.linalg.lstsq(points - xy, heights - z, rcond=None)[0]
        size = 1.22
        scale = size * np.linalg.norm(grade) / np.hypot(-0.052037, 0.166537)
        yaw = degrees(atan2(0.166537, -0.052037) - atan2(grade[1], grade[0]))
        return z, (yaw, [size, size, scale])
    if kind in ("pole", "bin", "signal"):
        if max(abs(heights - z)) > 0.031:
            raise ValueError("Skirt depth " + key)
        return z, None
    return min(heights) - 0.0005, None


def fixtures():
    for key, kind, x, y in DATA["fixtures"]:
        xy, along, out = frame(key, x, y)
        z, shoe = seat(key, kind, xy, along, out)
        z += kit.LIFT
        source = DATA["views"][VIEWS[key[1]]] + " Position and type estimated."
        name = "Street_" + key
        path = (
            "/Game/MarketSquare/StreetLife/SM_MSI_"
            if kind == "bin"
            else "/Game/Streetscape/SM_Fred_"
        )
        if shoe:
            angle, scale = shoe
            base = actor(
                name + "_Shoe",
                "shoe",
                path + "PlazaShoe",
                np.r_[xy, z - 10] * [100, -100, 100],
                source,
                angle,
            )
            base["scale"] = scale
            yield base
            z += 0.040 * scale[2]
        part = actor(
            name,
            kind,
            path + PARTS[kind][0],
            np.r_[xy, z - 10] * [100, -100, 100],
            source,
            degrees(atan2(-along[1], along[0])),
        )
        yield part
        yield from kit.mounts(part, xy, z, along, out)


def ladder(axis, x, y, count):
    # The narrow Hanover carriageway takes ten bars. Retain the same bars
    # and pitch as the four existing marked approaches on George.
    over = np.array([1.0, 0.0]) if axis in "GH" else np.array([0.0, 1.0])
    along = np.array([-over[1], over[0]])
    return sh.MultiPolygon(
        [
            kit.rect([x, y] + i * 0.85 * along, over, along, 1.10, -0.20, 0.20)
            for i in np.arange(count) - (count - 1) / 2
        ]
    )


def lane_marks():
    lines = []
    # Caroline, two northbound lanes. Leave the unloading zone unparked.
    for s in np.arange(-225.2, -138, 12.1):
        lines.append(sh.box(-0.06, s, 0.06, s + 3.05))
    for x, direction, centers in [
        (
            -3.14,
            -1,
            [
                -220,
                -213.25,
                -206.5,
                -199.75,
                -193,
                -177,
                -170.25,
                -163.5,
                -156.75,
                -150,
            ],
        ),
        (
            3.17,
            1,
            [
                -224,
                -217.2,
                -210.4,
                -203.6,
                -196.8,
                -190,
                -183.2,
                -176.4,
                -169.6,
                -151.2,
                -144.4,
            ],
        ),
    ]:
        for y in centers:
            a, b = sorted((x, x + direction * 0.88))
            lines.extend(
                [
                    sh.box(a, y - 0.05, b, y + 0.05),
                    sh.box(x - 0.05, y - 0.88, x + 0.05, y + 0.88),
                ]
            )
    for y in np.arange(-164.5, -156.0, 1.15):
        lines.append(
            sh.LineString([(3.18, y), (4.99, y + 1.35)]).buffer(0.05, cap_style="flat")
        )
    lines.append(sh.box(3.12, -164.52, 3.22, -155.0))
    return sh.union_all(lines)


def road(key, x0, x1, lo, hi):
    """Overlay only regional Road faces. Match the Blocks01 two-sided bevel."""
    area = sh.box(x0, -243.0, x1, -131.99)
    faces = footprints("Road")
    plan = sh.union_all(faces[sh.intersects(faces, area)], grid_size=0.002)
    plan = plan.buffer(0.003, join_style="mitre").buffer(-0.003, join_style="mitre")
    plan = sh.union_all([sh.Polygon(p.exterior) for p in sh.get_parts(plan)])
    clip = sh.box(x0, lo, x1, hi)
    cap = clip.difference(plan.buffer(-0.19, join_style="mitre"))
    base = area.difference(cap)
    if key == "DC":
        base = base.difference(lane_marks())
    street = Surface(
        "Street_" + key + "_Road",
        "road surface",
        DATA["views"][VIEWS[key[1]]] + " Curb inferred.",
    )
    street.lay(base, ["Road"], kit.ASPHALT)
    middle = plan.buffer(-0.04, join_style="mitre")
    inner = plan.buffer(-0.15, join_style="mitre")

    def bevel(uv):
        depth = sh.distance(sh.points(uv), plan.boundary)
        y = uv[:, :, 1]
        return 0.021 * np.clip(
            np.minimum.reduce(
                [depth / 0.04, (0.19 - depth) / 0.04, (y - lo) / 0.5, (hi - y) / 0.5]
            ),
            0,
            1,
        )

    for part in (
        cap.difference(middle),
        cap.intersection(middle.difference(inner)),
        cap.intersection(inner),
    ):
        for a, b in ((lo, lo + 0.5), (lo + 0.5, hi - 0.5), (hi - 0.5, hi)):
            street.lay(
                part.intersection(sh.box(x0, a, x1, b)),
                ["Road"],
                kit.CURB,
                relief=bevel,
            )
    if key == "DC":
        street.lay(lane_marks(), ["Road"], kit.STRIPE)
    return street


# The original 3M4 walk ends against C1 at the upper service lane. The
# endpoints coincide in plan to within a millimetre but differ by up to
# 48 mm in height. Fit a narrow concrete return between both actual edges.
RETURN = sh.box(-90.20, -132.006, -50.57, -131.994)


def asphalt_lip(road):
    """Close the exposed 8 mm edge where the two Hanover pavements meet."""
    lip = Surface(
        "Street_DC_Lip",
        "asphalt return",
        DATA["views"]["Hanover"] + " Carry the finish over the exposed seam.",
    )
    lip.origin = road.origin
    triangles = np.array([v for v, _, _ in road.slots[kit.ASPHALT]])
    edges = np.stack([triangles, np.roll(triangles, -1, axis=1)], axis=2).reshape(
        -1, 2, 3
    )
    frame = (edges[:, :, :2] / [100, -100] + road.origin[:2]) @ GRID.T
    select = frame[:, :, 1].max(axis=1) < -238.0
    candidates = edges[select]
    # Drop every shared edge. The remaining outside faces point away from
    # the overlay and run slightly into the retained road for a closed join.
    key = np.sort(np.round(candidates, 3), axis=1)
    _, inverse, counts = np.unique(key, axis=0, return_counts=True, return_inverse=True)
    slot = lip.slots[kit.ASPHALT] = []
    for a, b in candidates[counts[inverse] == 1]:
        bottom = np.array([0.0, 0.0, 1.8])
        coords = np.array([a - bottom, b - bottom, b, a])
        width = np.linalg.norm(a - b) / 400
        uv = np.array([[0.0, 0.0], [width, 0.0], [width, 0.0045], [0.0, 0.0045]])
        for face in ([0, 1, 2], [0, 2, 3]):
            slot.append(
                (coords[face].tolist(), uv[face].tolist(), [(1.0, 1.0, 1.0)] * 3)
            )
    return lip


def threshold():
    lo, south, hi, north = RETURN.bounds
    edges = []
    stations = [lo, hi]
    for y, label in ((south, "ground"), (north, "SiteGround")):
        line = sh.LineString([(lo, y), (hi, y)])
        faces = footprints(label)
        cuts = sh.intersection(faces[sh.intersects(faces, line)], line)
        stations.extend(sh.get_coordinates(cuts)[:, 0])
    x = np.unique(np.round(stations, 5))
    for y, label in ((south, "ground"), (north, "SiteGround")):
        xy = np.c_[x, x * 0 + y] @ GRID
        height = central._heights(central.layers()[label], xy)
        if not np.isfinite(height).all():
            raise ValueError("Missing driveway edge")
        edges.append(np.c_[xy, height + kit.LIFT])
    top = np.stack(edges, axis=1)
    mesh = Surface(
        "Street_DG_Threshold",
        "threshold return",
        DATA["views"]["George"] + " Fitted to the two installed walk edges.",
    )
    mesh.origin = top.mean((0, 1))
    p = ((top - mesh.origin) * [100, -100, 100]).reshape(-1, 3)
    slots = mesh.slots[kit.CONCRETE] = []
    uv = (top[:, :, :2] @ GRID.T * [-1.0, 1.0] / 1.6).reshape(-1, 2)
    for i in range(0, len(p) - 2, 2):
        for face in ([i, i + 2, i + 3], [i, i + 3, i + 1]):
            tex = uv[face]
            slots.append(
                (
                    p[face].tolist(),
                    (tex - np.rint(tex.mean(0))).tolist(),
                    [(1.0, 1.0, 1.0)] * 3,
                )
            )
    return mesh


@cache
def _build():
    rows, meshes = list(fixtures()), {}
    for key, plan in walks().items():
        source, finish, _ = DATA["walks"][key]
        mesh = Surface(
            "Street_" + key + "_Walk",
            finish + " walk",
            DATA["views"][source] + " Boundaries estimated.",
        )
        material = kit.BRICK if finish == "brick" else kit.CONCRETE
        if key == "DG_Upper":
            plan = plan.difference(RETURN)
        mesh.lay(plan, WALK, material, turn=key[1] in "CPS")
        mesh.emit(rows, meshes)
    threshold().emit(rows, meshes)

    caroline = road("DC", -5.7, 5.85, -231.5, -133.0)
    caroline.emit(rows, meshes)
    asphalt_lip(caroline).emit(rows, meshes)
    road("DP", -106.4, -94.1, -231.5, -133.0).emit(rows, meshes)
    for site, items in DATA["crossings"].items():
        # Six approaches have older asphalt. The east leg at George and the
        # north legs of Hanover have Blocks01 or new road overlays.
        mesh = Surface(
            "Street_" + site + "_Bars",
            "crossing",
            DATA["views"][site] + " Zebra pitch and number inferred.",
        )
        for item in items:
            mesh.lay(ladder(*item), ["Road", "Asphalt"], kit.STRIPE, lift=0.014)
        mesh.emit(rows, meshes)
    return rows, meshes


def placements():
    return _build()[0]


def geometry():
    return _build()[1]
