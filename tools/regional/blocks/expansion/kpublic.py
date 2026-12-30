"""Block K street, lot and crossing group."""

import json
from functools import cache

from . import pool, public
from .street import Streets
from .yards import Yards

DATA = json.loads((public.HERE / "kstreet.json").read_bytes())
GROUND = public.Ground(DATA["streets"])
district, layers, footprints = GROUND.district, GROUND.layers, GROUND.footprints
patch, surface = GROUND.patch, GROUND.surface
GRID, sh, np, WALK = public.GRID, public.sh, public.np, public.WALK


def planting():
    from . import kplants

    return kplants.lawns()


STREET = Streets(DATA, GROUND, planting)
COURT = Yards(STREET)
frame, walks, lawns = STREET.frame, STREET.walks, STREET.lawns
yards, markings = COURT.yards, COURT.markings
OUT = STREET.out


@cache
def pool_terrace():
    return pool.build(GROUND, DATA["source"])


def placements():
    return STREET.placements() + COURT.placements() + pool_terrace()[0]


def geometry():
    return STREET.geometry() | COURT.geometry() | pool_terrace()[1]
