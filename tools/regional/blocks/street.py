"""Authored street fixtures. Use desktop Python for the geometry checks."""

import json
from functools import cache
from math import atan2, degrees
from pathlib import Path

if __package__:
    from .street_ground import _heights, layers, np, patch
else:
    from street_ground import _heights, layers, np, patch

import itertools

from automatic.survey import sh

LAYOUT = Path(__file__).with_suffix(".json")
WALK = {"SiteSidewalk", "SiteSlab", "ground"}
WALK_TOPS = WALK | {"SiteGround"}
BRICK = "/Game/MarketSquare/Detail/M_MS_Brick"
CONCRETE = "/Game/MarketSquare/Greybox/MI_sidewalk"
STRIPE = "/Game/MarketSquare/Streets/3M2/MI_3M_Stripe"
ASPHALT = "/Game/MarketSquare/Streets/MI_3M_Asphalt"
CURB = "/Game/MarketSquare/Streets/MI_3M_Curb"
LIFT = 0.008
# Local x toward Sophia, y toward Amelia. Outward from the block toward
# traffic. Asset -Y in Blender becomes +Y in UE.
GRID = np.array([[2, 1], [-1, 2]]) / np.sqrt(5)
OUT = {
    "AW": (0, -1),
    "AP": (-1, 0),
    "AA": (0, 1),
    "AC": (1, 0),
    "BW": (0, -1),
    "BS": (1, 0),
    "BA": (0, 1),
    "BC": (-1, 0),
    "CW": (0, 1),
    "CS": (1, 0),
    "CG": (0, -1),
    "CC": (-1, 0),
}

# Asset, half-width of conservative foot square, lateral reservation.
# Lantern base is 292 mm square. Timber and basket have buried skirts.
PARTS = {
    "lamp": ("CurbLantern", 0.146, 0.16),
    "pole": ("TimberPole", 0.17, 0.17),
    "bin": ("FlutedWastebasket", 0.225, 0.305),
    "rack": ("LoopRack", 0.05, 0.5),
    "sign": ("SignPost", 0.033, 0.06),
    "signal": ("SignalMast", 0.31, 0.31),
}


def layout():
    return json.loads(LAYOUT.read_bytes())


def frame(row):
    xy = row["xy"] @ GRID
    out = OUT[row["id"][:2]] @ GRID
    along = np.array([-out[1], out[0]])
    return xy, along, out


def rect(xy, along, out, half, near, far):
    return sh.Polygon(
        [
            xy + i * along + j * out
            for i, j in [(-half, near), (half, near), (half, far), (-half, far)]
        ]
    )


def seat(row):
    """Use the lowest point on the projected foot to hide uphill cut-in."""
    xy, along, out = frame(row)
    kind = row["role"]
    _, half, _ = PARTS[kind]
    footprint = rect(xy, along, out, half, -half, half)
    for label, tri in patch(xy, half * 1.5):
        if label not in WALK:
            continue
        cuts = sh.intersection(sh.polygons(tri[:, :, :2]), footprint)
        if footprint.difference(sh.union_all(cuts)).area > 1e-7:
            continue
        # Vertices of clipped triangles include interior changes in grade.
        # Move rounding-sensitive boundary probes a micron inwards.
        points = sh.get_coordinates(cuts)
        heights = _heights(tri, xy + (points - xy) * 0.999995)
        center = _heights(tri, [xy])[0]
        if not np.isfinite(heights).all() or not np.isfinite(center):
            raise ValueError("Missing footing grade " + row["id"])
        if kind in ("pole", "bin", "rack", "signal") or row.get("shoe"):
            if max(abs(heights - center)) > 0.03:
                raise ValueError("Check buried foot " + row["id"])
            return center, label
        if np.ptp(heights) > 0.032:
            raise ValueError("Check pedestal slope " + row["id"])
        return min(heights) - 0.0005, label
    raise ValueError("Foot outside walk " + row["id"])


