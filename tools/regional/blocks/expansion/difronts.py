"""Block DI near Sunken Road."""

from . import dipublic
from .districtfronts import (
    District,
    house,
    secondary,
    solar_bank,
)
from .fronts import BUFF, CREAM, MIST, Design, c
from .nfronts import porch
from .westfronts import canopy, walls

PROTECTED = ()
PORCHES = {
    2310477: (0, 4, "Zinc"),
    2310502: (0, 2, "Zinc"),
    2310525: (0, 4, "Zinc"),
    2310544: (2, 4, "Zinc"),
}
PLANS = {
    **secondary(
        (
            2310469,
            2310478,
            2310482,
            2310485,
            2310493,
            2310496,
            2310499,
            2310503,
            2310518,
            2310519,
            2310521,
            2310523,
            2310529,
            2310531,
            2310538,
            2310542,
            2310549,
            2310553,
            2310559,
            2310569,
            2310570,
            2310574,
            2310580,
            2310584,
            2310591,
            2310594,
            2310595,
            2310599,
        )
    ),
    2310470: house(1, BUFF, align=1, cross=True, bays=5),
    2310484: house(0, MIST, align=0, stories=1),
    2310495: house(
        3, CREAM, align=3, fold="hip", bays=5, extra={4: (2, None), 6: (2, None)}
    ),
    2310506: Design("InfillBrick", 1, 1, 2, None, "PortWine", align=1),
    2310507: house(8, BUFF, align=8, cross=True),
    2310515: house(
        3,
        "Whitewash",
        align=3,
        fold="hip",
        extra={
            0: (3, None),
            2: (2, None),
            5: (3, None),
            6: (5, None),
            9: (5, None),
            12: (4, None),
        },
    ),
    2310527: Design(c.BRICK, 1, 0, 2, None, "PortWine", align=0),
    2310532: house(4, "Whitewash", align=4, fold="hip"),
    2310539: house(0, CREAM, align=0, stories=1, cross=True),
    2310543: house(2, CREAM, align=2, fold="hip"),
    2310554: house(0, c.BRICK, align=1, stories=1, extra={1: (6, None)}),
    2310560: house(4, MIST, align=1, stories=1, pitch=0.351, extra={2: (1, None)}),
    2310578: house(
        2, CREAM, align=2, fold="hip", extra={0: (2, None), 4: (2, None), 11: (5, 2)}
    ),
    2310581: house(
        12, BUFF, align=12, cross=True, extra={10: (1, None), 14: (1, None)}
    ),
    2310600: house(8, "Whitewash", align=8, stories=1, cross=True),
    2310605: house(7, c.BRICK, align=7, bays=9, extra={4: (2, None)}),
}


class Sunken(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i == 2310470:
            porch(mesh, p, 1.603, z - 3.739, 6, "Zinc", ground=dipublic)
        if i == 2310578:
            q = walls(self.site(i))[11]
            x = q.w / 2
            canopy(mesh, q, self.grade(q, x) + 2.78, "Zinc", 1.12, x - 1.41, x + 1.41)
        if i == 2310560:
            solar_bank(mesh, key, self.site(i), d, z, 9)

        return mesh, panels


group = Sunken(
    "DI",
    dipublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2310507, 2310532, 2310581, 2310600),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
