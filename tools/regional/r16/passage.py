"""Finish the existing William passage triangles without moving the street."""
from hashlib import sha256
from pathlib import Path
import struct

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "Saved/R16/passage"
BASE = "/Game/MarketSquare/Streets/3M4/SM_3M_"
BRICK = "/Game/MarketSquare/Detail/M_MS_Brick"
GROUND = ROOT / ("Content/" + BASE[6:] + "Ground.uasset")
ORIGINAL = "3857a3d21be2655a3b8c059faf82f8feea7a8490132d51be4d2516d222e29132"
# Orientation-sensitive fingerprints of 3M4 ground XYZ (cm), UV0 and slot.
BEFORE = "7b4eea9befcdb53e9d661d52907f0c1639890ca19a4e3f00a1d6ee8ffcdfbcec"
AFTER = "ba3bdc248a1923de2438a993d292149c7837206cdd021caf2868b7d6c540f696"


def local(x, y, z):
    return (-2*x+y)/(100*5**.5), (x+2*y)/(100*5**.5)


def selected(points):
    # Select entire cells by their centres. The last cell reaches behind
    # the skewed brick return where it passes u=74.529 before the court.
    u, v = (sum(t)/3 for t in zip(*(local(*p) for p in points)))
    return (9.722 < v < 26.25 and 74.529 < u < 75.5
            or 25.278 < v < 26.25 and 73.558 < u < 74.529)


def bond(point):
    u, v = local(*point)
    return (43.7-v)/2.4, (77.225-u)/2.4


def seam(walk):
    # Use the actual neighbouring UV values at shared vertices to avoid
    # even the small phase difference from reprojecting rounded positions.
    result = {}
    for slot, points, uv in walk:
        if slot != 1:
            continue
        for p, coord in zip(points, uv):
            u, v = local(*p)
            if abs(u-75.5) < .001 and 9.721 < v < 25.279:
                assert max(abs(x-y) for x, y in zip(coord, bond(p))) < .00001
                assert result.setdefault(p, coord) == coord
    assert len(result) == 17
    return result


def changes(rows, walk):
    shared = seam(walk)
    updates = {}
    for i, (slot, points, uv) in enumerate(rows):
        if selected(points):
            assert slot == 0
            updates[i] = (2, points, tuple(shared.get(p, bond(p)) for p in points))
    assert len(updates) == 36
    assert shared.keys() <= {p for _, pts, _ in updates.values() for p in pts}
    return updates


def signature(rows):
    # UE can rotate a triangle's first corner and reorder its faces.
    def triangle(slot, points, uv):
        corners = [struct.pack("<5f", *p, *t) for p, t in zip(points, uv)]
        assert len(corners) == 3
        return bytes([slot]) + min(b"".join(corners[i:]+corners[:i]) for i in range(3))
    return sha256(b"".join(sorted(triangle(*row) for row in rows))).hexdigest()
