"""Block FC near College."""

from . import fcpublic
from .districtfronts import (
    District,
    house,
    secondary,
    solar_bank,
)
from .fronts import BUFF, CREAM, MIST, Design, c
from .nfronts import porch
from .westfronts import walls

PROTECTED = ()
PORCHES = {
    2309709: (2, 2, "Zinc"),
    2309733: (0, 2, "Zinc"),
    2309787: (3, 4, "Zinc"),
    2310201: (1, 2, "Zinc"),
    2310202: (0, 2, "Zinc"),
    2310204: (3, 4, "Zinc"),
    2310212: (3, 2, "Zinc"),
    2310216: (0, 2, "Zinc"),
}
PLANS = {
    **secondary(
        (
            2309701,
            2309717,
            2309718,
            2309719,
            2309724,
            2309725,
            2309726,
            2309737,
            2309740,
            2309746,
            2309750,
            2309753,
            2309755,
            2309757,
            2309759,
            2309774,
            2310193,
            2310196,
            2310198,
            2310200,
            2310208,
        )
    ),
    2309696: house(1, CREAM, align=1, bays=5, stories=1),
    2309714: house(5, c.BRICK, align=5, fold="hip", stories=1),
    2309716: house(3, MIST, align=0, stories=1),
    2309720: house(0, CREAM, align=0, stories=1),
    2309735: house(0, "Whitewash", align=0, fold="hip"),
    2309751: house(5, BUFF, align=1, stories=1),
    2309763: house(9, MIST, align=9, stories=1),
    2309769: house(11, "Whitewash", align=8, bays=2),
    2309775: house(7, c.BRICK, align=0, stories=1),
    2309786: house(5, c.BRICK, "Zinc", bays=7, align=5, pitch=0.273, stories=1),
    2310191: house(2, MIST, align=2, stories=1),
    2310197: house(3, CREAM, align=6, fold="hip", extra={1: (2, None)}),
    2310199: Design("Whitewash", 1, 9, 2, None, "Zinc", align=9),
    2310205: house(8, CREAM, align=8, fold="hip", extra={7: (3, None)}),
    2310210: house(3, MIST, align=0, stories=1),
    2310213: Design("Whitewash", 1, 0, 2, None, c.LIB + "pale", align=0, pitch=0.232),
    2310214: Design(
        "Ivory",
        1,
        6,
        4,
        None,
        c.SLATE,
        align=6,
        fold="hip",
        extra={7: (2, None), 0: (1, None), 1: (1, None), 2: (1, None)},
        workshop=True,
    ),
    2310218: Design("Whitewash", 1, 2, 1, None, "Zinc", garage=True, align=2),
    2310220: house(
        6, "Whitewash", align=6, pitch=0.496, gable=5.527, bays=5, extra={13: (2, None)}
    ),
}


class College(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i == 2309775:
            solar_bank(mesh, key, self.site(i), d, z, 10, 2)
        if i == 2310213:
            solar_bank(mesh, key, self.site(i), d, z, 4, 1)
        if i == 2310220:
            from dataclasses import replace

            q = replace(p, w=4.68, origin=p.pt(p.w / 2 - 2.34, 0, 0))
            porch(mesh, q, 1.756, z - 3.929, 2, c.SLATE, ground=fcpublic)

        return mesh, panels


group = College(
    "FC",
    fcpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2309696, 2309714, 2309735, 2309763, 2310191),
)
POOL = (2310203, 2310206)
REGIONAL = group.ids + POOL
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
