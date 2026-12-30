"""Block JM in the western and northern residential expansion."""

from . import jmpublic
from .districtfronts import (
    District,
    house,
    secondary,
)
from .fronts import BUFF, c

PROTECTED = ()
PORCHES = {}
PLANS = {
    **secondary((), aligned=True),
    2307056: house(
        7,
        BUFF,
        c.SLATE,
        3,
        1,
        storefront=True,
        shutters=False,
        align=14,
        pitch=0.391,
        fold=3,
        raise_eave=0.324,
        extra={3: (3, None), 11: (3, None)},
    ),
}

group = District("JM", jmpublic, PLANS, porches=PORCHES, protected=PROTECTED)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
