"""Block EJ near Bunker."""

from . import ejpublic
from .districtfronts import (
    District,
    house,
    secondary,
)
from .fronts import BUFF, CREAM, MIST, Design

PROTECTED = (2320018, 2320855)
PORCHES = {
    2319994: (1, 2, "Zinc"),
    2320029: (2, 2, "Zinc"),
    2320846: (1, 2, "Zinc"),
    2320874: (3, 2, "Zinc"),
}
PLANS = {
    **secondary(
        (
            2319997,
            2320000,
            2320002,
            2320006,
            2320007,
            2320020,
            2320896,
            2320910,
        )
    ),
    2319991: Design("Whitewash", 1, 1, 1, 0, "Zinc", align=1, pitch=0.48),
    2319990: house(2, MIST, align=4, stories=1, bays=5),
    2319999: house(11, CREAM, align=6, stories=1, bays=2, extra={7: (2, None)}),
    2320004: house(
        9, "Whitewash", "sage", align=0, stories=1, bays=2, extra={7: (2, None)}
    ),
    2320011: house(11, BUFF, align=11, stories=1),
    2320019: Design("Whitewash", 1, 2, 3, None, "Zinc", align=2),
    2320028: house(6, CREAM, align=0, bays=2, stories=1),
    2320842: house(2, CREAM, align=2, stories=1),
    2320868: house(3, MIST, align=0, stories=1, bays=1),
    2320892: house(8, "Whitewash", align=13, bays=1, stories=1, fold="hip"),
    2320934: house(4, CREAM, align=4, bays=5, fold="hip", extra={3: (5, None)}),
    2320949: Design("Whitewash", 1, 2, 1, None, "Zinc", align=2, garage=True),
    2320959: house(3, BUFF, "sage", align=3, stories=1),
}

group = District(
    "EJ",
    ejpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2319990, 2320011, 2320842, 2320959),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
