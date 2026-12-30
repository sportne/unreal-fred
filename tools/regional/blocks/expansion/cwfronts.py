"""Block CW near Dixon."""

from . import cwpublic
from .districtfronts import (
    District,
    house,
    secondary,
)
from .fronts import BUFF, CREAM, MIST, Design, c, h
from .vfronts import OLIVE
from .westfronts import walls

PROTECTED = (2316314,)
PORCHES = {
    2316183: (0, 0, "Zinc"),
    2316230: (0, 4, "Zinc"),
    2316250: (2, 4, "Zinc"),
    2316270: (4, 4, "Zinc"),
    2316295: (2, 4, "Zinc"),
}
PLANS = {
    **secondary(
        (
            2316195,
            2316202,
            2316207,
            2316213,
            2316216,
            2316224,
            2316225,
            2316241,
            2316244,
            2316252,
            2316257,
            2316282,
            2316289,
            2316291,
            2316300,
            2316353,
        )
    ),
    2316193: house(0, "Whitewash", align=0, fold="hip"),
    2316206: house(1, CREAM, bays=2, align=1, extra={3: (2, None)}),
    2316209: house(
        2, "Mahogany", align=2, bays=2, cross=True, extra={4: (2, None), 1: (3, 1)}
    ),
    2316210: house(0, MIST, align=0, cross=True),
    2316222: house(4, MIST, align=4, bays=2, cross=True, extra={2: (1, None)}),
    2316223: house(0, CREAM, align=0, cross=True),
    2316243: house(0, "Whitewash", align=0, fold="hip"),
    2316248: house(4, "Whitewash", "redroof", align=4),
    2316264: house(0, MIST, align=0, fold="hip"),
    2316267: house(6, BUFF, "tan", bays=2, align=3, extra={8: (1, None)}),
    2316288: house(0, "Whitewash", align=0, fold="hip"),
    2316292: house(2, c.BRICK, align=2, fold="hip"),
    2316309: house(0, "Whitewash", align=0, cross=True, extra={9: (3, 1)}),
    2316326: Design(CREAM, 1, 9, 2, 1, OLIVE, align=9, cross=True, garage=True),
    2316327: house(4, "Whitewash", align=4, cross=True, extra={6: (2, None)}),
    2316336: Design("Whitewash", 1, 1, 2, None, "Zinc", align=1),
    2316335: house(3, "InfillBrick", align=3, cross=True),
    2316346: house(3, "Whitewash", "redroof", align=3, cross=True),
    2316363: house(6, "Whitewash", align=6, extra={7: (3, 1)}),
}


class Dixon(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i in (2316292, 2316327, 2316363):
            u, v, _ = c.street(p.pt(0.984, 0, -4.136))
            h.kit.stack(mesh, u, v, z - 0.223, z + 3.597, 0.923)

        return mesh, panels


group = Dixon(
    "CW",
    cwpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    north_setbacks={2316335: (844, 1.328), 2316346: (844, 1.398)},
    porch_ids=(
        2316209,
        2316210,
        2316222,
        2316223,
        2316264,
        2316288,
        2316309,
        2316327,
        2316335,
        2316346,
        2316363,
    ),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
