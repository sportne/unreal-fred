"""Block FE near College."""

from . import fepublic
from .districtfronts import (
    District,
    house,
    secondary,
)
from .fronts import BLUE, CREAM, MIST, Design, c

PROTECTED = (2310345,)
PORCHES = {
    2310251: (1, 2, "Zinc"),
    2310284: (3, 2, "Zinc"),
    2310295: (3, 2, "Zinc"),
    2310303: (3, 2, "Zinc"),
    2310320: (1, 3, "Zinc"),
}
PLANS = {
    **secondary(
        (
            2310273,
            2310274,
            2310277,
            2310279,
            2310281,
            2310285,
            2310286,
            2310289,
            2310293,
            2310298,
            2310299,
            2310300,
            2310306,
            2310313,
            2310328,
            2310332,
            2310333,
            2310367,
        )
    ),
    2309891: house(0, c.BRICK, align=0, fold="hip", extra={3: (2, None)}),
    2310254: house(3, "Whitewash", align=0, bays=2, extra={1: (1, None), 5: (1, None)}),
    2310261: Design("Whitewash", 1, 2, 2, None, "Zinc", garage=True, align=2),
    2310262: house(3, BLUE, align=3, fold="hip", bays=5, door=3),
    2310263: house(2, MIST, bays=5, align=2, extra={11: (3, None)}),
    2310268: Design("Whitewash", 1, 9, 3, None, "Zinc", align=9),
    2310280: house(0, CREAM, align=7, bays=2),
    2310283: house(1, "Whitewash", align=1, fold="hip"),
    2310290: Design("Whitewash", 1, 1, 2, None, "Zinc", garage=True, align=1),
    2310292: house(0, "Whitewash", align=0, fold="hip", extra={7: (3, None)}),
    2310301: house(1, c.BRICK, stories=1, bays=5, align=1, extra={3: (2, None)}),
    2310312: house(3, "Whitewash", align=3, stories=1),
    2310318: house(7, CREAM, align=0),
    2310326: Design(MIST, 1, 1, 3, None, "Zinc", align=1),
    2310327: house(9, c.BRICK, align=6, stories=1),
    2310334: Design(
        c.BRICK,
        2,
        14,
        2,
        0,
        c.SLATE,
        align=3,
        fold="hip",
        extra={3: (3, None), 7: (3, None), 8: (2, None), 20: (2, 1)},
    ),
    2310338: house(7, MIST, align=7, fold="hip", gable=4.76),
    2310342: house(3, "Whitewash", align=3, pitch=0.501),
    2310359: Design(
        CREAM,
        2,
        6,
        5,
        2,
        c.LIB + "tan",
        align=6,
        fold="hip",
        extra={3: (6, None), 18: (2, None), 22: (2, None)},
    ),
    2310376: house(6, "Whitewash", align=6, extra={9: (4, None)}),
}

group = District(
    "FE",
    fepublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2310254, 2310283, 2310301, 2310318, 2310338, 2310342),
)
POOL = (2310330,)
REGIONAL = group.ids + POOL
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
