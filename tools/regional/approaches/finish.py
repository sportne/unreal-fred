"""Lightweight, location-stable entrance walk choices. All finishes are estimates."""

from hashlib import sha256
import math

import fit
from fit import np


def draw(label):
    return int.from_bytes(sha256(label.encode()).digest()[:4], "big") / 2**32


def profile(site, rows, route, baseline):
    """Keep masonry more common on some streets. Edges never exceed the existing step."""
    house = site["plan"]
    key = house["id"]
    step, toe, _, _ = fit.lowest(rows)
    neighborhood = draw("street|" + (route.get("road") or ""))
    street_brick = baseline.get("sidewalk_material") == "brick"
    cottage = house.get("style") == "cottage"
    length = baseline.get("run_m") or math.dist(toe, route.get("destination") or toe)
    porch = any(p["mesh"] == "r9_porch_roof" for p in rows)
    mature = house.get("finish") in ("Plum", "Clay")
    masonry = 0.05 + 0.22 * neighborhood + 0.09 * mature + 0.06 * porch
    roll = draw("paving|" + key)
    brick = street_brick or (roll < masonry and length > 1.4)
    border = not brick and length > 2.6 and roll < masonry + 0.14
    # Short gaps are a continuation of the step. Longer garden walks can narrow.
    width = min(1.22, step["scale"][0])
    if length > 2 and not porch:
        widths = [0.96, 1.04, 1.10] if cottage else [1.04, 1.10, 1.22]
        choice = min(2, int(3 * draw("width|" + key)))
        width = min(width, widths[choice])
    if brick:
        pattern = "brick across" if cottage and not street_brick else "brick along"
    else:
        pattern = "brick edges" if border else "slab"
    return dict(pattern=pattern, material="brick" if brick else "concrete", width_m=width)


def bordered(face):
    """Partition each half-panel into a narrow brick margin and a scored concrete field.

    Split a triangle only where a band cuts it. Interpolating XYZ and UV together
    preserves the exact existing support and the joint depth. Width follows the flare.
    """
    tri = np.asarray(face[1:]).reshape(3, 5)
    normal = np.cross(tri[1, :3] - tri[0, :3], tri[2, :3] - tri[0, :3])
    if normal[2] <= 1e-9:
        # Side wall UVs use Z as V. Carry the matching finish down the edge.
        return [["brick" if abs(tri[:, 3]).max() > 0.8 else face[0], *face[1:]]]
    middle = np.abs(tri[:, 3]) < 1e-7
    if middle.sum() not in (1, 2):
        raise ValueError("unexpected top edge layout")
    # Rotate the face to put its one isolated vertex at the front.
    alone = middle if middle.sum() == 1 else ~middle
    p, q, r = np.roll(tri, -int(np.argmax(alone)), axis=0)
    inner = bool(middle[np.argmax(alone)])
    ratio = 0.8 if inner else 0.2
    a, b = p + ratio * (q - p), p + ratio * (r - p)
    first, rest = (face[0], "brick") if inner else ("brick", face[0])
    return [[first, *p, *a, *b], [rest, *a, *q, *r], [rest, *a, *r, *b]]


def finish(row, pattern):
    """Apply treatments only to compatible geometry, after physical fitting."""
    if row["material"] == "brick":
        if pattern == "brick across" and not row["steps"]:
            for face in row["tri"]:
                for i in (4, 9, 14):
                    face[i], face[i + 1] = face[i + 1], -face[i]
            row["pattern"] = pattern
        else:
            row["pattern"] = "brick along"
    elif pattern == "brick edges" and not row["steps"] and row["kind"] == "straight":
        row["tri"] = [t for face in row["tri"] for t in bordered(face)]
        row["pattern"] = pattern
    else:
        row["pattern"] = "slab"
