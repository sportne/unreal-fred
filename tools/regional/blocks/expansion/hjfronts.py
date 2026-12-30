"""Attached rows. Small strips on the lane side become decks over garages."""

from . import hjpublic
from .beatson import Rows

RUNS = (
    ((1, 0), (2308304, 2308317, 2308334, 2308349, 2308376, 2308394, 2308404, 2308428)),
    ((1, 0), (2308468, 2308499, 2308514, 2308535, 2308556, 2308573, 2308594)),
    ((-1, 0), (2308330, 2308343, 2308362, 2308391, 2308400, 2308413, 2308440, 2308451)),
    ((-1, 0), (2308509, 2308530, 2308553, 2308568, 2308588)),
)
STRIPS = (
    2308305,
    2308314,
    2308318,
    2308333,
    2308336,
    2308344,
    2308350,
    2308372,
    2308378,
    2308392,
    2308396,
    2308402,
    2308405,
    2308417,
    2308430,
    2308443,
    2308474,
    2308497,
    2308500,
    2308513,
    2308516,
    2308532,
    2308537,
    2308555,
    2308558,
    2308574,
    2308579,
    2308601,
)
group = Rows("HJ", hjpublic, RUNS, uphill=True)
REGIONAL = group.ids + STRIPS
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
