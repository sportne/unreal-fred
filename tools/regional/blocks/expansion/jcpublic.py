"""Public surfaces and furnishings for block JC."""

from functools import cache

from . import public
from .street_group import block

globals().update(block("JC"))

_basin = DATA["pools"]["JC_Basin"]
_apron = sh.Polygon(_basin["apron"])
_yards, _placements, _geometry = yards, placements, geometry


@cache
def yards():
    # Use the whole court to mask the lawn, then cut out the basin and
    # graded surround before the ordinary paving is laid.
    plans = _yards().copy()
    if not plans["JC_Terrace"].contains(_apron):
        raise ValueError("Pool apron beyond paved court")
    plans["JC_Terrace"] -= _apron
    return plans


COURT.yards = yards


@cache
def _surround():
    surface = public.Surface(
        "JC_Apron",
        "pool terrace",
        DATA["source"] + " Estimated concrete apron and downhill retaining edge.",
        GROUND,
    )
    # Clip to the actual ground triangles. Short runs keep the change of
    # slope local at the uphill corner where the paving reaches deck level.
    ring = _apron - sh.Polygon(_basin["terrace"])
    x0, y0, x1, y1 = ring.bounds
    for x in np.arange(x0, x1, 1.5):
        for y in np.arange(y0, y1, 1.5):
            cell = ring & sh.box(x, y, x + 1.5, y + 1.5)
            for uv, xy, z in public._pieces(GROUND, cell, ["ground"]):
                # Meet the court at grade. Keep a small step under the
                # projecting coping and expose more stone beside the shed.
                run = sh.distance(sh.points(uv), _apron.boundary)
                z += public.kit.LIFT
                z += np.clip(_basin["deck"] - 0.105 - z, 0, 0.13 * run)
                surface.add(public.FORMED, np.dstack((xy, z)), uv)
    actors, meshes = [], {}
    surface.emit(actors, meshes)
    return actors, meshes


def placements():
    return _placements() + _surround()[0]


def geometry():
    return _geometry() | _surround()[1]
