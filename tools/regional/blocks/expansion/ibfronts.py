"""Block IB in the western and northern residential expansion."""

from . import ibpublic
from .districtfronts import (
    house,
    secondary,
)
from .fronts import BUFF, CREAM, MIST, PAINT, Design, c

PROTECTED = ()
PORCHES = {
    2316024: (0, 0, "Zinc"),
    2316029: (0, 0, "Zinc"),
    2316033: (0, 0, "Zinc"),
    2316042: (0, 0, "Zinc"),
    2316047: (0, 0, "Zinc"),
    2316048: (0, 0, "Zinc"),
    2316051: (0, 0, "Zinc"),
    2316053: (0, 0, "Zinc"),
    2316059: (0, 0, "Zinc"),
    2316062: (0, 0, "Zinc"),
    2316066: (0, 0, "Zinc"),
    2316073: (0, 0, "Zinc"),
    2316081: (0, 0, "Zinc"),
    2316083: (0, 0, "Zinc"),
    2316089: (0, 0, "Zinc"),
    2316093: (0, 0, "Zinc"),
    2316097: (0, 0, "Zinc"),
    2316101: (0, 0, "Zinc"),
    2316103: (0, 0, "Zinc"),
    2316104: (0, 0, "Zinc"),
    2316110: (0, 0, "Zinc"),
    2316112: (0, 0, "Zinc"),
    2316115: (0, 0, "Zinc"),
    2315994: (3, 2, "Zinc"),
    2316050: (0, 2, "Zinc"),
    2316057: (3, 2, "Zinc"),
    2316076: (2, 2, "Zinc"),
    2316084: (0, 2, "Zinc"),
    2316090: (4, 2, "Zinc"),
    2316096: (2, (0.25, 1.71), "Zinc"),
    2316120: (2, 2, "Zinc"),
    2316129: (2, 2, "Zinc"),
    2316134: (2, 2, "Zinc"),
    2316135: (0, 2, "Zinc"),
    2316143: (0, 2, "Zinc"),
    2316144: (2, 2, "Zinc"),
    2316149: (0, 2, "Zinc"),
    2316151: (2, 2, "Zinc"),
    2316163: (2, 2, "Zinc"),
    2316166: (3, 2, "Zinc"),
    2317569: (3, 2, "Zinc"),
    2317575: (3, 2, "Zinc"),
    2317577: (0, 2, "Zinc"),
    2317582: (2, 2, "Zinc"),
    2317590: (2, 2, "Zinc"),
}
from .carolinefronts import Caroline, paired

PLANS = {
    **secondary(
        (
            2316040,
            2316043,
            2316061,
            2316067,
            2316080,
            2316087,
            2316107,
            2316124,
            2316130,
            2316137,
            2316146,
            2316150,
            2317568,
            2317571,
            2317576,
            2317578,
            2317591,
        ),
        aligned=True,
    ),
    2315992: house(4, c.BRICK, leaf_width=0.835, align=5, fold="hip"),
    2316026: None,
    2316035: paired(3),
    2316052: house(2, "Whitewash", align=1),
    2316058: house(4, CREAM, align=1),
    2316069: paired(0),
    2316075: house(4, c.BRICK, align=5),
    2316092: house(4, CREAM, align=3),
    2316098: house(4, MIST, align=3),
    2316106: house(2, "Whitewash", align=1),
    2316109: paired(0),
    2316118: house(4, c.BRICK, align=3),
    2316127: house(2, BUFF, align=1),
    2316132: paired(1, 8),
    2316133: house(2, CREAM, align=1),
    2316148: house(0, MIST, align=1),
    2316154: house(6, c.BRICK, align=7, fold="hip"),
    2316155: Design("Whitewash", 1, 0, 1, None, "Zinc", align=0),
    2316156: house(0, CREAM, bays=1, align=3),
    2316161: house(0, BUFF, align=1),
    2316165: house(4, "Whitewash", align=7, door=2),
    2317567: house(0, "Whitewash", PAINT + "ReBrown_2bd4802a05e398c3", align=1),
    2317570: house(0, CREAM, align=0, stories=1),
    2317573: house(0, "Whitewash", PAINT + "ReBrown_2bd4802a05e398c3", align=1),
    2317574: house(8, c.BRICK, bays=5, align=8, fold="hip"),
    2317583: house(2, CREAM, align=1),
    2317589: house(4, "Whitewash", align=5),
    2317592: house(0, CREAM, align=11, stories=1),
    2317598: house(11, BUFF, align=22, fold="hip", extra={22: (7, 3)}),
}

group = Caroline("IB", ibpublic, PLANS, porches=PORCHES, protected=PROTECTED)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
