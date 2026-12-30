"""Block BP near Frederick and Lafayette."""

from . import bppublic
from .districtfronts import District, house, secondary
from .fronts import BUFF, CREAM, MIST, Design

PROTECTED = (2316354,)
PORCHES = {
    2316221: (1, 2, "Zinc"),
    2316242: (1, 2, "Zinc"),
    2316417: (3, 2, "Zinc"),
    2316396: (1, 2, "Zinc"),
}
PLANS = {
    **secondary(
        (
            2316265,
            2316284,
            2316315,
            2316340,
            2316347,
            2316365,
            2316377,
            2316384,
            2316393,
            2316408,
            2316413,
            2316421,
            2316433,
            2316448,
            2316500,
            2316505,
            2316545,
        )
    ),
    2316229: house(0, CREAM, bays=5, fold="hip", align=0, extra={1: (3, 1)}),
    2316245: house(3, "Whitewash", align=3, cross=True),
    2316268: house(3, CREAM, align=3, cross=True),
    2316299: house(0, MIST, align=0, cross=True),
    2316316: house(0, "Whitewash", align=0, cross=True),
    2316325: Design(BUFF, 1, 1, 5, 2, "Membrane", ribbon=True, raise_eave=0.446),
    2316343: house(0, CREAM, align=0, fold="hip"),
    2316348: house(5, "Whitewash", align=5, fold="hip"),
    2316362: house(3, CREAM, "Zinc", stories=1, align=3),
    2316388: house(3, MIST, align=3, bays=2, cross=True),
    2316398: house(3, MIST, align=3, bays=2, cross=True),
    2316402: house(11, CREAM, "Zinc", align=11, cross=True),
    2316412: house(5, "Whitewash", "Zinc", align=5, cross=True),
    2316430: house(5, CREAM, "Zinc", align=5, cross=True),
    2316441: house(3, "Whitewash", "Zinc", align=3, cross=True),
    2316446: Design(
        "Ivory",
        1,
        3,
        3,
        1,
        "Membrane",
        garage=True,
        raise_eave=0.822,
        extra={0: (5, 2)},
    ),
    2316454: Design("Limewash", 1, 8, 5, 2, "Tar", ribbon=True, raise_eave=0.776),
    2316492: Design(
        "Limewash",
        1,
        4,
        2,
        1,
        "Tar",
        ribbon=True,
        extra={5: (2, None)},
        raise_eave=0.622,
    ),
    2316533: Design(
        "Whitewash",
        1,
        1,
        5,
        2,
        "Zinc",
        garage=True,
        align=1,
        pitch=0.261,
        service_finish="Mahogany",
        extra={2: (5, 2)},
        raise_eave=1.333,
    ),
    2316535: Design(
        "Whitewash",
        1,
        3,
        1,
        None,
        "pale",
        garage=True,
        align=3,
        cross=True,
        pitch=0.273,
    ),
    2316559: Design(
        "Whitewash",
        1,
        9,
        5,
        2,
        "pale",
        garage=True,
        align=9,
        cross=True,
        fold=2,
        pitch=0.317,
        raise_eave=1.763,
        extra={2: (5, None)},
    ),
    2316591: Design(
        "Whitewash",
        1,
        5,
        5,
        2,
        "pale",
        garage=True,
        align=5,
        cross=True,
        fold=2,
        pitch=0.314,
        raise_eave=1.898,
        extra={4: (9, 4)},
    ),
}

group = District(
    "BP",
    bppublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2316348, 2316388, 2316398, 2316402, 2316430, 2316441),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
