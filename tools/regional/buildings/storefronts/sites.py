"""Street-local shop records in metres, +X right, +Y inward, Z=0 at the landing.

Read-only during modeling. Running this file also stages the earlier assisted R11
placements for comparison. No Blender or point-cloud dependencies at import time.
"""

import json
import math
from bisect import bisect_right
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROLL = HERE.parents[3] / "Saved/regional-rollout"
OUT = ROLL / "Storefronts"
STATIONS = [-8, 0, 2, 4, 6, 8, 16]
R11 = ROLL / "R11/facade"
PLACEMENTS_SHA = "1175d4d5568bcec0bbd725e8da63b38e7d32df85f62a1efb7561fa43461a5eba"


def local(site, xyz):
    """Regional east, north, NAVD 88 -> local street coordinates."""
    frame = site["frame"]
    a, b = frame["right"]
    x, y, z = (p - q for p, q in zip(xyz, frame["origin"], strict=True))
    return [a * x + b * y, -b * x + a * y, z]


def world(site, xyz):
    frame = site["frame"]
    a, b = frame["right"]
    x, y, z = xyz
    return [p + q for p, q in zip((a * x - b * y, b * x + a * y, z), frame["origin"])]


def _interval(stations, s):
    i = min(max(1, bisect_right(stations, s)), len(stations) - 1)
    t = (s - stations[i - 1]) / (stations[i] - stations[i - 1])
    return i, max(0, min(t, 1))


def grade(site, x, y):
    """Bilinear approximation of the published ground, clamped outside the study.

    Sample rows are [y in metres, z at each STATION in mm]. Keep a distinct
    96 mm curb face between the road and walk, including at interpolation points.
    """
    rows = site["grade_mm"]
    curb = site["curb_y"]
    i, f = _interval(STATIONS, x)

    def height(row):
        return (1 - f) * row[i] + f * row[i + 1]

    walk = rows[3:]
    if y < curb:
        rows = rows[:3] + [[curb, *(v - 96 for v in walk[0][1:])]]
    else:
        rows = walk
    j, g = _interval([r[0] for r in rows], y)
    return ((1 - g) * height(rows[j - 1]) + g * height(rows[j])) / 1000


def _plate(envelope, turns):
    """Follow the two real side walls, then an estimated stepped rear edge."""
    if not turns:
        return envelope

    def side(a, b, y):
        if not a[1] < y < b[1]:
            raise ValueError("Setback misses a side wall")
        return [round(a[0] + (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]), 7), y]

    return [
        *envelope[:2],
        side(envelope[1], envelope[2], turns[0][1]),
        *turns,
        side(envelope[0], envelope[-1], turns[-1][1]),
    ]


def _exposed(lower, upper):
    """Join the rear paths, omitting any common run before the split."""
    if not upper:
        return lower
    i = 2
    while i < min(len(lower), len(upper)) and lower[i] == upper[i]:
        i += 1
    if i == min(len(lower), len(upper)):
        raise ValueError("A lower roof needs a setback")
    join = max(2, i - 1)
    return [upper[join], *lower[i:], *reversed(upper[join + 1 :])]


def _clip(poly, p, q):
    """Keep the portion where roof plane p is no higher than q."""
    c, dx, dy = (x - y for x, y in zip(p, q))
    out = []
    for a, b in zip(poly[-1:] + poly[:-1], poly):
        f, g = (c + dx * x + dy * y for x, y in (a, b))
        if f * g < 0:
            out.append([u + (v - u) * f / (f - g) for u, v in zip(a, b)])
        if g <= 0:
            out.append(b)
    return out


