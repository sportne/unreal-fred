"""Charles, Amelia, William, George and Princess Anne in the Blocks01 frame."""

import json
from functools import cache
from itertools import pairwise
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
    "FA": (0, 1),
    "FC": (-1, 0),
    "FW": (0, -1),
    "FP": (1, 0),
    "GG": (0, -1),
    "GC": (-1, 0),
    "GW": (0, 1),
    "GP": (1, 0),
}
DATA = json.loads((HERE / "street.json").read_bytes())
PARTS = kit.PARTS
VIEWS = {name[0]: name for name in DATA["views"]}


def frame(key, x, y):
    out = OUT[key[:2]] @ GRID
    return [x, y] @ GRID, np.array([-out[1], out[0]]), out


@cache
def walks():
    road = sh.union_all(footprints("Road"))
    plans = {
        key: sh.box(*bounds).difference(road)
        for key, (_, _, bounds) in DATA["walks"].items()
    }
    # Carry the house paths over the setback up to the recessed entrances.
    # Keep the three driveways separate from adjacent paving.
    plans["FA"] |= sh.box(-185, 110.2, -181.7, 111) | sh.box(-159.4, 106, -155.9, 111)
    plans["GG"] |= sh.box(-148, -109.6, -143.1, -105.5)
    for key in ("GW", "FA"):
        plans[key] -= plans[key + "_Drive"]
    plans["FA"] -= plans["FA_East"]
    plans["GP"] -= sh.box(-112.45, -83.5, -112, -80.5)
    return plans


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
        source = DATA["views"][VIEWS[key[1]]]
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
    # Retain the same bar width
    # and pitch as the four existing marked approaches on George.
    over = np.array([1.0, 0.0]) if axis in "GWA" else np.array([0.0, 1.0])
    along = np.array([-over[1], over[0]])
    return sh.MultiPolygon(
        [
            kit.rect([x, y] + i * 0.85 * along, over, along, 1.10, -0.20, 0.20)
            for i in np.arange(count) - (count - 1) / 2
        ]
    )


def road(key, bounds, lo, hi, entrances=()):
    """Follow both road widths on either side of the x=-161 m join."""
    area = sh.box(*bounds)
    faces = footprints("Road")
    plan = sh.union_all(faces[sh.intersects(faces, area)], grid_size=0.002)
    plan = plan.buffer(0.003, join_style="mitre").buffer(-0.003, join_style="mitre")
    plan = sh.union_all([sh.Polygon(p.exterior) for p in sh.get_parts(plan)])
    start, end = bounds[1], bounds[3]
    cap = sh.box(lo, start, hi, end) - plan.buffer(-0.19, join_style="mitre")
    mesh = Surface(
        "Street_" + key + "_Road", "road surface", DATA["views"][VIEWS[key[1]]]
    )
    mesh.lay(area - cap, ["Road"], kit.ASPHALT)
    middle = plan.buffer(-0.04, join_style="mitre")
    inner = plan.buffer(-0.15, join_style="mitre")

    def bevel(uv):
        depth = sh.distance(sh.points(uv), plan.boundary)
        x = uv[:, :, 0]
        ramps = [depth / 0.04, (0.19 - depth) / 0.04, (x - lo) / 0.5, (hi - x) / 0.5]
        for left, right in entrances:
            # The drive opens through the south walk only.
            ramps.append(
                np.where(uv[:, :, 1] < 0, np.maximum(left - x, x - right) / 0.5, 1)
            )
        return 0.021 * np.clip(np.minimum.reduce(ramps), 0, 1)

    stations = [lo, lo + 0.5, hi - 0.5, hi]
    for left, right in entrances:
        stations.extend([left - 0.5, left, right, right + 0.5])
    stations.sort()
    for part in (cap - middle, cap & (middle - inner), cap & inner):
        for a, b in pairwise(stations):
            mesh.lay(part & sh.box(a, start, b, end), ["Road"], kit.CURB, relief=bevel)
    return mesh


