"""Block FU near William and Augustine."""

from . import fupublic
from .districtfronts import (
    District,
    dormer_row,
    house,
    secondary,
    solar_bank,
)
from .fronts import BUFF, CREAM, MIST, Design, c
from .nfronts import porch
from .westfronts import walls

PROTECTED = ()
PORCHES = {
    2308669: (1, 2, "Zinc"),
    2308678: (1, 4, "Zinc"),
    2309364: (1, 4, "Zinc"),
    2309365: (1, 4, "Zinc"),
    2309369: (1, 2, "Zinc"),
    2309395: (2, 2, "Zinc"),
}
PLANS = {
    **secondary(
        (
            2309362,
            2309368,
            2309372,
            2309374,
            2309375,
            2309376,
            2309377,
            2309380,
            2309384,
            2309386,
            2309389,
            2309396,
            2309397,
            2309398,
            2309403,
            2309414,
        ),
        aligned=True,
    ),
    2308670: house(1, BUFF, align=1),
    2308676: house(1, "Whitewash", align=0),
    2308680: house(
        5, CREAM, align=2, bays=1, extra={3: (1, None), 7: (1, None)}, stories=1
    ),
    2309370: house(5, CREAM, align=0),
    2309371: house(3, "Whitewash", c.LIB + "tan", align=3, pitch=0.571, stories=1),
    2309373: house(1, MIST, align=0),
    2309378: house(2, CREAM, align=1, stories=1),
    2309379: house(5, c.BRICK, c.LIB + "pale", align=2, bays=2, extra={3: (2, None)}),
    2309381: house(9, "Whitewash", align=4),
    2309385: house(5, CREAM, c.LIB + "tan", align=0),
    2309387: Design("Whitewash", 1, 2, 2, None, "Zinc", garage=True, align=4),
    2309393: house(5, "Whitewash", align=4, bays=2),
    2309394: house(10, CREAM, align=11, stories=1),
    2309399: house(5, CREAM, c.LIB + "tan", align=2),
    2309404: house(2, "Whitewash", align=1, bays=1, extra={4: (2, None)}, stories=1),
    2309405: house(5, "Whitewash", align=4),
    2309423: house(5, CREAM, align=5, pitch=0.529, stories=1),
}


class Stafford(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i in (2309371, 2309423):
            dormer_row(mesh, self.site(i), d, z, 2 if i == 2309371 else 1, 0.757)
        if i == 2309423:
            porch(mesh, p, 1.816, z - 0.504, 4, "Sash", ground=fupublic)
        if i == 2309393:
            solar_bank(mesh, key, self.site(i), d, z, 4, 1)

        return mesh, panels


group = Stafford(
    "FU",
    fupublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2308670, 2309370, 2309378, 2309385, 2309399, 2309405),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
