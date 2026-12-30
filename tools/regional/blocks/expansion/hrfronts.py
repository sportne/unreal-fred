"""Block HR in the western and northern residential expansion."""

from . import hrpublic
from .districtfronts import (
    District,
    house,
    secondary,
)
from .fronts import BUFF, CREAM, MIST, Design, c

PROTECTED = (2322327, 2322335)
PORCHES = {}
PLANS = {
    **secondary((2322312,), aligned=True),
    2322308: house(1, "Whitewash", align=1, stories=1, bays=7),
    2322314: house(2, BUFF, align=5, stories=1, bays=1),
    2322316: house(1, MIST, align=0, stories=1),
    2322326: house(1, c.BRICK, align=1, bays=5, fold="hip"),
    2322331: Design(CREAM, 1, 2, 2, 1, "Tar", raise_eave=0.423),
    2322336: house(2, MIST, align=3, stories=1),
    2322340: Design(BUFF, 1, 7, 2, None, c.SLATE, align=7),
    2322344: Design(BUFF, 1, 2, 2, 1, "Tar", raise_eave=0.68),
    2322353: house(0, CREAM, align=0, stories=1),
    2322360: house(4, "Whitewash", align=0, stories=1),
    2322372: house(0, MIST, align=0, stories=1),
    2322382: Design("Limewash", 1, 2, 4, None, "Zinc", align=0),
    2322384: house(4, CREAM, align=3, stories=1),
    2322390: Design(c.BRICK, 1, 0, 7, 3, "Tar", workshop=True, raise_eave=1.212),
}

group = District("HR", hrpublic, PLANS, porches=PORCHES, protected=PROTECTED)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