def _paving(key, finish, bounds):
    """Clip to each surveyed ground face. Leave curbs, drains and ramps alone."""
    area = sh.box(*bounds)
    if key[1] in "CPS":
        uv_basis = np.array([[0, 1], [1, 0]])
    else:
        uv_basis = np.array([[-1, 0], [0, 1]])
    # 3M4 has narrow strips of SiteGround adjoining the opposite frontages.
    labels = (
        ("SiteSlab",)
        if key in ("AA_Garden", "CS_Return")
        else ("SiteSidewalk", "SiteGround", "ground")
    )
    material = BRICK if finish == "brick" else CONCRETE
    return _overlay(
        area, labels, material, uv_basis / (2.4 if finish == "brick" else 1.6)
    )


def _bars(key, x, y):
    """Estimated ladder bars at the observed Amelia junctions."""
    over_amelia = key[1] == "A"
    along = np.array([1.0, 0.0]) if over_amelia else np.array([0.0, 1.0])
    across = np.array([-along[1], along[0]])
    bars = [
        rect(
            np.array([x, y]) + (i - 5.5) * 0.85 * across, along, across, 1.10, -0.2, 0.2
        )
        for i in range(12)
    ]
    return sh.MultiPolygon(bars)


def _crossing(key, x, y):
    return _overlay(
        _bars(key, x, y),
        ["Asphalt" if key[1] == "A" else "Road"],
        STRIPE,
        np.diag([-1.0, 1.0]) / 1.5,
    )


def _road(key, bounds, end, crossings):
    """Dress only old Road faces. Existing asphalt and 3M4 paint stay visible."""
    area = sh.box(*bounds)
    axis = 1 if key in ("AP", "AC") else 0
    start = 10.01 if key == "CG" else 11.01
    clip = (
        sh.box(bounds[0], start, bounds[2], end)
        if axis
        else sh.box(start, bounds[1], end, bounds[3])
    )
    # Identify curb lines on a millimetre grid to ignore narrow slivers at
    # original/C1 joins. Cut every actual face in unrounded coordinates.
    road = sh.polygons(layers()["Road"][:, :, :2] @ GRID.T)
    plan = sh.union_all(road[sh.intersects(road, area)], grid_size=0.002)
    plan = plan.buffer(0.003, join_style="mitre").buffer(-0.003, join_style="mitre")
    # Remove residual hairline holes before deriving the curb band.
    plan = sh.union_all([sh.Polygon(p.exterior) for p in sh.get_parts(plan)])
    cap = clip.difference(plan.buffer(-0.19, join_style="mitre"))
    color = area.difference(cap)
    if key in crossings:
        color = color.difference(_bars(key, *crossings[key][1:]))
    origin, parts = _overlay(color, ["Road"], ASPHALT, np.diag([-1.0, 1.0]) / 4)

    # Low beveled visual curb. Return to the walking plane on both edges
    # and leave the crossing approaches level. No change to collision.
    inner = plan.buffer(-0.04, join_style="mitre")
    outer = plan.buffer(-0.15, join_style="mitre")
    spans = (
        cap.difference(inner),
        cap.intersection(inner.difference(outer)),
        cap.intersection(outer),
    )

    def relief(uv):
        depth = sh.distance(sh.points(uv), plan.boundary)
        station = uv[:, :, axis]
        return 0.021 * np.clip(
            np.minimum.reduce(
                [
                    depth / 0.04,
                    (0.19 - depth) / 0.04,
                    (station - start) / 0.5,
                    (end - station) / 0.5,
                ]
            ),
            0,
            1,
        )

    parts[CURB] = []
    stops = (start, start + 0.5, end - 0.5, end)
    for span in spans:
        for lo, hi in itertools.pairwise(stops):
            segment = (
                sh.box(bounds[0], lo, bounds[2], hi)
                if axis
                else sh.box(lo, bounds[1], hi, bounds[3])
            )
            _, strip = _overlay(
                span.intersection(segment),
                ["Road"],
                CURB,
                np.diag([-1.0, 1.0]) / 1.5,
                origin,
                relief,
            )
            parts[CURB].extend(strip[CURB])
    return origin, parts


