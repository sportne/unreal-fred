"""Block DY near Pelham."""

from . import dypublic
from .districtfronts import (
    District,
    house,
    secondary,
    solar_bank,
)
from .fronts import BUFF, CREAM, MIST, c
from .westfronts import walls

PROTECTED = (2321151, 2321253)
PORCHES = {2321242: (3, 4, "Zinc"), 2321276: (3, 4, "Zinc")}
PLANS = {
    **secondary(
        (
            2321127,
            2321130,
            2321135,
            2321141,
            2321146,
            2321149,
            2321163,
            2321166,
            2321168,
            2321172,
            2321173,
            2321177,
            2321180,
            2321181,
            2321183,
            2321184,
            2321186,
            2321188,
            2321190,
            2321191,
            2321192,
            2321196,
            2321199,
            2321202,
            2321203,
            2321208,
            2321218,
            2321224,
            2321233,
            2321237,
            2321246,
            2321257,
            2321260,
            2321270,
        )
    ),
    2321120: house(0, MIST, align=1, stories=1),
    2321126: house(0, "Whitewash", align=1, stories=1),
    2321132: house(0, CREAM, align=3, stories=1),
    2321138: house(0, "Whitewash", align=1, stories=1),
    2321140: house(1, CREAM, align=1, cross=True),
    2321148: house(3, MIST, align=3, cross=True),
    2321157: house(0, "Whitewash", align=3, stories=1),
    2321160: house(1, "Whitewash", align=1, fold="hip"),
    2321164: house(3, MIST, align=3, cross=True),
    2321167: house(0, "Whitewash", align=1, stories=1),
    2321171: house(5, BUFF, align=5, cross=True),
    2321175: house(0, CREAM, align=1, stories=1),
    2321179: house(3, "Whitewash", bays=1, align=3, stories=1),
    2321195: house(11, c.BRICK, align=11, fold="hip"),
    2321201: house(2, "Whitewash", align=2, fold="hip", extra={1: (5, None)}),
    2321210: house(11, CREAM, align=11, cross=True),
    2321216: house(2, "Whitewash", align=2, cross=True, stories=1),
    2321220: house(11, MIST, align=11, cross=True),
    2321229: house(4, BUFF, align=4, cross=True, stories=1),
    2321235: house(7, "Whitewash", align=7, bays=1, extra={9: (2, None)}),
    2321239: house(2, "Whitewash", align=2, fold="hip", stories=1),
    2321240: house(5, BUFF, align=5, cross=True),
    2321254: house(3, MIST, align=3),
    2321261: house(3, CREAM, align=3, fold="hip"),
    2321262: house(4, "Whitewash", align=3),
    2321274: house(3, "Whitewash", align=3, fold="hip"),
}


class Pelham(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i in (2321167, 2321254):
            solar_bank(
                mesh,
                key,
                self.site(i),
                d,
                z,
                8 if i == 2321167 else 5,
                2,
                (1,) if i == 2321167 else (-1,),
            )

        return mesh, panels


group = Pelham(
    "DY",
    dypublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(
        2321126,
        2321140,
        2321148,
        2321160,
        2321164,
        2321171,
        2321210,
        2321216,
        2321220,
        2321261,
    ),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
