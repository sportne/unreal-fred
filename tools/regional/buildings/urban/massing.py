"""Compose exposed elevations from adjoining rectangular floor and wing plans.

Coordinates are metres in the site frame. A station is always a real X (front,
rear) or Y (left, right), even when a wall is viewed from the opposite side.
Keep the shared wall out of the model. Changing the size of a wing reveals
the former party wall without re-cutting the other three elevations.
"""

from itertools import combinations

from storefronts.form import require
from urban import urban_openings

FACES = ("front", "right", "rear", "left")
EPS = 1e-6


def faces(volume):
    x, y, r, t = volume["box"]
    lo, hi = volume["z"], volume["top"]
    require(x < r and y < t and lo < hi, f"Empty volume {volume['id']}")
    for name, offset, a, b in zip(FACES, [y, r, t, x], [x, y, x, y], [r, t, r, t]):
        yield name, (offset, a, b, lo, hi)


def check(volumes):
    require(len({v["id"] for v in volumes}) == len(volumes), "Duplicate wing")
    for a, b in combinations(volumes, 2):
        aa, bb = a["box"], b["box"]
        if max(a["z"], b["z"]) >= min(a["top"], b["top"]) - EPS:
            continue
        separated = any(
            max(aa[i], bb[i]) >= min(aa[i + 2], bb[i + 2]) - EPS for i in (0, 1)
        )
        require(separated, f"Overlapping rooms {a['id']} {b['id']}")


def contacts(side, rect, volumes):
    """Find adjoining rooms on the other side of this wall in elevation."""
    plane, a, b, low, high = rect
    other = FACES[(FACES.index(side) + 2) % 4]
    blocked = []
    for vol in volumes:
        p, u, v, z, t = dict(faces(vol))[other]
        if (
            abs(p - plane) < EPS
            and max(a, u) < min(b, v) - EPS
            and max(z, low) < min(t, high) - EPS
        ):
            blocked.append((max(u, a), min(v, b), max(z, low), min(t, high)))
    return blocked


def stations(row):
    if "run" in row:
        start, end, count = row["run"]
        require(
            type(count) == int and count > 1 and end > start and "at" not in row,
            "A run needs distinct ends and at least two bays",
        )
        return [round(start + (end - start) * i / (count - 1), 5) for i in range(count)]
    return row["at"]


def expand(rows, patterns):
    """Repeat an opening across stations and levels while keeping stable owners."""
    cuts = {}
    for row in rows:
        use = row["use"]
        n, dz = row.get("repeat", [1, 0])
        require(
            type(n) == int and n >= 1 and (n == 1 or dz > 0), "Invalid floor repeat"
        )
        group = row.get("id", use)
        spec = {**patterns[use], **row.get("set", {})}
        width, h = spec["width"], spec.pop("height")
        require(width > 0 and h > 0, "Opening dimensions must be positive")
        for i in range(n):
            z = round(row["z"] + i * dz, 5)
            for j, station in enumerate(stations(row)):
                key = f"{group}/{i}/{j}"
                require(key not in cuts, "Give rows with the same pattern distinct IDs")
                cuts[key] = dict(
                    spec, id=key, z=z, top=round(z + h, 5), station=station
                )
    return cuts


def wall(f, tag, side, rect, adjacent, cuts, finish):
    plane, lo, hi, low, high = rect
    positive = side in ("front", "right")

    def point(w):
        return (w, plane) if side in ("front", "rear") else (plane, w)

    def local(w):
        return round(w - lo if positive else hi - w, 6)

    a, b = (point(lo), point(hi)) if positive else (point(hi), point(lo))
    hidden = [(*sorted((local(l), local(r))), z, t) for l, r, z, t in adjacent]
    openings = [dict(spec, x=local(spec["station"])) for spec in cuts.values()]
    # The wall owns its openings even when a neighboring wing changes.
    urban_openings.add(
        f, f"{tag}/0", a, b, low, high, finish, openings, neighbors=hidden
    )


def add(f, volumes, patterns):
    check(volumes)
    f.design["volumes"] = []
    for vol in volumes:
        name = vol["id"]
        walls = vol.get("walls", {})
        finishes = vol.get("faces", {})
        require(
            set(walls).union(finishes) <= set(FACES), f"Unknown elevation on {name}"
        )
        design = {k: vol[k] for k in ("id", "box", "z", "top")}
        design["exposed"] = {}
        f.design["volumes"].append(design)
        for side, rect in faces(vol):
            finish = finishes.get(side, vol.get("finish", f.mat[side]))
            adjacent = contacts(side, rect, volumes)
            visible = urban_openings.remaining(*rect[1:], adjacent)
            design["exposed"][side] = {"finish": finish, "regions": visible}
            wall(
                f,
                f"wing/{name}/{side}",
                side,
                rect,
                adjacent,
                expand(walls.get(side, []), patterns),
                finish,
            )
