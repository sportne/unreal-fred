"""Block GA near William and Augustine."""

from . import gapublic
from .districtfronts import (
    District,
    dormer_row,
    house,
    secondary,
)
from .fronts import CREAM, MIST, Design, c
from .westfronts import walls

PROTECTED = ()
PORCHES = {
    2307453: (4, 2, "Zinc"),
    2310315: (3, 2, "Zinc"),
    2310324: (0, 2, "Zinc"),
    2310340: (0, 2, "Zinc"),
}
PLANS = {
    **secondary(
        (
            2309892,
            2310249,
            2310256,
            2310258,
            2310271,
            2310272,
            2310276,
            2310278,
            2310287,
            2310294,
            2310296,
            2310302,
            2310316,
        ),
        aligned=True,
    ),
    2307450: house(2, "Whitewash", align=3, stories=1),
    2307452: house(0, c.BRICK, align=0),
    2309896: house(1, CREAM, align=1, bays=5, stories=1),
    2310250: house(4, CREAM, align=5, bays=2, extra={0: (1, None)}),
    2310257: house(3, "Whitewash", align=8, bays=2, extra={5: (1, None), 7: (1, None)}),
    2310264: house(1, c.BRICK, align=1, pitch=0.677, stories=1),
    2310269: house(0, MIST, align=0, stories=1),
    2310275: house(1, CREAM, align=1, pitch=0.571, stories=1),
    2310288: house(5, MIST, align=5, extra={3: (1, None)}),
    2310305: Design("Limewash", 1, 1, 1, None, "Zinc", align=0, garage=True),
    2310307: Design("Whitewash", 1, 3, 2, None, "Zinc", align=3, garage=True),
    2310310: house(4, "Whitewash", align=4, extra={1: (2, None)}),
    2310311: house(7, CREAM, align=0, extra={5: (1, None)}),
    2310319: Design("Whitewash", 1, 3, 2, None, "Zinc", align=3),
    2310321: house(5, c.BRICK, align=5, pitch=0.621, stories=1),
    2310329: house(3, c.BRICK, c.LIB + "tan", align=0, extra={5: (1, None)}),
    2310331: house(4, CREAM, align=3, stories=1),
    2310337: house(5, MIST, align=4),
    2310344: house(4, "Whitewash", align=4, extra={6: (1, None)}),
    2310357: house(8, CREAM, align=0, bays=2),
}


class Stafford(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i in (2310264, 2310275, 2310321):
            dormer_row(mesh, self.site(i), d, z, 3 if i == 2310321 else 2, 0.751)

        return mesh, panels


group = Stafford(
    "GA",
    gapublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2307450, 2309896, 2310269, 2310288, 2310311, 2310337),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
