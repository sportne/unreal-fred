"""Block HP in the western and northern residential expansion."""

from . import hppublic
from .districtfronts import (
    District,
    dormer_row,
    house,
    secondary,
)
from .fronts import BUFF, CREAM, MIST, Design, c
from .nfronts import porch
from .westfronts import walls

PROTECTED = ()
PORCHES = {
    2306434: (3, 4, "Zinc"),
    2306449: (3, 2, "Zinc"),
    2306464: (2, 2, "Zinc"),
    2306481: (0, 2, "Zinc"),
    2306483: (2, 2, "Zinc"),
    2306486: (2, 2, "Zinc"),
    2306488: (3, 2, "Zinc"),
    2306489: (0, 2, "Zinc"),
    2306492: (2, 2, "Zinc"),
    2306495: (1, 2, "Zinc"),
}
PLANS = {
    **secondary(
        (2306424, 2306429, 2306462, 2306493, 2306500, 2307041, 2307042), aligned=True
    ),
    2306000: Design(MIST, 1, 0, 2, None, c.SLATE, align=0),
    2306001: Design(MIST, 1, 4, 2, None, c.SLATE, align=1),
    2306002: house(6, "Whitewash", align=6, stories=1, bays=7),
    2306438: house(8, c.BRICK, align=9, bays=5, fold="hip"),
    2306445: house(3, CREAM, align=5, stories=1),
    2306451: Design("Whitewash", 1, 3, 4, None, "Tar", raise_eave=0.841),
    2306452: house(8, "Whitewash", align=9, stories=1, bays=5, pitch=0.298),
    2306468: Design(CREAM, 1, 9, 3, None, c.SLATE, align=9),
    2306473: house(6, BUFF, c.LIB + "tan", align=4, fold="hip", stories=1),
    2306475: Design(BUFF, 1, 6, 3, None, c.SLATE, align=2, fold="hip"),
    2306477: Design(CREAM, 1, 3, 3, None, c.SLATE, align=3, fold="hip"),
    2306478: house(15, MIST, align=2, stories=1, bays=3, leaf_width=0.91, fold="hip"),
    2306482: house(4, CREAM, align=4, stories=1, bays=5, pitch=0.481),
    2306484: house(13, c.BRICK, align=13, stories=1, fold="hip"),
    2306490: house(1, CREAM, align=0, stories=1),
    2306491: house(6, "Whitewash", align=7, stories=1, fold="hip"),
    2306496: Design(BUFF, 1, 1, 3, None, c.SLATE, align=1, fold="hip"),
    2306497: house(
        5, "Whitewash", align=5, stories=1, bays=5, fold="hip", extra={11: (3, 1)}
    ),
    2307039: Design(BUFF, 1, 0, 5, None, c.SLATE, align=0, fold="hip"),
}


class Stafford(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = (
                self.grade(p, p.w / 2)
                + d.floors * 3.35
                + (0.44 if d.shop or d.storefront else 0.12)
                + d.raise_eave
            )
        if i == 2306445:
            from dataclasses import replace

            dormer_row(mesh, self.site(i), replace(d, front=5), z, 4, 0.832)
        if i == 2306452:
            from dataclasses import replace

            dormer_row(mesh, self.site(i), replace(d, front=9), z, 4, 0.924)
        if i == 2306482:
            dormer_row(mesh, self.site(i), d, z, 2, 0.923)
        if i in (2306438, 2306002, 2306497):
            porch(
                mesh,
                p,
                1.726,
                z - (3.865 if d.floors == 2 else 0.479),
                4,
                c.SLATE,
                0.615,
                ground=hppublic,
            )

        return mesh, panels


group = Stafford("HP", hppublic, PLANS, porches=PORCHES, protected=PROTECTED)
POOL = (2306448, 2306447, 2307038, 2307040)
REGIONAL = group.ids + POOL
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
