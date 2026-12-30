"""Block GB near William and Augustine."""

from . import gbpublic
from .districtfronts import (
    District,
    house,
    secondary,
)
from .fronts import BUFF, CREAM, MIST, Design, c

PROTECTED = ()
PORCHES = {
    2310399: (2, 2, "Zinc"),
    2310439: (3, 2, "Zinc"),
    2310383: (3, 2, "Zinc"),
    2310426: (1, 2, "Zinc"),
}
PLANS = {
    **secondary(
        (
            2307459,
            2307461,
            2307464,
            2307465,
            2307466,
            2310365,
            2310366,
            2310385,
            2310393,
            2310400,
            2310407,
            2310435,
            2310441,
        ),
        aligned=True,
    ),
    2307458: house(1, c.BRICK, align=1, fold="hip", extra={3: (2, None)}),
    2307463: house(5, CREAM, align=0, bays=1, extra={3: (1, None), 7: (1, None)}),
    2307467: Design(
        c.BRICK,
        2,
        9,
        7,
        (1, 5),
        c.SLATE,
        align=9,
        fold="hip",
        extra={5: (6, None), 0: (2, None)},
    ),
    2307468: house(5, CREAM, align=0, extra={7: (1, None)}),
    2307471: house(3, c.BRICK, align=2, extra={5: (1, None)}, stories=1),
    2310363: house(1, "Whitewash", align=1, fold="hip"),
    2310374: house(5, MIST, align=6),
    2310382: house(3, CREAM, align=0, bays=2, extra={5: (1, None)}, stories=1),
    2310388: house(7, "Whitewash", align=0, bays=1, extra={1: (1, None)}),
    2310401: house(2, c.BRICK, align=2, stories=1),
    2310406: Design("Whitewash", 1, 3, 2, None, "Zinc", align=3, garage=True),
    2310418: house(2, CREAM, align=2, stories=1),
    2310419: house(8, MIST, align=3, bays=1, extra={4: (1, None)}),
    2310423: Design("Whitewash", 1, 0, 4, None, c.SLATE, align=0),
    2310430: house(7, BUFF, align=0, extra={5: (1, None)}),
    2310438: house(5, c.BRICK, align=5, fold="hip"),
    2310444: house(2, CREAM, align=1, stories=1),
    2310459: house(7, CREAM, align=7, fold="hip", extra={9: (2, None), 6: (3, None)}),
}

group = District(
    "GB",
    gbpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2307458, 2307468, 2310363, 2310374, 2310401, 2310430, 2310444),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
