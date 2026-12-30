"""Block FD near College."""

from . import fdpublic
from .districtfronts import (
    District,
    dormer_row,
    house,
    secondary,
)
from .fronts import CREAM, MIST, Design, c, h
from .westfronts import walls

PROTECTED = ()
PORCHES = {
    2309784: (1, 2, "Zinc"),
    2309844: (1, 4, "Zinc"),
    2309861: (1, 2, "Zinc"),
    2309886: (0, 2, "Zinc"),
    2310243: (3, 2, "Zinc"),
}
PLANS = {
    **secondary(
        (
            2309778,
            2309790,
            2309792,
            2309799,
            2309803,
            2309808,
            2309810,
            2309813,
            2309817,
            2309822,
            2309823,
            2309849,
            2309853,
            2309858,
            2309866,
            2309869,
            2309875,
            2309876,
            2309883,
            2309893,
            2310228,
            2310259,
        )
    ),
    2309776: house(1, c.BRICK, bays=5, align=1, stories=1, pitch=0.691),
    2309793: house(3, MIST, align=0, stories=1),
    2309797: house(0, "Whitewash", align=0, stories=1),
    2309800: house(1, CREAM, align=6, bays=1, extra={5: (2, None)}),
    2309815: house(5, c.BRICK, align=5, extra={7: (1, None)}),
    2309820: house(5, "Whitewash", align=6, stories=1, bays=2, extra={1: (1, None)}),
    2309840: Design("Limewash", 1, 1, 1, None, "Zinc", garage=True, align=0),
    2309841: Design(c.BRICK, 2, 2, 8, (2, 5), c.SLATE, align=2, extra={13: (3, None)}),
    2309862: house(11, CREAM, align=8, bays=3, stories=1),
    2309865: Design(
        c.BRICK,
        2,
        1,
        4,
        1,
        c.SLATE,
        align=1,
        fold="hip",
        extra={3: (1, None), 5: (2, 1), 7: (1, None), 9: (2, 0)},
    ),
    2309872: house(11, MIST, align=11, bays=2),
    2309882: house(9, "Whitewash", align=9, pitch=0.557, stories=1),
    2309888: house(5, c.BRICK, align=5, stories=1),
    2309890: Design("Whitewash", 1, 1, 2, None, "Zinc", garage=True, align=0),
    2309895: house(5, "Whitewash", bays=5, align=5, stories=1),
    2310227: house(3, CREAM, align=3, fold="hip"),
    2310233: house(8, MIST, align=7, bays=2, stories=1),
    2310236: house(6, "Whitewash", align=0, bays=2, extra={4: (1, None), 8: (1, None)}),
    2310253: house(7, c.BRICK, align=7, fold="hip"),
    2310282: house(4, MIST, align=4, extra={5: (2, None), 7: (2, None)}),
}


class College(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i == 2309776:
            dormer_row(mesh, self.site(i), d, z, 1, 0.743)
            h.kit.stack(mesh, 1568.88, -339.1, z - 0.201, z + 3.656, 0.862)
        if i == 2309882:
            dormer_row(mesh, self.site(i), d, z, 2, 0.808)

        return mesh, panels


group = College(
    "FD",
    fdpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2309793, 2309815, 2309862, 2309882, 2310227, 2310282),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
