"""Block JG in the western and northern residential expansion."""

from . import jgpublic
from .districtfronts import (
    District,
    secondary,
)

PROTECTED = ()
PORCHES = {}
PLANS = {
    **secondary((), aligned=True),
}

group = District("JG", jgpublic, PLANS, porches=PORCHES, protected=PROTECTED)
REMOVED = (2322024,)
REGIONAL = group.ids + REMOVED
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
