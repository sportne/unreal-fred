"""Block EV near Germania."""

from . import evpublic
from .districtfronts import (
    District,
    house,
    secondary,
)
from .fronts import CREAM, MIST, Design, c

PROTECTED = ()
PORCHES = {2322036: (2, 2, "Zinc"), 2322039: (2, 2, "Zinc"), 2322017: (0, 2, "Zinc")}
PLANS = {
    **secondary((2322002, 2322006, 2322009, 2322010, 2322014, 2322021, 2322022)),
    2321999: Design(
        c.BRICK, 1, 0, 3, 1, "Tar", extra={1: (3, 1)}, storefront=True, raise_eave=0.41
    ),
    2322005: house(1, "Whitewash", align=0, bays=1, extra={3: (1, None)}, stories=1),
    2322016: house(4, "Whitewash", align=4, stories=1),
    2322023: house(8, CREAM, align=8, fold="hip", stories=1),
    2322027: house(4, MIST, align=7, bays=1, stories=1),
    2322031: house(6, MIST, align=3, bays=1, stories=1),
    2322035: house(4, CREAM, align=5, bays=1, stories=1),
    2322037: house(2, "Whitewash", align=3, stories=1),
}

group = District(
    "EV",
    evpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2322016, 2322023),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
