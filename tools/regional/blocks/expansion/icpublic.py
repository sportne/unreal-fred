"""Public surfaces and furnishings for block IC."""

from functools import cache

from . import cemetery, pool, public
from .street_group import block

site = block("IC")
globals().update(site)


@cache
def garden_steps():
    """Three stone treads descend from the level pool to the side lane."""
    spec = site["DATA"]["pools"]["YD_IC_Pool"]
    grade = site["GROUND"]
    deck = spec["deck"]
    _, y = spec["terrace"][3]
    center = 39.70
    mesh = public.Surface(
        "YD_IC_PoolSteps", "pool terrace", site["DATA"]["source"], grade
    )
    mesh.origin = public.np.r_[[center, y] @ public.GRID, deck]
    band = cemetery.sections(mesh)
    for k in range(3):
        t = y - 0.17 - 0.37 * k
        ends = public.np.array([[center - 0.46, t], [center + 0.46, t]])
        top = deck - (k + 1) * 0.18
        band(
            ends,
            public.np.zeros(2),
            public.np.array([0, 1]),
            0.382,
            10.98,
            top - 0.045,
            pool.STONE,
        )
        band(
            ends,
            public.np.zeros(2),
            public.np.array([0, 1]),
            0.412,
            top - 0.053,
            top,
            public.GRAVEL,
        )
    rows, meshes = [], {}
    mesh.emit(rows, meshes)
    return rows, meshes


def placements():
    return site["placements"]() + garden_steps()[0]


def geometry():
    return site["geometry"]() | garden_steps()[1]
