"""Contemporary three-storey rows around the FL lawn."""

from . import flpublic
from .beatson import Rows

RUNS = (
    ((-1, 0), (2309050, 2309059, 2309069, 2309081, 2309089, 2309095, 2309099)),
    ((0, -1), (2309075, 2309084, 2309091)),
)
# These narrow eave strips correspond to the upper bays or decks.
STRIPS = (
    2309039,
    2309046,
    2309054,
    2309057,
    2309063,
    2309065,
    2309074,
    2309076,
    2309086,
    2309093,
)
group = Rows("FL", flpublic, RUNS, solar=(2309081,))
REGIONAL = group.ids + STRIPS
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
