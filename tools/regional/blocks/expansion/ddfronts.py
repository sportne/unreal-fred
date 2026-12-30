"""Block DD near Sunken Road."""

from . import ddpublic
from .districtfronts import (
    District,
    dormer_row,
    house,
    secondary,
)
from .fronts import BLUE, CREAM, MIST, c, h
from .nfronts import porch
from .westfronts import walls

PROTECTED = ()
PORCHES = {2311190: (1, 4, "Sash"), 2311201: (1, 2, "Zinc"), 2311212: (3, 2, "Zinc")}
PLANS = {
    **secondary(
        (
            2311179,
            2311183,
            2311189,
            2311191,
            2311193,
            2311194,
            2311196,
            2311197,
            2311204,
            2311207,
            2311210,
            2311211,
            2311213,
            2311215,
            2311217,
            2311220,
            2311222,
            2311223,
            2311224,
            2311226,
            2311229,
            2311230,
            2311234,
        )
    ),
    2311174: house(
        5,
        "Whitewash",
        align=5,
        fold="hip",
        extra={0: (2, None), 2: (2, None), 4: (1, None)},
    ),
    2311178: house(3, CREAM, align=3, cross=True),
    2311180: house(1, "Whitewash", align=1, cross=True),
    2311187: house(1, BLUE, align=1, shield="Ivory"),
    2311195: house(3, c.BRICK, align=3, shield="DeepPine"),
    2311202: house(
        23,
        c.BRICK,
        align=23,
        fold="hip",
        extra={0: (3, None), 11: (3, None), 27: (1, None)},
    ),
    2311205: house(1, MIST, align=1, cross=True, shutters=False),
    2311206: house(3, c.BRICK, align=3, cross=True),
    2311209: house(7, CREAM, align=7, cross=True, extra={9: (2, None)}),
    2311214: house(1, c.BRICK, align=1, extra={3: (2, None)}),
    2311216: house(5, CREAM, align=5, pitch=0.519),
    2311219: house(8, MIST, align=8, fold="hip", extra={5: (3, None)}),
    2311221: house(9, c.BRICK, align=9, extra={11: (2, None)}),
    2311225: house(10, c.BRICK, bays=1, align=10, fold="hip"),
    2311231: house(13, "Whitewash", align=13, pitch=0.482),
    2311237: house(
        7,
        c.BRICK,
        align=7,
        fold="hip",
        extra={5: (1, None), 9: (1, None), 1: (3, None)},
    ),
    2311243: house(7, BLUE, align=7, cross=True),
    2311252: house(
        11, MIST, "Zinc", align=11, fold="hip", extra={8: (4, None), 3: (5, None)}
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
        if i in (2311216, 2311231):
            dormer_row(mesh, self.site(i), d, z, 2, 0.942)
        if i == 2311237:
            porch(mesh, p, 2.434, z - 0.586, 4, c.SLATE, 1.198, ground=ddpublic)
        if i == 2311243:
            h.kit.stack(mesh, 926.57, -74.042, z - 0.308, z + 4.111, 1.047)
        if i == 2311195:
            from dataclasses import replace

            q = replace(p, origin=p.pt(p.w / 2 - 2.07, 0, 0), w=4.14)
            porch(mesh, q, 1.707, z - 4.116, 2, "Sash", 0.605, ground=ddpublic)
        if i == 2311187:
            porch(mesh, p, 1.898, z - 3.722, 4, c.SLATE, ground=ddpublic)

        return mesh, panels


group = Sunken(
    "DD",
    ddpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2311178, 2311180, 2311206, 2311221, 2311243),
)
PERGOLA = (2311227, 2311232)
REGIONAL = group.ids + PERGOLA
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
