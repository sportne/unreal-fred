"""Block JO in the western and northern residential expansion."""

from . import jopublic
from .districtfronts import (
    District,
    secondary,
)
from .fronts import Design

PROTECTED = ()
PORCHES = {}
PLANS = {
    **secondary((), aligned=True),
    2320470: Design(
        "Sash",
        1,
        1,
        1,
        0,
        "Zinc",
        align=0,
        pitch=0.232,
        raise_eave=-0.287,
        extra={2: (1, None)},
    ),
}

group = District("JO", jopublic, PLANS, porches=PORCHES, protected=PROTECTED)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
