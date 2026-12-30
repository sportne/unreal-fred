"""Block FH near College."""

from . import fhpublic
from .districtfronts import (
    District,
    dormer_row,
    house,
    secondary,
)
from .fronts import BLUE, CREAM, MIST, Design, c
from .nfronts import porch
from .westfronts import walls

PROTECTED = (2310520,)
PORCHES = {
    2310516: (4, 2, "Zinc"),
    2310563: (1, 2, "Zinc"),
    2310609: (2, 4, "Zinc"),
    2310619: (1, 2, "Zinc"),
}
PLANS = {
    **secondary(
        (
            2310522,
            2310535,
            2310537,
            2310546,
            2310555,
            2310558,
            2310561,
            2310562,
            2310565,
            2310566,
            2310571,
            2310572,
            2310573,
            2310575,
            2310576,
            2310585,
            2310586,
            2310587,
            2310588,
            2310613,
            2310618,
            2310627,
        )
    ),
    2310510: house(3, CREAM, align=0, extra={1: (1, None)}),
    2310513: house(1, "Whitewash", align=1, pitch=0.615, stories=1),
    2310540: house(2, c.BRICK, align=2, stories=1),
    2310541: house(1, MIST, align=1, pitch=0.531, shutters=True),
    2310548: house(5, "Whitewash", align=5, stories=1, pitch=0.651),
    2310551: house(2, CREAM, align=2, fold="hip", bays=5),
    2310552: house(3, c.BRICK, align=4, stories=1),
    2310557: house(3, "Whitewash", align=3, stories=1),
    2310564: house(3, MIST, align=6, bays=2, extra={1: (1, None), 5: (1, None)}),
    2310567: house(0, MIST, align=0, stories=1, extra={9: (2, None)}),
    2310577: house(5, "Whitewash", align=0, bays=2, extra={1: (1, None), 3: (1, None)}),
    2310583: Design("Whitewash", 1, 2, 1, None, "Zinc", garage=True, align=0),
    2310590: house(
        5, CREAM, align=0, bays=1, stories=1, extra={3: (1, None), 7: (1, None)}
    ),
    2310596: house(1, c.BRICK, align=6, extra={6: (3, None)}),
    2310601: house(5, BLUE, align=0),
    2310604: house(7, "Whitewash", align=0, bays=2, stories=1, extra={5: (1, None)}),
    2310607: Design("Whitewash", 1, 3, 1, None, "Zinc", align=0, garage=True),
    2310608: house(2, CREAM, align=2, stories=1),
    2310615: house(7, c.BRICK, align=4, bays=2, extra={5: (1, None)}),
    2310617: house(
        6, MIST, bays=1, align=9, stories=1, extra={4: (1, None), 8: (1, None)}
    ),
    2310622: Design(
        c.BRICK, 2, 3, 5, (1, 3), c.SLATE, align=0, extra={0: (7, None), 2: (6, None)}
    ),
    2310632: house(3, "Whitewash", align=0),
    2310637: house(
        10, "Whitewash", align=7, stories=1, bays=1, extra={8: (1, None), 12: (1, None)}
    ),
    2310649: house(4, CREAM, bays=2, align=0, extra={9: (2, None), 11: (1, None)}),
}


class College(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i == 2310541:
            porch(mesh, p, 2.532, z - 0.561, 4, c.SLATE, 1.865, ground=fhpublic)
        if i in (2310513, 2310548):
            dormer_row(mesh, self.site(i), d, z, 2, 0.784)

        return mesh, panels


group = College(
    "FH",
    fhpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2310510, 2310548, 2310557, 2310567, 2310601, 2310632),
)
POOL = (2310545, 2310550)
REGIONAL = group.ids + POOL
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
