"""Attached rows. Small strips on the lane side become decks over garages."""

from . import iupublic
from .beatson import Rows

RUNS = (
    ((1, 0), (2309102, 2309105, 2309109, 2309113, 2309117, 2309123, 2309128, 2309133)),
    ((0, 1), (2309127, 2309132, 2309139, 2309142, 2309147)),
    ((0, -1), (2309144, 2309150, 2309152, 2309156, 2309158)),
    ((0, -1), (2309163, 2309166, 2309169, 2309172, 2309175, 2309177, 2309181)),
)
STRIPS = (
    2309104,
    2309106,
    2309111,
    2309115,
    2309120,
    2309125,
    2309130,
    2309131,
    2309134,
    2309136,
    2309138,
    2309140,
    2309141,
    2309143,
    2309145,
    2309148,
    2309149,
    2309153,
    2309160,
    2309161,
    2309162,
    2309165,
    2309168,
    2309171,
    2309174,
)
group = Rows(
    "IU",
    iupublic,
    RUNS,
    uphill=True,
    smooth_paint=True,
    uphill_bays={2309102: 4.945, 2309181: 1.705},
    entries={2309181: 0.693},
    corners={
        2309102: (0, 4, 5, 6),
        2309117: (0, 3, 4, 5),
        2309128: (0, 4, 5, 6),
        2309127: (0, 1, 4, 5),
        2309139: (0, 1, 4, 5),
        2309144: (0, 1, 2, 3),
        2309152: (2, 3, 4, 5),
        2309163: (2, 3, 4, 5),
        2309175: (0, 1, 2, 3),
    },
)
REGIONAL = group.ids + STRIPS
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
