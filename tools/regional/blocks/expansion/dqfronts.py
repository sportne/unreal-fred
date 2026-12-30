"""Block DQ around Cobblestone."""

from . import dqpublic
from .cobblestone import Cobblestone, row
from .districtfronts import (
    cornice,
    house,
    secondary,
    solar_bank,
)
from .fronts import BUFF, CREAM, MIST, Design, c
from .rfronts import YELLOW
from .westfronts import canopy, walls

PROTECTED = (2316380,)
PORCHES = {
    2309243: (3, 4, "Zinc"),
    2309263: (3, 4, "Zinc"),
    2309268: (3, 4, "Zinc"),
    2309284: (3, 4, "Zinc"),
    2309288: (3, 4, "Zinc"),
    2309298: (3, 4, "Zinc"),
    2315790: (3, 4, "Zinc"),
    2315818: (3, 4, "Zinc"),
    2315823: (3, 4, "Zinc"),
    2315827: (3, 4, "Zinc"),
    2316185: (3, 2, "Zinc", False, 1.308),
    2316189: (3, 2, "Zinc", False, 1.253),
    2316198: (3, 2, "Zinc", False, 1.208),
    2309275: (3, 2, "Zinc"),
    2315836: (4, 2, "Zinc"),
    2309229: (5, 2, "Zinc"),
}
PLANS = {
    **secondary(
        (
            2309189,
            2309193,
            2309214,
            2309216,
            2309217,
            2309221,
            2309227,
            2309231,
            2309232,
            2309233,
            2309237,
            2309240,
            2309244,
            2309245,
            2309247,
            2309254,
            2309255,
            2309256,
            2309258,
            2309272,
            2309281,
            2309289,
            2309291,
            2309293,
            2315764,
            2315781,
            2315787,
            2315788,
            2315791,
            2315801,
            2315805,
            2315806,
            2315812,
            2315815,
            2315826,
            2315833,
            2316177,
            2316180,
            2316188,
            2316219,
            2316220,
            2316235,
            2316247,
            2316261,
            2316318,
            2316321,
        )
    ),
    2309188: Design(
        c.BRICK,
        1,
        0,
        7,
        3,
        "Membrane",
        "Sash",
        extra={3: (9, 4), 1: (8, None)},
        raise_eave=1.874,
        workshop=True,
    ),
    2309197: house(0, CREAM, align=0, fold="hip"),
    2309226: house(
        7, BUFF, align=7, fold="hip", extra={5: (3, None), 0: (5, None)}, bays=5
    ),
    2309230: house(13, "Whitewash", align=13, cross=True),
    2309234: house(9, MIST, align=9, cross=True),
    2309239: house(9, CREAM, align=9, fold="hip"),
    2309242: house(3, "Whitewash", align=3, cross=True),
    2309248: house(5, YELLOW, align=5, cross=True),
    2309251: house(5, CREAM, align=5, extra={7: (2, None)}),
    2309261: house(5, MIST, align=5, cross=True),
    2309265: house(9, "Whitewash", "redroof", align=9),
    2309274: house(13, CREAM, align=13, cross=True),
    2309283: house(7, "Whitewash", align=7, cross=True),
    2309286: house(3, MIST, align=3),
    2309295: house(5, CREAM, align=5, cross=True),
    2309301: house(5, "Whitewash", "redroof", align=5, cross=True),
    2309302: house(5, BUFF, align=5, fold="hip"),
    2315789: house(3, "Whitewash", align=3, cross=True),
    2315795: house(3, MIST, align=3, cross=True),
    2315803: house(5, CREAM, align=5, fold="hip"),
    2315807: row(2315807),
    2315809: house(3, "Whitewash", align=3, cross=True),
    2315816: house(3, CREAM, align=3),
    2315821: house(5, MIST, align=5, cross=True),
    2315824: house(3, "Whitewash", align=3, cross=True),
    2315832: house(7, YELLOW, align=7),
    2315837: house(3, MIST, align=3, door=2),
    2316182: house(5, "Whitewash", align=5, cross=True),
    2316186: house(5, CREAM, align=5, cross=True),
    2316191: house(3, MIST, align=3, cross=True),
    2316196: house(5, CREAM, "redroof", align=5, cross=True),
    2316237: house(
        15,
        "Whitewash",
        bays=1,
        align=15,
        fold="hip",
        extra={11: (1, None), 13: (1, None)},
    ),
    2316253: row(2316253),
    2316276: Design(
        c.BRICK,
        1,
        9,
        3,
        1,
        "Tar",
        extra={1: (5, None), 3: (5, None), 7: (2, None)},
        workshop=True,
        raise_eave=1.223,
    ),
    2316312: Design(CREAM, 1, 9, 7, 3, "Membrane", storefront=True, raise_eave=0.787),
    2316330: Design(BUFF, 1, 4, 4, None, "Tar"),
    2316422: Design(
        c.BRICK,
        2,
        3,
        7,
        3,
        "Membrane",
        storefront=True,
        extra={5: (3, 1), 0: (5, None), 1: (9, None)},
    ),
}


class Littlepage(Cobblestone):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i in (2309286, 2315816):
            solar_bank(mesh, key, self.site(i), d, z, 5, 2, (-1,))
        if i in (2309188, 2316276, 2316312, 2316422):
            level = self.grade(p, p.w / 2) + (0.32 if d.storefront else 0)
            cornice(mesh, self.site(i), d, level)
            canopy(
                mesh, p, level + 2.677, "Sash", 1.415, p.w / 2 - 2.141, p.w / 2 + 2.141
            )

        return mesh, panels


group = Littlepage(
    "DQ",
    dqpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(
        2309234,
        2309239,
        2309248,
        2309251,
        2309301,
        2309302,
        2315795,
        2315803,
        2315809,
        2315832,
        2316191,
    ),
)
PORCH_STRIP = (2316192,)
REGIONAL = group.ids + PORCH_STRIP
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
