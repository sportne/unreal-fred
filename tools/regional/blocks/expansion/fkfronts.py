"""Block FK south of Lafayette."""

from . import fkpublic
from .districtfronts import (
    District,
    house,
    secondary,
)

PROTECTED = ()
PORCHES = {}
PLANS = {
    **secondary(()),
    2309182: house(
        13,
        "Whitewash",
        align=10,
        stories=1,
        extra={10: (4, None), 16: (3, None)},
        pitch=0.384,
    ),
}

group = District("FK", fkpublic, PLANS, porches=PORCHES, protected=PROTECTED)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