def _apron(lo, hi):
    """A short Sophia curb bevel inside the existing concrete profile."""
    nearby = dict(patch([94.0, (lo + hi) / 2] @ GRID, (hi - lo) / 2 + 1))
    curb, gutter = nearby["Curb"], nearby["Gutter"]
    # Sample the retained curb line at grade breaks, plus the end tapers.
    # The crest is 145 mm from the rear edge, the gutter 180 to 480 mm.
    shape = sh.union_all(sh.polygons(curb[:, :, :2] @ GRID.T))
    breaks = (np.vstack([curb, gutter])[:, :, :2] @ GRID.T)[:, :, 1]
    keys = np.linspace(lo, hi, int(np.ceil((hi - lo) / 0.25)) + 1)
    y = np.unique(
        np.r_[
            keys, lo + 0.5, hi - 0.5, np.round(breaks[(breaks > lo) & (breaks < hi)], 3)
        ]
    )
    spans = np.stack([np.c_[y * 0 + 93.5, y], np.c_[y * 0 + 94.1, y]], axis=1)
    runs = sh.bounds(sh.intersection(shape, sh.linestrings(spans)))
    if not np.allclose(runs[:, 2] - runs[:, 0], 0.18, atol=0.0001):
        raise ValueError(f"Check curb section {lo}")
    x = runs[:, :1] + np.array([0.003, 0.1445, 0.1805, 0.473])
    uv = np.stack([x, np.broadcast_to(y[:, None], x.shape)], axis=2)
    xy = uv @ GRID
    z = _heights(np.vstack([curb, gutter]), xy.reshape(-1, 2)).reshape(x.shape)
    if not np.isfinite(z).all():
        raise ValueError(f"Missing apron support {lo}")
    # At each end blend back into the vertical face. Match existing low
    # sections, including the start of the southern lot entrance.
    slope = z[:, 1] + (0.1805 - 0.1445) / (0.473 - 0.1445) * (z[:, 3] - z[:, 1])
    fade = np.clip(np.minimum(y - lo, hi - y) / 0.5, 0, 1)
    z[:, 2] += np.maximum(0.0, slope - z[:, 2]) * fade
    z += 0.003
    xyz = np.dstack([xy, z])
    origin = xyz.mean((0, 1))
    positions = ((xyz - origin) * [100, -100, 100]).reshape(-1, 3)
    tex = ((uv - uv[0, 0]) * [-1.0, 1.0] / 1.6).reshape(-1, 2)
    faces = []
    for i in range(len(y) - 1):
        for j in range(3):
            a = i * 4 + j
            for idx in ([a, a + 1, a + 5], [a, a + 5, a + 4]):
                faces.append(
                    (positions[idx].tolist(), tex[idx].tolist(), [(1.0, 1.0, 1.0)] * 3)
                )
    return ((origin - [0, 0, 10]) * [100, -100, 100]).tolist(), {CONCRETE: faces}


