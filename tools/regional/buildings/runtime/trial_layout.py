"""M7 render grouping. Coordinates are in Unreal centimetres with one pivot per house.

The synthetic street grid is raised above a remote tile so normal play and
the four normal Wolfe houses never share assets or placements with the grid.
"""
import hashlib
import math
import struct

STREETS = (("319", "317"), ("320", "324"))
PAD = "SM_Regional02_0127"
CENTER = (-123500, -313800, 13400)
PAIRS_PER_SIDE = 6
STREETS_COUNT = 6
SPACING = 6000
COUNT = PAIRS_PER_SIDE * STREETS_COUNT * 4


def pair(records, keys):
    """Rebase only the second site. Never move a facade or retile a UV."""
    pivot = records[keys[0]][1]["pivot"]
    slots, points, uv, ids = [], [], [], []
    members = []
    for name in keys:
        (xyz, st, index), row = records[name]
        members.append(row["id"])
        offset = [v - p for v, p in zip(row["pivot"], pivot)]
        points.extend(tuple(x + d for x, d in zip(pt, offset)) for pt in xyz)
        uv.extend(st)
        for k in row["slots"]:
            if k not in slots:
                slots.append(k)
        ids.extend(slots.index(row["slots"][i]) for i in index)
    # Compare exactly against float32 submitted to UE, including translated corners.
    data = b"".join(struct.pack("<3f", *p) for p in points)
    points = list(struct.iter_unpack("<3f", data))
    data += b"".join(struct.pack("<2f", *p) for p in uv) + struct.pack(f"<{len(ids)}i", *ids)
    assert len(data) == 64 * len(ids)
    return (points, uv, ids), {
        "pivot": pivot, "id": "+".join(members), "slots": slots,
        "triangles": len(ids), "sha": hashlib.sha256(data).hexdigest(),
    }


def place(row, origin, yaw, dest):
    a = math.radians(yaw)
    c, s = math.cos(a), math.sin(a)
    x, y, z = [p - q for p, q in zip(row["pivot"], origin)]
    return (dest[0] + c*x - s*y, dest[1] + s*x + c*y, dest[2] + z)


def grid(rows):
    """72 pairs. Equal transforms in the grouped and separate trials."""
    for j in range(STREETS_COUNT):
        for side in range(2):
            for i in range(PAIRS_PER_SIDE):
                kind = (i + j + side) % 2
                first, second = STREETS[kind]
                sign = 1 if side == 0 else -1
                x = (i - (PAIRS_PER_SIDE-1)/2) * 3260 - sign*(870 if not kind else 1290)
                y = SPACING*(j - (STREETS_COUNT-1)/2) - sign*(1100 if not kind else 830)
                z = 50 if not kind else 61
                yaw = (28 if not kind else -152) + 180 * side
                dest = [p + v for p, v in zip(CENTER, (x, y, z))]
                keys = (first, second) if first in rows else (first+"_"+second,)
                for key in keys:
                    yield key, place(rows[key], rows[keys[0]]["pivot"], yaw, dest), yaw


def ground():
    # Three shared sections, unchanged between profiles. The surfaces are
    # scenery, not an entrance or street grade test. Space at either end
    # covers the camera frustum on the distant pass.
    points, uv, indices = [], [], []

    def plane(lo, hi, z, slot, scale):
        y = [lo, hi]
        for i in (0, 2, 1, 1, 2, 3):
            a, b = (26000 if i & 1 else -26000), y[i >> 1]
            points.append((float(a), float(b), float(z)))
            uv.append((a / scale, b / scale))
        indices.extend([slot, slot])

    plane(-38000, 38000, -10, 0, 320)
    for i in range(STREETS_COUNT):
        y = SPACING*(i - (STREETS_COUNT-1)/2)
        plane(y-400, y+400, -6, 1, 400)
        for side in (-1, 1):
            at = y+side*486
            plane(at-86, at+86, 1, 2, 200)
    return points, uv, indices
