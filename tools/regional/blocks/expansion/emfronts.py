"""Block EM near Bunker."""

from . import empublic
from .districtfronts import (
    District,
    secondary,
)

PROTECTED = ()
PORCHES = {}
PLANS = {
    **secondary(()),
}

group = District("EM", empublic, PLANS, porches=PORCHES, protected=PROTECTED)
# March 26 open lot. Retain geographic inputs and omit the superseded mass.
REMOVED = (2321868,)
REGIONAL = group.ids + REMOVED
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
