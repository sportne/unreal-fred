"""Block BM near Frederick and Lafayette."""

from . import bmpublic
from .districtfronts import District, secondary

PROTECTED = ()
PORCHES = {}
PLANS = {
    **secondary(()),
}

group = District("BM", bmpublic, PLANS, porches=PORCHES, protected=PROTECTED)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