def _overlay(area, labels, material, projection, anchor=None, relief=None):
    bounds = area.bounds
    center = np.array(area.centroid.coords[0]) @ GRID
    faces = []
    origin = (
        None if anchor is None else np.asarray(anchor) / [100, -100, 100] + [0, 0, 10]
    )
    for label in labels:
        world = layers()[label]
        local = world[:, :, :2] @ GRID.T
        selected = ((local.min(1) <= bounds[2:]) & (local.max(1) >= bounds[:2])).all(1)
        tri = local[selected]
        cuts = sh.intersection(sh.polygons(tri), area)
        if label in ("SiteSidewalk", "SiteGround"):
            # C1 and 3M4 have independently rounded boundary vertices at the
            # street ends. Give the authored walk priority over regional grade.
            area = area.difference(sh.union_all(cuts))
        # Carry the parent triangle index through triangulation. Heights on
        # boundaries do not depend on a second hit test at a shared edge.
        pieces, index = sh.get_parts(
            sh.constrained_delaunay_triangles(cuts), return_index=True
        )
        keep = sh.area(pieces) > 1e-6
        pieces, index = pieces[keep], index[keep]
        if not len(pieces):
            continue
        uv = sh.get_coordinates(sh.orient_polygons(pieces)).reshape(-1, 4, 2)[:, :3]
        xy = uv @ GRID
        parents = world[selected][index]
        a = parents[:, 0:1]
        normals = np.cross(parents[:, 1] - parents[:, 0], parents[:, 2] - parents[:, 0])
        dz = ((xy - a[:, :, :2]) * normals[:, None, :2]).sum(2) / normals[:, 2:3]
        xyz = np.concatenate([xy, (a[:, :, 2] - dz + LIFT)[:, :, None]], axis=2)
        if relief is not None:
            xyz[:, :, 2] += relief(uv)
        if origin is None:
            origin = np.r_[center, xyz[0, 0, 2]]
        # Match the 2.4 m repeat of 3M4's two storefront bonds. Subtract
        # whole repeats per triangle to keep half precision UVs local.
        tex = uv @ projection
        tex -= np.rint(tex.mean(1, keepdims=True))
        positions = (xyz - origin) * [100, -100, 100]
        for p, t in zip(positions.tolist(), tex.tolist(), strict=True):
            faces.append((p, t, [(1.0, 1.0, 1.0)] * 3))
    if not faces:
        raise ValueError(f"No supported surface at {bounds}")
    return ((origin - [0, 0, 10]) * [100, -100, 100]).tolist(), {material: faces}


def lift(data, row, mat):
    for key, (_, _, bounds) in data["walks"].items():
        if sh.box(*bounds).contains(sh.Point(row["xy"])) and (mat == "SiteSlab") == (
            key in ("AA_Garden", "CS_Return")
        ):
            return LIFT
    return 0.0


def mounts(post, xy, z, along, out):
    """Fit brackets and heads to the existing Phase 4A sockets."""

    def part(suffix, asset, position, h, direction):
        return {
            "id": post["id"] + suffix,
            "host": post["id"],
            "role": "fitting",
            "mesh": "/Game/Streetscape/SM_Fred_" + asset,
            "xyz_cm": (np.r_[position, h - 10] * [100, -100, 100]).tolist(),
            "rotation": [0, degrees(atan2(-direction[0], -direction[1])), 0],
            "scale": [1, 1, 1],
            "evidence": post["evidence"],
        }

    if post["role"] == "sign":
        yield part("_Mount", "SignPostBracket", xy, z + 2.32, out)
        yield part("_Plate", "SignBlank", xy + 0.052 * out, z + 2.32, out)
    if post["role"] == "signal":
        yield part("_Arm", "SignalArm", xy, z + 5.95, out)
        # The head's local X points back to the mast. Keep the 4A layout
        # static. The color and head stations are explicitly provisional.
        green = post["id"].startswith(("Street_AP", "Street_AC"))
        for i, station in enumerate((4.95, 8.45)):
            center = xy + station * out
            yield part(f"_Head{i}", "SignalHead", center, z + 5.95, -along)
            yield part(
                f"_Lens{i}",
                "SignalGreen" if green else "SignalRed",
                center - 0.41 * along,
                z + 5.95 + (-0.58 if green else 0.18),
                -along,
            )


