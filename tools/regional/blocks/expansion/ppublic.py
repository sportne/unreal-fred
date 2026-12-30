"""Block P street, lot and crossing group."""

import json
from functools import cache

from . import gardens, public

DATA = json.loads((public.HERE / "pstreet.json").read_bytes())
GROUND = public.Ground(DATA["streets"])
district, layers, footprints = GROUND.district, GROUND.layers, GROUND.footprints
patch, surface = GROUND.patch, GROUND.surface
GRID, sh, np, WALK = public.GRID, public.sh, public.np, public.WALK


from .street import Streets
from .yards import Yards


def planting():
    from . import pplants

    return pplants.lawns()


STREET = Streets(DATA, GROUND, planting)
COURT = Yards(STREET)
frame, walks, lawns = STREET.frame, STREET.walks, STREET.lawns
yards, markings = COURT.yards, COURT.markings
OUT = STREET.out


@cache
def gardens_build():
    return gardens.planter(GROUND, DATA["source"])


def placements():
    return STREET.placements() + COURT.placements() + gardens_build()[0]


def geometry():
    return STREET.geometry() | COURT.geometry() | gardens_build()[1]