def return_face(road):
    """Wrap the exposed William overlay down to the retained Charles asphalt."""
    edge = Surface("Street_FW_Lip", "asphalt return", DATA["views"]["William"])
    edge.origin = road.origin
    tris = np.asarray([v for v, _, _ in road.slots[kit.ASPHALT]], dtype="<f4")
    paths = np.stack([tris, np.roll(tris, -1, axis=1)], axis=2).reshape(-1, 2, 3)
    uv = ((paths[:, :, :2] + road.origin[:2]) / [100, -100]) @ GRID.T
    # Only the western boundary faces the observer across Charles. Discard
    # interior edges shared by two triangles, including the C1 slivers.
    candidates = paths[uv[:, :, 0].max(axis=1) < -200.61]
    keys = np.sort(candidates, axis=1)
    _, idx, counts = np.unique(keys, axis=0, return_inverse=True, return_counts=True)
    slot = edge.slots[kit.ASPHALT] = []
    for a, b in candidates[counts[idx] == 1]:
        shift = np.array([0, 0, 1.8])
        pts = np.array([a - shift, b - shift, b, a])
        length = np.linalg.norm(a - b) / 400
        tex = np.array([[0, 0], [length, 0], [length, 0.0045], [0, 0.0045]])
        for f in ([0, 1, 2], [0, 2, 3]):
            slot.append((pts[f].tolist(), tex[f].tolist(), [(1.0, 1.0, 1.0)] * 3))
    return edge


@cache
def _build():
    rows, meshes = list(fixtures()), {}
    for key, plan in walks().items():
        source, finish, _ = DATA["walks"][key]
        mesh = Surface(
            "Street_" + key + "_Walk", finish + " walk", DATA["views"][source]
        )
        material = kit.BRICK if finish == "brick" else kit.CONCRETE
        mesh.lay(plan, WALK, material, turn=key[1] in "CP")
        mesh.emit(rows, meshes)

    william = road("FW", (-201, -6, -111.6, 6.5), -189.3, -112.1, [(-134, -128)])
    william.emit(rows, meshes)
    return_face(william).emit(rows, meshes)
    # Continue the crossing landings to the existing west walk and brick.
    landings = Surface("Street_FW_Landings", "concrete walk", DATA["views"]["William"])
    landings.lay(
        sh.box(-211.8, 5.55, -205.6, 10.27) | sh.box(-211.8, -9.9, -205.6, -4.53),
        ["ground"],
        kit.CONCRETE,
    )
    landings.emit(rows, meshes)
    road("GG", (-201, -127.5, -111.6, -114.9), -191.5, -112.1).emit(rows, meshes)
    for site, items in DATA["crossings"].items():
        mesh = Surface("Street_FG_" + site + "_Bars", "crossing", DATA["views"][site])
        mesh.lay(
            sh.union_all([ladder(*item) for item in items]),
            ["Road", "Asphalt"],
            kit.STRIPE,
            lift=0.014,
        )
        mesh.emit(rows, meshes)
    lines = Surface(
        "Street_FG_Lanes",
        "lane paint",
        DATA["views"]["William"] + " " + DATA["views"]["Charles"],
    )
    lines.lay(lane_marks(), ["Road", "Asphalt"], kit.STRIPE, lift=0.014)
    lines.emit(rows, meshes)
    return rows, meshes


def placements():
    return _build()[0]


def geometry():
    return _build()[1]


def lane_marks():
    # Continue the Market Square divider pitch and the two widths of
    # William. Leave the hotel entrance and the parking-court drive clear.
    bars = [sh.box(x, 0.19, x + 3.05, 0.31) for x in np.arange(-186.5, -119, 12.10)]
    for start, count, y, direction in (
        (-186.35, 3, 3.34, 1),
        (-158.9, 6, 3.97, 1),
        (-185.92, 3, -2.58, -1),
        (-157.61, 3, -3.65, -1),
        (-125.21, 1, -3.65, -1),
    ):
        for x in start + np.arange(count + 1) * 6.73:
            bars.extend(
                (
                    sh.box(x - 0.9, y - 0.05, x + 0.9, y + 0.05),
                    sh.box(x - 0.05, y, x + 0.05, y + direction * 0.87),
                )
            )
    bars.extend(
        (
            sh.box(-114.21, -5.05, -113.67, 4.9),
            sh.box(-205.32, -112.5, -200.96, -112.04),
        )
    )
    return sh.union_all(bars)
