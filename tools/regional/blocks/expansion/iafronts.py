"""Block IA in the western and northern residential expansion."""

from dataclasses import replace

from . import iapublic
from .districtfronts import (
    house,
    secondary,
)
from .fronts import BUFF, CREAM, Design

PROTECTED = ()
PORCHES = {
    2315712: (0, 0, "Zinc"),
    2315714: (0, 0, "Zinc"),
    2315716: (0, 0, "Zinc"),
    2315718: (0, 0, "Zinc"),
    2315725: (0, 0, "Zinc"),
    2315728: (0, 0, "Zinc"),
    2315731: (0, 0, "Zinc"),
    2315754: (0, 0, "Zinc"),
    2315755: (0, 0, "Zinc"),
    2315760: (0, 0, "Zinc"),
    2315779: (0, 0, "Zinc"),
    2315989: (0, 0, "Zinc"),
    2315991: (0, 0, "Zinc"),
    2315996: (0, 0, "Zinc"),
    2315998: (0, 0, "Zinc"),
    2316000: (0, 0, "Zinc"),
    2316002: (0, 0, "Zinc"),
    2316003: (0, 0, "Zinc"),
    2316004: (0, 0, "Zinc"),
    2316008: (0, 0, "Zinc"),
    2316010: (0, 0, "Zinc"),
    2316015: (0, 0, "Zinc"),
    2316016: (0, 0, "Zinc"),
    2316017: (0, 0, "Zinc"),
    2316018: (0, 0, "Zinc"),
    2316019: (0, 0, "Zinc"),
    2316021: (0, 0, "Zinc"),
    2316023: (0, 0, "Zinc"),
    2316025: (0, 0, "Zinc"),
    2316027: (0, 0, "Zinc"),
    2316028: (0, 0, "Zinc"),
    2316034: (0, 0, "Zinc"),
    2316038: (0, 0, "Zinc"),
    2316039: (0, 0, "Zinc"),
    2316041: (0, 0, "Zinc"),
    2316044: (0, 0, "Zinc"),
    2316049: (0, 0, "Zinc"),
    2316056: (0, 0, "Zinc"),
    2316068: (0, 0, "Zinc"),
    2316071: (0, 0, "Zinc"),
    2316077: (0, 0, "Zinc"),
    2316100: (0, 0, "Zinc"),
    2316105: (0, 0, "Zinc"),
    2316113: (0, 0, "Zinc"),
    2316136: (0, 0, "Zinc"),
}
from .carolinefronts import Caroline, paired

PLANS = {
    **secondary(
        (
            2315721,
            2315723,
            2315724,
            2315785,
        ),
        aligned=True,
    ),
    2315720: paired(3),
    # Estimate court entries below the three little roofs (2315725,
    # 2315728 and 2315731). Keep both garden-side entrances in place.
    2315732: replace(paired(0), extra={3: (11, (2, 5, 8))}),
    2315763: house(5, "Whitewash", bays=3, stories=1, align=5),
    2315768: paired(2),
    2315993: paired(3),
    2315999: house(2, CREAM, stories=1, align=2),
    2316001: Design("Whitewash", 1, 2, 3, None, "Tar"),
    2316005: paired(3),
    2316009: paired(0, 10, 1.41),
    2316011: Design(BUFF, 1, 2, 5, 2, "Zinc", align=6),
    2316031: paired(3),
    2316032: paired(1, 6),
    2316037: paired(1, 6),
    2316055: paired(2, 6),
    2316091: paired(3),
    2316121: paired(0),
    2316140: paired(1),
}

group = Caroline("IA", iapublic, PLANS, porches=PORCHES, protected=PROTECTED)
# Four small outlines cross the Princess Anne walk and 2315729 sits in
# the entrance aisle of the parking court. The January oblique does not
# establish buildings here. Cut the original spans from this preview too.
REMOVED = (2315729, 2316060, 2316070, 2316079, 2316086)
REGIONAL = group.ids + REMOVED
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
