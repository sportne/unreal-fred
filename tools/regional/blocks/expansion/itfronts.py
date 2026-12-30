"""Attached rows. Small strips on the lane side become decks over garages."""

from . import itpublic
from .beatson import Rows

RUNS = (
    ((0, -1), (2308872, 2308879, 2308886, 2308894, 2308899, 2308905, 2308909)),
    ((-1, 0), (2308868, 2308883, 2308900, 2308915, 2308934)),
)
STRIPS = (
    2308858,
    2308863,
    2308874,
    2308877,
    2308882,
    2308890,
    2308893,
    2308896,
    2308902,
    2308907,
    2308908,
    2308913,
)
group = Rows(
    "IT", itpublic, RUNS, uphill=True, front_setback={0: 1.51}, smooth_paint=True
)
REGIONAL = group.ids + STRIPS
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
