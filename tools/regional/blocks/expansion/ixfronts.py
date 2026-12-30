"""Block IX in the western and northern residential expansion."""

from . import ixpublic
from .districtfronts import (
    District,
    house,
    secondary,
)
from .fronts import BUFF, CREAM, MIST, c

PROTECTED = ()
PORCHES = {
    2315491: (0, 2, "Zinc"),
    2315500: (0, 2, "Zinc"),
    2315535: (2, 2, "Zinc"),
    2315553: (2, 2, "Zinc"),
    2315600: (2, 2, "Zinc"),
    2315610: (0, 2, "Zinc"),
    2315617: (0, 2, "Zinc"),
    2315647: (2, 4, "Zinc"),
}
from .fronts import PAINT

ASH = PAINT + "SoAsh_03f2c62ad6868ce5"
PLANS = {
    **secondary(
        (
            2315509,
            2315541,
            2315549,
            2315552,
            2315556,
            2315574,
            2315631,
            2315671,
            2315676,
            2315689,
        ),
        aligned=True,
    ),
    2315460: house(1, BUFF, c.SLATE, 3, 1, align=0),
    2315482: house(1, "InfillBrick", "Tar", 5, 2, extra={4: (5, None)}, cover=True),
    2315494: house(0, "Whitewash", ASH, 2, 2, align=3, door=0),
    2315502: house(0, BUFF, c.SLATE, 2, 2, align=1, door=1),
    2315511: house(0, MIST, c.SLATE, 3, 2, align=1, cover=True),
    2315536: house(0, "Limewash", ASH, 3, 2, align=1, cover=True),
    2315555: house(0, CREAM, c.SLATE, 3, 2, align=1),
    2315544: house(2, MIST, "Zinc", 2, 1, align=1),
    2315562: house(2, "Limewash", c.SLATE, 1, 1, align=1),
    2315581: house(2, CREAM, ASH, 2, 2, align=1, door=0, cover=True),
    2315593: house(2, "Whitewash", c.SLATE, 2, 2, align=3, door=1, cover=True),
    2315602: house(2, BUFF, ASH, 2, 2, align=1, door=0),
    2315616: house(2, "Limewash", c.SLATE, 3, 2, align=2, cover=True),
    2315619: house(0, c.BRICK, "Zinc", 3, 2, align=0, gable=4.598),
    2315627: house(2, BUFF, ASH, 3, 1, align=2),
    2315628: house(0, CREAM, ASH, 3, 1, align=1, cover=True),
    2315646: house(2, "Limewash", c.SLATE, 3, 2, align=2),
    2315669: house(0, c.BRICK, "Zinc", 3, 1, align=1, gable=4.491, cover=True),
    2315683: house(3, "Whitewash", c.SLATE, 3, 2, align=3, cover=True),
    2315690: house(9, CREAM, ASH, 3, 1, align=9, fold="hip", cover=True),
}

group = District("IX", ixpublic, PLANS, porches=PORCHES, protected=PROTECTED)
POOL = (2315561,)
REGIONAL = group.ids + POOL
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
