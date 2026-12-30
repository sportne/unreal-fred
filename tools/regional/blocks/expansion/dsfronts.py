"""Block DS around Cobblestone."""

from . import dspublic
from .cobblestone import Cobblestone, apartment
from .districtfronts import (
    secondary,
)

PROTECTED = ()
PORCHES = {}
PLANS = {
    **secondary(()),
    2309211: apartment(2309211),
    2315735: apartment(2315735),
    2315757: apartment(2315757),
}

group = Cobblestone("DS", dspublic, PLANS, porches=PORCHES, protected=PROTECTED)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
