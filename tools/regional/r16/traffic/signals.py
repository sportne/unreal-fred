"""R16 installations with the existing WP and CG signal hardware.

Inputs are east, north and absolute elevation in metres. 'facing' points
from display toward the arriving viewer. Side +1 runs from the viewer's
right mast to their left, EN (fy, -fx). The asset's Blender -Y becomes
Unreal +Y. The socket heights and footing dimensions are in phase4a/.
"""
from math import atan2, degrees, hypot, isfinite
from pathlib import Path
import re
from zlib import crc32

ROOT = Path(__file__).resolve().parents[4]
TABLE = ROOT / "Plugins/FredLighting/Source/FredLighting/Private/FredTraffic.inl"
BASE = "/Game/Streetscape/SM_Fred_"


def _unit(v):
    n = hypot(*v)
    if not isfinite(n) or n < 1e-6:
        raise ValueError(v)
    return v[0] / n, v[1] / n


def arm_vector(facing, side=1):
    if side not in (-1, 1):
        raise ValueError(side)
    fx, fy = _unit(facing)
    return side * fy, -side * fx


def _part(key, mesh, xyz, facing, stretch=1.0):
    x, y, z = xyz
    fx, fy = _unit(facing)
    if not all(map(isfinite, (x, y, z, stretch))) or stretch <= 0:
        raise ValueError((xyz, stretch))
    return dict(id=key, mesh=BASE + mesh,
                xyz_cm=[x * 100, -y * 100, (z - 10) * 100],
                rotation=[0, degrees(atan2(-fx, -fy)), 0], scale=[1, stretch, 1])


def post(key, xyz, mast=True, facing=(0, -1)):
    """Orient the cable hood in the direction of the arm."""
    return [_part(key, "SignalMast" if mast else "PedestrianPost", xyz, facing)]


def arm(key, xyz, facing, reach=10.4, stations=(4.95, 8.45), side=1):
    x, y, z = xyz
    dx, dy = arm_vector(facing, side)
    if not stations or any(s < .65 or s > reach - .20 for s in stations):
        raise ValueError((key, reach, stations))
    ordered = sorted(stations)
    if any(b - a < .65 for a, b in zip(ordered, ordered[1:])):
        raise ValueError((key, stations))
    parts = [_part(key + "_Arm", "SignalArm", (x, y, z + 5.95), (dx, dy), reach / 10.4)]
    for i, s in enumerate(stations):
        parts.append(_part(f"{key}_Head{i}", "SignalHead",
                           (x + s * dx, y + s * dy, z + 5.95), facing))
    return parts


def pedestrian(key, xyz, facing, mast=True, upper=False):
    x, y, z = xyz
    fx, fy = _unit(facing)
    # The upper 4A straps sit on a slightly narrower part of the shaft.
    height = 2.84 if mast else 2.72
    extra = .72 if upper else 0
    radius = (.149 if mast else .125) - .006 * height
    scale = (radius - .006 * extra) / radius
    z += height + extra
    bracket = _part(key + "_Bracket", "WalkBracketMast" if mast else "WalkBracket",
                    (x, y, z), facing)
    bracket["scale"] = [scale, scale, 1]
    seat = .4 * scale
    return [bracket, _part(key + "_Walk", "WalkHead", (x - seat * fy, y + seat * fx, z), facing)]


def fit(junction, arm_row, site):
    """Return arm() kwargs from a near- or far-side seat, or None.

    Project the mast back onto the inbound lane frame, including when the
    seat belongs to another leg. Use VGIN width and through-lane estimates
    for head placement only. The caller checks mast support and clearances.
    """
    if not arm_row["incoming"]:
        return None
    fx, fy = _unit(arm_row["out"])
    x, y = junction["xy"]
    a, b, z = site["xyz"]
    lateral = (b - y) * fx - (a - x) * fy
    w = float(arm_row["width"])
    one_way = not arm_row["outgoing"]
    if not isfinite(w) or w < 2.25 or abs(lateral) < .9:
        return None
    if site.get("road_z") is not None and z - site["road_z"] < -.35:
        return None
    width = w if one_way else w / 2
    lanes = int(arm_row.get("lanes") or round(w / 3.6))
    if not one_way:
        lanes //= 2
    # US 1 at Hanson and Cambridge. Some VDOT values cover both carriageways.
    if arm_row["rcl"] in (650641, 650476, 757387, 650643, 650644, 757386):
        lanes = 2
    lanes = min(3, max(1, lanes), max(1, int(width / 2.7)))
    # Keep estimated parking outside the through movement. Pair heads
    # across a single lane for legibility, one per lane on wider approaches.
    width = min(width, lanes * 3.65)
    center = 0 if one_way else width / 2
    if lanes == 1:
        gaps = (-.32 * width, .32 * width)
    else:
        gaps = [width * ((i + .5) / lanes - .5) for i in range(lanes)]
    side = 1 if lateral > center else -1
    stations = sorted((lateral - center - d) * side for d in gaps)
    stations = [s for s in stations if .75 <= s <= 12.65]
    if not stations:
        return None
    reach = max(5.8, stations[-1] + .55)
    return dict(facing=(fx, fy), reach=reach, stations=stations, side=side)


def write_table(controllers, path=TABLE):
    """Freeze reviewed junctions in the native module. No runtime file I/O.

    Each row has id, xy and the phase-0 unit axis in EN. Optional 'heads'
    fixes the controller and phase using the exact UE head pivot in cm.
    """
    if not controllers or len({c["id"] for c in controllers}) != len(controllers):
        raise ValueError("Missing or repeated controller")
    entries, overrides = [], []
    for index, c in enumerate(sorted(controllers, key=lambda r: r["id"])):
        key = c["id"]
        if not re.fullmatch("[A-Za-z0-9_-]+", key):
            raise ValueError(key)
        x, y = c["xy"]
        fx, fy = _unit(c["axis"])
        offset = c.get("offset", crc32(key.encode()) % 64)
        if not all(map(isfinite, (x, y))) or int(offset) != offset:
            raise ValueError(c)
        entries.append(f'    {{TEXT("{key}"), {100*x:.4f}, {-100*y:.4f}, '
                       f'{fx:.9f}, {-fy:.9f}, {int(offset) % 64}}},')
        for head in c.get("heads", []):
            a, b, z = head["xyz_cm"]
            phase = head["phase"]
            if phase not in (0, 1) or not all(map(isfinite, (a, b, z))):
                raise ValueError(head)
            overrides.append(f'    {{{a:.4f}, {b:.4f}, {z:.4f}, {index}, {int(phase)}}},')
    lines = ["// Generated by tools/regional/r16/traffic/signals.py. UE cm.",
             "static const FController Controllers[] = {", *entries, "};",
             "static const FAssignment Assignments[] = {", *overrides,
             "    {0., 0., 0., INDEX_NONE, 0}", "};", ""]
    data = "\n".join(lines).encode()
    if not path.exists() or path.read_bytes() != data:
        path.write_bytes(data)
    return path
