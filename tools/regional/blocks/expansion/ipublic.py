"""Block I street, lot and crossing group."""

import json
from functools import cache

from . import public
from .street import Streets
from .yards import Yards

DATA = json.loads((public.HERE / "istreet.json").read_bytes())
GROUND = public.Ground(DATA["streets"])
district, layers, footprints = GROUND.district, GROUND.layers, GROUND.footprints
patch, surface = GROUND.patch, GROUND.surface
GRID, sh, np, WALK = public.GRID, public.sh, public.np, public.WALK


def planting():
    from . import iplants

    return iplants.lawns()


STREET = Streets(DATA, GROUND, planting)
COURT = Yards(STREET)
frame, walks, lawns = STREET.frame, STREET.walks, STREET.lawns
yards, markings = COURT.yards, COURT.markings
OUT = STREET.out


@cache
def retaining_wall():
    """Narrow masonry wall and projecting cap behind the Caroline lot."""
    key = "YD_I_Retaining"
    stone = "/Game/MarketSquare/Detail/M_MS_Stone"
    cap = "/Game/MarketSquare/Exteriors_3L1/MI_3L_Limestone"
    mesh = public.Surface(
        key,
        "stone wall",
        DATA["source"]
        + " High stone edge at the rear of the court. Capping and height inferred.",
        GROUND,
    )
    x, lo, hi, top = DATA["wall"]
    stations = np.linspace(lo, hi, 21)
    heights = [surface([x, y] @ GRID)[0] for y in stations]
    if not 1.0 < top - max(heights) < top - min(heights) < 3.6:
        raise ValueError("Check wall exposure")
    bottom = min(heights) - 0.4
    mesh.origin = np.r_[[x, (lo + hi) / 2] @ GRID, top]

    def prism(material, width, lower, upper, overhang):
        left, right = x - width / 2, x + width / 2
        start, end = lo - overhang, hi + overhang
        corners = np.array([[left, start], [right, start], [right, end], [left, end]])
        base = np.c_[corners @ GRID, np.full(4, lower)]
        lid = base + [0, 0, upper - lower]
        faces = mesh.slots[material] = []

        def quad(xyz, uv):
            local = (xyz - mesh.origin) * [100, -100, 100]
            for tri in ([0, 1, 2], [0, 2, 3]):
                faces.append(
                    (
                        local[tri].tolist(),
                        (uv[tri] / 2.4).tolist(),
                        [(1.0, 1.0, 1.0)] * 3,
                    )
                )

        quad(lid, corners - corners[0])
        quad(base[::-1], (corners - corners[0])[::-1])
        for a in range(4):
            b = (a + 1) % 4
            length = np.linalg.norm(base[b] - base[a])
            h = upper - lower
            quad(
                np.array([base[a], base[b], lid[b], lid[a]]),
                np.array([[0, 0], [length, 0], [length, h], [0, h]]),
            )

    prism(stone, 0.4, bottom, top, 0)
    prism(cap, 0.54, top - 0.025, top + 0.11, 0.065)
    rows, meshes = [], {}
    mesh.emit(rows, meshes)
    return rows, meshes


def placements():
    return STREET.placements() + COURT.placements() + retaining_wall()[0]


def geometry():
    return STREET.geometry() | COURT.geometry() | retaining_wall()[1]
