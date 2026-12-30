"""Street furniture for the H–JS comparisons, in the Blocks01 survey grid.

furnish.json lists estimates, not surveyed fixtures. Stops are named centers
in metres, then the bearing *into* the free walking lane (degrees CCW from
grid X). Lighting entries select whole street faces or individual districts.
Use test_furnish.py after changing the paving, entrances, or planting.
"""

import json
from math import atan2, degrees, dist

from . import street
from .public import GRID, HERE, actor, kit, np

PLAN = json.loads((HERE / "furnish.json").read_bytes())
LIGHTS = {key: style for style, keys in PLAN["lights"].items() for key in keys}
CROWDING = set(PLAN["omit"])
RETAIN = set(PLAN["retain"])
POLES = set(PLAN["pole_arms"])
IRON = "/Game/MarketSquare/StreetLife/SM_MSI_"
ROAD = "/Game/Streetscape/SM_Fred_"
RADIUS = {"bin": 0.32, "bench": 1.0, "rack": 1.0, "hydrant": 0.26}


def _point(xy, grade):
    return np.r_[xy, grade - 10] * [100, -100, 100]


def _yaw(axis):
    return degrees(atan2(-axis[1], axis[0]))


def _arm(name, host, out, height, socket, note):
    # The local -Y axis of RoadwayArm becomes Unreal +Y. The mounting
    # plate sits on the near face of the taper, not on the pole axis.
    arm = actor(
        name + "_Arm",
        "fitting",
        ROAD + "RoadwayArm",
        host["xyz_cm"] + np.r_[socket * out, height] * [100, -100, 100],
        note,
        _yaw(np.array([-out[1], out[0]])),
    )
    return arm | {"host": host["id"], "radius_m": 2.25}


def _light(code, roads, row, style, key, uv, old, drop):
    """Keep the reviewed position and project the arm out over the curb."""
    xy, along, out = roads.frame(key, *uv)
    shoe = row["id"] + "_Shoe"
    # Both scaled bases fit the checked 292 mm lantern seat. The timber
    # post embeds directly in the walk. A taper on steel keeps its shoe.
    width = 0.85
    if style == "timber":
        mesh = "TimberPole"
        scale, height = 0.78, 7.60
        socket = 0.165 - 0.006 * height / scale
        pos = _point(xy, roads.ground.surface(xy)[0] + kit.LIFT)
        if shoe in old:
            drop.add(shoe)
    else:
        mesh = "RoadwayPost"
        scale, height, socket = 1, 7.05, 0.052
        pos = np.array(row["xyz_cm"])
    note = row["evidence"] + " Proposed street light, estimated support and position."
    name = f"Furniture_{code}_{key}"
    post = actor(name, "lamp", ROAD + mesh, pos, note, _yaw(along))
    post.update(scale=[width, width, scale], radius_m=0.16)
    return post, _arm(name, post, out, height, width * socket, note)


def _rack(roads, xy, along):
    """The wave rack pivots at one end. Put its higher collar uphill."""
    heights = [roads.ground.surface(xy + a * along)[0] for a in (-0.434, 0.434)]
    if heights[0] < heights[1]:
        along = -along
        heights.reverse()
    # The ferrules straddle grade at +29.4 and +4.6 mm in the kit.
    if abs(heights[0] - heights[1] - 0.0248) > 0.031:
        raise ValueError("Rack slope exceeds collar depth")
    return xy - along * 0.445, np.mean(heights) - 0.017, _yaw(along) + 90


def _stop(code, roads, spec):
    key, kind, x, y, bearing = spec
    angle = np.deg2rad(bearing)
    xy = [x, y] @ GRID
    into = [np.cos(angle), np.sin(angle)] @ GRID
    along = np.array([into[1], -into[0]])
    if kind == "hydrant":
        # Use the lowest sample of a square covering the 300 mm round foot.
        factor = 0.15 / street.PARTS["lamp"][1]
        grade, shoe = roads.seat(key, "lamp", xy, along * factor, -into * factor)
        if shoe:
            raise ValueError("Steep hydrant site " + key)
        mesh, angle = ROAD + "Hydrant", _yaw(along)
    else:
        mesh = IRON + street.PARTS[kind][0]
        if kind == "rack":
            xy, grade, angle = _rack(roads, xy, along)
        else:
            grade, _ = roads.seat(key, kind, xy, along, -into)
            angle = _yaw(into)
    note = roads.data["source"] + " Proposed " + kind + " at " + key + ", estimated."
    return actor(
        f"Furniture_{code}_{key}", kind, mesh, _point(xy, grade + kit.LIFT), note, angle
    ) | {"radius_m": RADIUS[kind]}


def apply(code: str, site, plants, rows: list[dict]):
    """Return additions, new shapes and removals without altering the first pass."""
    roads = street.SITE if code == "H" else site.STREET
    old = {row["id"]: row for row in rows}
    kept, added, drop = {}, [], set()
    for key, role, x, y in roads.data["fixtures"]:
        name = "Street_" + key
        if role == "pole" and key in POLES:
            host = old[name]
            if host["mesh"] != ROAD + "TimberPole" or host["scale"] != [1, 1, 1]:
                raise ValueError("Recheck timber bracket at " + key)
            out = roads.frame(key, x, y)[2]
            note = host["evidence"] + " Proposed light on an existing preview pole."
            height = 9.2
            socket = 0.165 - 0.006 * height
            added.append(_arm(f"Furniture_{code}_{key}", host, out, height, socket, note))
        # Keep selected original lights at corners, courts and long walls
        # without changing the spacing decision for the rest of each face.
        if role != "lamp" or key in RETAIN:
            continue
        face = key.partition("_")[0]
        # K's KA is a face, while two-letter codes like IA can be both a
        # face in the original core and a separate block on the south end.
        style = LIGHTS.get(face) if len(face) >= 3 else None
        style = style or LIGHTS.get(code)
        gap = PLAN["spacing"].get(style, 0)
        uv = (x, y)
        if key in CROWDING or any(dist(uv, p) < gap for p in kept.get(face, ())):
            drop.add(name)
            if name + "_Shoe" in old:
                drop.add(name + "_Shoe")
            continue
        kept.setdefault(face, []).append(uv)
        if style in {"timber", "steel"}:
            drop.add(name)
            added.extend(_light(code, roads, old[name], style, key, uv, old, drop))
    for spec in PLAN["stops"].get(code, ()):
        added.append(_stop(code, roads, spec))
    return added, {}, drop
