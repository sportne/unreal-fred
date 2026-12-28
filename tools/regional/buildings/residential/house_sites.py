"""Street-local residential records, +X right, +Y inward, Z=0 at estimated sill.

Modeling needs only this file and sites.json. The optional earlier fits need
the local rollout cache and the original R11 dependencies for the Marye replay.
"""

import json
import math
import sys
from bisect import bisect_right
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROLL = HERE.parents[3] / "Saved/regional-rollout"
OUT = ROLL / "Residential/site"
STATIONS = [-8, -4, -2.4, 0, 2, 3, 3.8, 4, 5, 6, 8, 10, 12, 16]


def local(site, xyz):
    """Regional east, north, NAVD 88 to local metres."""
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
    i = max(1, min(bisect_right(stations, s), len(stations) - 1))
    t = (s - stations[i - 1]) / (stations[i] - stations[i - 1])
    return i, max(0, min(t, 1))


def grade(site, x, y):
    """Bilinear ground in metres, clamped beyond the surveyed patch.

    The first three rows sample asphalt, then two transects cross the sidewalk.
    Omit the approximate 96 mm curb step where no sidewalk was exported.
    """
    rows = site["grade_mm"]
    i, f = _interval(STATIONS, x)
    curb = site["curb_y"]
    side = site.get("side_curb")
    if (side is None or x >= side) and not any(
        a <= x <= b for a, b in site["walk_gaps"]
    ):
        if y < curb:
            rows = rows[:3] + [[curb, *(v - 96 for v in rows[3][1:])]]
        else:
            rows = rows[3:]

    def height(row):
        # Model the cross street only from the sidewalk corner back. The first
        # two stations straddle this curb, one on asphalt and one on concrete.
        if side is not None and i == 1 and row[0] >= site["walk"][1]:
            if x >= side:
                return row[2]
            t = max(0, (x - STATIONS[0]) / (side - STATIONS[0]))
            return (1 - t) * row[1] + t * (row[2] - 96)
        return (1 - f) * row[i] + f * row[i + 1]

    j, g = _interval([r[0] for r in rows], y)
    return ((1 - g) * height(rows[j - 1]) + g * height(rows[j])) / 1000


def load_sites():
    """Width refers to the first wall. Frontage includes adjacent stepped bays."""
    data = json.loads((HERE / "sites.json").read_bytes())
    for key, site in data.items():
        ring = site["envelope"]
        site.update(id=key, width=ring[1][0], footprint=ring, deck=0)
    return data


_PRIOR = {
    "VGIN:2316897": (
        "Manhattan3/extra/2316897.json",
        "3195919d1fce6df1b497b41ff5314030d5ee53eea4b448f25dfa280e1525b495",
    ),
    "VGIN:2317149": (
        "R11/facade/placements.json",
        "1175d4d5568bcec0bbd725e8da63b38e7d32df85f62a1efb7561fa43461a5eba",
    ),
    "VGIN:2321587": (
        "Manhattan3/extra/2321587.json",
        "07a7bab92195c5e136544aee237faef38a7a5310746984bdb65de1bc7e4945df",
    ),
}


def _prior(key):
    if key == "VGIN:2311032":
        # The catalog recorded the prescreen outcome without storing the parts.
        # Replay that site on C314. The V03 vision rig used a level studio floor.
        sys.path.insert(0, str(HERE.parent))
        from manhattan.sites import prescreen

        status, fits = prescreen([key])
        if key not in fits:
            raise ValueError(status[key])
        rows = fits[key]["result"]["placements"]
        digest = sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest()
        if digest != "6f9fba2c273212e0131cb1ea449f97e69d6b03bc4098277cbb1dd42f373e5299":
            raise ValueError("Different Marye R11 fit")
        return rows
    path, digest = _PRIOR[key]
    raw = (ROLL / path).read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError("Earlier study changed " + path)
    data = json.loads(raw)
    return data["new"] if isinstance(data, dict) else data


def comparator(sites):
    """Keep each earlier fit's stock meshes, materials and original elevations."""
    result = {}
    for key, site in sites.items():
        a, b = site["frame"]["right"]
        angle = math.degrees(math.atan2(b, a))
        rows = [
            dict(row, loc=local(site, row["loc"]), yaw=row["yaw"] - angle)
            for row in _prior(key)
            if row["site"] == key
        ]
        if sum(r["mesh"] == "fitted_door" for r in rows) != 1:
            raise ValueError("Missing or ambiguous earlier door " + key)
        result[key] = rows
    return result
