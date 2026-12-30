"""Attached rows. Small strips on the lane side become decks over garages."""

from . import hwpublic
from .beatson import Rows

RUNS = (
    ((0, -1), (2308352, 2308355, 2308353, 2308358, 2308361, 2308366)),
    ((0, -1), (2308369, 2308379, 2308374, 2308381)),
    ((0, 1), (2308450, 2308456, 2308454, 2308462, 2308459, 2308464, 2308463)),
    ((0, 1), (2308473, 2308479, 2308477, 2308484, 2308483, 2308488, 2308486)),
)
STRIPS = (
    2308309,
    2308311,
    2308312,
    2308313,
    2308315,
    2308321,
    2308322,
    2308324,
    2308326,
    2308327,
    2308466,
    2308471,
    2308472,
    2308475,
    2308476,
    2308478,
    2308482,
    2308490,
    2308493,
    2308494,
    2308495,
    2308498,
    2308501,
    2308504,
)
group = Rows("HW", hwpublic, RUNS, solar=(2308352, 2308355, 2308353), uphill=True)
REGIONAL = group.ids + STRIPS
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
