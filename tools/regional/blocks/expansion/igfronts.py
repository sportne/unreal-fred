"""Block IG in the western and northern residential expansion."""

from . import igpublic
from .districtfronts import (
    secondary,
)

PROTECTED = ()
PORCHES = {}
from .cobblestone import Cobblestone, apartment

PLANS = {
    **secondary((), aligned=True),
    2315711: apartment(2315711),
    2315727: apartment(2315727),
    2315734: apartment(2315734),
}

group = Cobblestone("IG", igpublic, PLANS, porches=PORCHES, protected=PROTECTED)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
