"""Contemporary three-storey rows around the FM lawn."""

from . import fmpublic
from .beatson import Rows

RUNS = (
    ((-1, 0), (2309007, 2309014, 2309021, 2309026, 2309033, 2309037)),
    ((1, 0), (2309042, 2309045, 2309053, 2309062, 2309072, 2309082)),
    ((0, -1), (2308972, 2308984, 2308996, 2309004, 2309011, 2309019, 2309024, 2309029)),
)
# These narrow eave strips correspond to the upper bays or decks.
STRIPS = (
    2308974,
    2308987,
    2308999,
    2309006,
    2309008,
    2309013,
    2309016,
    2309020,
    2309022,
    2309025,
    2309027,
    2309030,
    2309031,
    2309034,
    2309035,
    2309038,
    2309043,
    2309048,
    2309056,
    2309064,
)
group = Rows("FM", fmpublic, RUNS, solar=(2309007, 2308996))
REGIONAL = group.ids + STRIPS
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