@cache
def _build():
    data = layout()
    result = []
    dynamic = {}
    for row in data["fixtures"]:
        name = "Street_" + row["id"]
        kind = row["role"]
        asset = PARTS[kind][0]
        mesh = (
            "/Game/MarketSquare/StreetLife/SM_MSI_"
            if kind in ("bin", "rack")
            else "/Game/Streetscape/SM_Fred_"
        ) + asset
        xy, along, out = frame(row)
        z, mat = seat(row)
        z += lift(data, row, mat)
        yaw = degrees(atan2(-along[1], along[0]))
        if row.get("shoe"):
            # AP awning. Model crossfall rises 15.25% toward Sophia.
            # Match the inclined sole of the plaza casting to this plane.
            size = 1.20
            scale = size * 0.1525 / np.hypot(-0.052037, 0.166537)
            angle = degrees(atan2(0.166537, -0.052037) - atan2(1, 2))
            result.append(
                {
                    "id": name + "_Shoe",
                    "role": "shoe",
                    "mesh": "/Game/Streetscape/SM_Fred_PlazaShoe",
                    "xyz_cm": [100 * xy[0], -100 * xy[1], 100 * (z - 10)],
                    "rotation": [0, angle, 0],
                    "scale": [size, size, scale],
                    "evidence": data["views"][row["view"]] + " " + row["estimate"],
                }
            )
            z += 0.040 * scale
        if kind == "rack":
            # The wave rack starts at one end. Turn local +Y down William.
            xy = xy - 0.445 * along
            yaw += 90
        result.append(
            {
                "id": name,
                "role": kind,
                "mesh": mesh,
                "xyz_cm": [
                    float(100 * xy[0]),
                    float(-100 * xy[1]),
                    float(100 * (z - 10)),
                ],
                "rotation": [0, yaw, 0],
                "scale": [1, 1, 1],
                "evidence": data["views"][row["view"]] + " " + row["estimate"],
            }
        )
        result.extend(mounts(result[-1], xy, z, along, out))
    for key, (view, finish, bounds) in data["walks"].items():
        mesh = "/Game/Blocks01/SM_Street_" + key
        origin, dynamic[mesh] = _paving(key, finish, bounds)
        result.append(
            {
                "id": "Street_" + key + "_Walk",
                "mesh": mesh,
                "role": finish + " walk",
                "xyz_cm": origin,
                "rotation": [0, 0, 0],
                "scale": [1, 1, 1],
                "evidence": data["views"][view]
                + " "
                + finish
                + " walk. Limits estimated.",
            }
        )
    for key, (view, x, y) in data["crossings"].items():
        mesh = "/Game/Blocks01/SM_Crossing_" + key
        origin, dynamic[mesh] = _crossing(key, x, y)
        result.append(
            {
                "id": "Street_" + key + "_Crossing",
                "mesh": mesh,
                "role": "crossing",
                "xyz_cm": origin,
                "rotation": [0, 0, 0],
                "scale": [1, 1, 1],
                "evidence": data["views"][view]
                + " Ladder crossing. Bars and setback estimated.",
            }
        )
    for key, (view, bounds, end) in data["roads"].items():
        mesh = "/Game/Blocks01/SM_Paving_" + key
        origin, dynamic[mesh] = _road(key, bounds, end, data["crossings"])
        result.append(
            {
                "id": "Street_" + key + "_Road",
                "mesh": mesh,
                "role": "road surface",
                "xyz_cm": origin,
                "rotation": [0, 0, 0],
                "scale": [1, 1, 1],
                "evidence": data["views"][view]
                + " Existing road, estimated curb profile.",
            }
        )
    for key, (view, lo, hi) in data["aprons"].items():
        mesh = "/Game/Blocks01/SM_Apron_" + key
        origin, dynamic[mesh] = _apron(lo, hi)
        result.append(
            {
                "id": "Street_" + key + "_Apron",
                "mesh": mesh,
                "role": "curb apron",
                "xyz_cm": origin,
                "rotation": [0, 0, 0],
                "scale": [1, 1, 1],
                "evidence": data["views"][view] + " Sophia driveway. Bevel inferred.",
            }
        )
    return result, dynamic


def placements():
    return _build()[0]


def geometry():
    return _build()[1]
