"""Block BS north of Amelia."""

from . import bspublic
from .districtfronts import District, secondary

PROTECTED = ()
PORCHES = {}
PLANS = {
    **secondary(()),
}

group = District("BS", bspublic, PLANS, porches=PORCHES, protected=PROTECTED)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
