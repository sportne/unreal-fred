"""Block FW near William and Augustine."""

from . import fwpublic
from .districtfronts import (
    District,
    house,
    secondary,
)
from .fronts import CREAM, MIST, Design, c

PROTECTED = ()
PORCHES = {
    2309567: (2, 2, "Zinc"),
    2309574: (1, 4, "Zinc"),
    2309613: (0, 4, "Zinc"),
    2309630: (0, 4, "Zinc"),
}
PLANS = {
    **secondary(
        (
            2309568,
            2309578,
            2309585,
            2309588,
            2309591,
            2309598,
            2309601,
            2309602,
            2309623,
        ),
        aligned=True,
    ),
    2309566: house(3, CREAM, align=3, fold="hip", extra={1: (2, None), 5: (1, None)}),
    2309572: house(0, "Whitewash", align=5, bays=2, extra={2: (2, None)}),
    2309575: house(3, c.BRICK, align=3, stories=1),
    2309581: house(0, MIST, align=0, fold="hip", stories=1),
    2309584: house(1, "Whitewash", align=0),
    2309589: house(1, CREAM, align=1, fold="hip"),
    2309594: house(2, "Whitewash", align=2, stories=1),
    2309595: Design("Whitewash", 1, 1, 1, None, "Zinc", garage=True, align=0),
    2309607: house(
        6, "Whitewash", align=6, fold="hip", extra={5: (3, None), 8: (1, None)}
    ),
    2309609: house(11, c.BRICK, align=11, extra={0: (2, None)}),
    2309618: house(2, CREAM, align=1, stories=1),
    2309619: house(
        9,
        c.BRICK,
        align=0,
        fold="hip",
        pitch=0.369,
        stories=1,
        bays=2,
        extra={7: (2, None), 13: (1, None)},
    ),
    2309624: house(8, MIST, align=8, bays=2),
    2309629: house(7, "Whitewash", c.LIB + "tan", align=7, fold="hip", gable=4.94),
    2309641: house(9, CREAM, align=9, fold="hip", extra={2: (2, None)}),
}

group = District(
    "FW",
    fwpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2309566, 2309581, 2309589, 2309594, 2309609, 2309629),
)
POOL = (2309604, 2309612)
REGIONAL = group.ids + POOL
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
