"""Block DF near Sunken Road."""

from . import dfpublic
from .districtfronts import (
    District,
    dormer_row,
    house,
    secondary,
    solar_bank,
)
from .fronts import BLUE, BUFF, CREAM, MIST, c
from .nfronts import porch
from .westfronts import walls

PROTECTED = ()
PORCHES = {2312021: (1, 4, "Zinc"), 2312060: (1, 2, "Zinc"), 2312108: (1, 4, "Sash")}
PLANS = {
    **secondary(
        (
            2312032,
            2312036,
            2312037,
            2312047,
            2312048,
            2312056,
            2312061,
            2312065,
            2312066,
            2312068,
            2312074,
            2312075,
            2312076,
            2312081,
            2312083,
            2312086,
            2312087,
            2312090,
            2312094,
            2312096,
        )
    ),
    2312019: house(
        3, c.BRICK, "PortWine", align=3, cross=True, extra={5: (1, None), 2: (4, None)}
    ),
    2312022: house(0, BUFF, "PortWine", align=0, stories=1),
    2312029: house(0, c.BRICK, align=0, bays=2, stories=1),
    2312031: house(1, "Whitewash", "pale", align=1, bays=5, door=4),
    2312046: house(5, c.BRICK, align=5, pitch=0.425),
    2312052: house(1, c.BRICK, align=1, pitch=0.456),
    2312058: house(3, MIST, align=3, fold="hip", extra={0: (4, None)}),
    2312071: house(3, CREAM, align=3),
    2312073: house(7, MIST, align=7),
    2312079: house(5, BLUE, align=5, cross=True),
    2312088: house(9, MIST, align=9, bays=1, extra={7: (1, None), 11: (1, None)}),
    2312091: house(5, c.BRICK, align=5, bays=5, extra={6: (5, 2), 3: (1, None)}),
    2312099: house(9, "Whitewash", align=9, cross=True, pitch=0.609),
    2312105: house(
        12,
        "Whitewash",
        align=12,
        fold="hip",
        extra={10: (2, None), 14: (1, None)},
        bays=5,
    ),
    2312123: house(
        19,
        "Whitewash",
        align=19,
        fold="hip",
        bays=5,
        extra={27: (3, None), 12: (3, None), 11: (3, None)},
    ),
}


class Sunken(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i == 2312105:
            porch(mesh, p, 1.603, z - 3.739, 6, "Zinc", ground=dfpublic)
        if i == 2312052:
            dormer_row(mesh, self.site(i), d, z, 3, 0.998)
        if i in (2312071, 2312091):
            solar_bank(mesh, key, self.site(i), d, z, 6)

        return mesh, panels


group = Sunken(
    "DF",
    dfpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2312058, 2312073, 2312079, 2312099),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