def _turn(a, b, c):
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def _triangles(poly):
    """Clip ears in plan. Preserve collinear junctions between roof sections."""
    ring = list(poly)
    while len(ring) > 2:
        for i, a in enumerate(ring):
            b, c = ring[i - 2], ring[i - 1]
            if _turn(b, c, a) <= 1e-9:
                continue
            if any(
                min(_turn(b, c, p), _turn(c, a, p), _turn(a, b, p)) >= -1e-9
                for p in ring
                if p not in (a, b, c)
            ):
                continue
            yield [b, c, a]
            ring.pop(i - 1)
            break
        else:
            raise ValueError("Invalid roof polygon")


def _roof(floor, footprint, planes):
    # A plane [z0, dx, dy] gives z0 + dx*x + dy*y. Taking the lower
    # envelope of the slopes constructs a hip without fixed mesh vertices.
    faces = []
    for plane in planes:
        poly = footprint
        for other in planes:
            if plane != other:
                poly = _clip(poly, plane, other)
        c, dx, dy = plane
        verts = [
            [round(x, 7), round(y, 7), round(c + dx * x + dy * y, 7)] for x, y in poly
        ]
        faces.extend(_triangles(verts))
    heights = [p[2] for face in faces for p in face]
    return {
        "floor": floor,
        "footprint": footprint,
        "faces": faces,
        "eave": min(heights),
        "peak": max(heights),
        "kind": "hip" if len(planes) > 1 else "shed",
    }


def expand(key, facts):
    """Read a CCW outline starting at street left. Each optional setback is
    a path of turns from the right side to the left at that floor. Entry is
    [left, right, depth] only when the ground plan records a display recess.
    """
    data = dict(facts)
    envelope = data.pop("envelope")
    levels = data.pop("levels")
    plates = [_plate(envelope, r.get("turns")) for r in levels]
    floors, roofs = [], []
    bottom = 0
    for i, level in enumerate(levels):
        plate = plates[i]
        if i == 0 and data["entry"]:
            a, b, d = data["entry"]
            if not (
                0 < a < b < envelope[1][0] and 0 < d < min(plate[2][1], plate[-1][1])
            ):
                raise ValueError("Mapped recess outside the shopfront")
            plate = [plate[0], [a, 0], [a, d], [b, d], [b, 0], *plate[1:]]
        floors.append({"footprint": plate, "bottom": bottom, "top": level["top"]})
        bottom = level["top"]
        if "planes" in level:
            above = plates[i + 1] if i + 1 < len(plates) else None
            area = _exposed(plates[i], above)
            roofs.append(_roof(i, area, level["planes"]))
    return dict(
        data,
        id=key,
        width=envelope[1][0],
        footprint=floors[0]["footprint"],
        deck=0,
        footing=-0.48,
        floors=floors,
        roofs=roofs,
    )


def load_sites():
    facts = json.loads((HERE / "sites.json").read_bytes())
    return {k: expand(k, v) for k, v in facts.items()}


def comparator(sites):
    """Retain every R11 façade part, material, offset and original world elevation."""
    raw = (R11 / "placements.json").read_bytes()
    if sha256(raw).hexdigest() != PLACEMENTS_SHA:
        raise ValueError("R11 façade placements changed")
    rows = {k: [] for k in sites}
    for row in json.loads(raw):
        key = row["site"]
        if key in sites:
            site = sites[key]
            a, b = site["frame"]["right"]
            yaw = row["yaw"] - math.degrees(math.atan2(b, a))
            rows[key].append(dict(row, loc=local(site, row["loc"]), yaw=yaw))
    if any(
        len([r for r in group if r["mesh"] == "fitted_door"]) != 1
        for group in rows.values()
    ):
        raise ValueError("Missing or ambiguous R11 entry")
    return rows


if __name__ == "__main__":
    sites = load_sites()
    original = comparator(sites)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "r11.json").write_text(
        json.dumps(original, allow_nan=False), encoding="utf-8"
    )
    for k, site in sites.items():
        print(k, site["address"], len(original[k]), "R11 placements")
        for roof in site["roofs"]:
            print(roof["floor"], roof["footprint"], roof["eave"], roof["peak"])
