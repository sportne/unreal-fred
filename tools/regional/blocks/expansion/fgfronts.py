"""Block FG near College."""

from . import fgpublic
from .districtfronts import (
    District,
    house,
    secondary,
)
from .fronts import CREAM, MIST, Design, c

PROTECTED = (2310489, 2310512)
PORCHES = {2310476: (0, 2, "Zinc"), 2310483: (1, 2, "Zinc"), 2310492: (3, 2, "Zinc")}
PLANS = {
    **secondary(
        (
            2310443,
            2310449,
            2310451,
            2310454,
            2310458,
            2310467,
            2310497,
            2310501,
            2310530,
            2310536,
        )
    ),
    2310445: Design(
        c.BRICK, 2, 3, 5, 2, c.SLATE, align=3, extra={5: (5, 2), 0: (3, None)}
    ),
    2310447: house(3, "Whitewash", bays=2, align=0, stories=1, extra={1: (1, None)}),
    2310455: house(0, c.BRICK, align=0, stories=1),
    2310460: house(5, MIST, align=2),
    2310463: Design("Whitewash", 1, 1, 2, None, "Zinc", garage=True, align=0),
    2310468: house(0, "Whitewash", align=1, stories=1, extra={1: (5, None)}),
    2310471: Design("Whitewash", 1, 1, 2, None, "Zinc", garage=True, align=1),
    2310473: house(3, c.BRICK, align=4),
    2310479: house(3, "Whitewash", align=0, bays=2, extra={1: (1, None)}),
    2310481: house(2, MIST, align=2, extra={11: (3, None)}),
    2310486: house(2, CREAM, bays=3, align=2, fold="hip"),
    2310490: Design("Whitewash", 1, 1, 3, None, "Zinc", align=1),
    2310498: house(7, c.BRICK, align=7, stories=1),
    2310500: Design("Whitewash", 1, 3, 2, None, "Zinc", align=3),
    2310504: house(10, "Whitewash", align=10, fold="hip", extra={13: (3, None)}),
    2310505: house(16, MIST, align=13, stories=1),
    2310511: house(2, c.BRICK, align=2, stories=1),
    2310517: house(13, "Whitewash", align=2),
    2310524: house(4, "Whitewash", align=4),
    2310526: house(
        5,
        CREAM,
        c.LIB + "tan",
        align=5,
        stories=1,
        pitch=0.312,
        extra={3: (2, None), 7: (1, None)},
    ),
    2310556: house(
        13, "Whitewash", align=12, extra={11: (2, None), 4: (1, None), 8: (1, None)}
    ),
}

group = District(
    "FG",
    fgpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2310460, 2310473, 2310486, 2310498, 2310517, 2310524),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
