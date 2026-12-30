"""Block CC by Weedon and Littlepage."""

from . import ccpublic
from .districtfronts import District, dormer_row, house, secondary
from .fronts import CREAM, Design, c
from .nfronts import porch
from .westfronts import walls

PROTECTED = (2311777, 2311840)
PORCHES = {
    2311720: (1, 2, "redroof"),
    2311734: (1, 2, "redroof"),
    2311740: (1, 2, "Zinc"),
    2311773: (0, 4, "redroof"),
    2311790: (1, 2, "redroof"),
    2311816: (2, 2, "Zinc"),
    2311829: (3, 2, "Zinc"),
    2311852: (3, 2, "Zinc"),
    2311859: (3, 2, "Zinc"),
    2311874: (2, 4, "Zinc"),
}
PLANS = {
    **secondary(
        (
            2311727,
            2311741,
            2311765,
            2311779,
            2311781,
            2311785,
            2311791,
            2311792,
            2311796,
            2311798,
            2311800,
            2311804,
            2311806,
            2311811,
            2311812,
            2311814,
            2311817,
            2311818,
            2311820,
            2311824,
            2311826,
            2311828,
            2311833,
            2311836,
            2311837,
            2311839,
            2311848,
            2311857,
        )
    ),
    2311726: house(
        9,
        CREAM,
        "redroof",
        align=9,
        fold="steep",
        pitch=0.61,
        closed=(13,),
        extra={4: (3, 1)},
    ),
    2311739: house(3, "Whitewash", align=3, fold="hip"),
    2311745: house(3, CREAM, align=3, fold="hip"),
    2311751: house(7, "Whitewash", "redroof", align=7, cross=True, stories=1),
    2311755: house(0, CREAM, align=0, cross=True),
    2311771: house(3, CREAM, "redroof", align=3, door=None, stories=1),
    2311772: house(0, "Whitewash", align=0, fold="hip"),
    2311788: house(
        1, "Whitewash", align=1, fold="hip", extra={0: (5, 3)}, leaf_width=0.941
    ),
    2311794: house(11, c.BRICK, align=11, fold="hip", extra={0: (3, 1)}),
    2311799: house(1, CREAM, align=1, cross=True),
    2311803: Design("Whitewash", 1, 5, 3, None, "Zinc", align=5, garage=True),
    2311805: house(7, c.BRICK, align=7, cross=True),
    2311808: house(5, c.BRICK, align=5, stories=1, pitch=0.494),
    2311810: house(5, c.BRICK, align=5, bays=2, cross=True, extra={3: (1, None)}),
    2311813: house(5, "Whitewash", "redroof", align=5, fold="hip"),
    2311815: house(5, c.BRICK, align=5, stories=1, pitch=0.474),
    2311819: Design("Whitewash", 1, 2, 2, None, "Zinc", align=2),
    2311821: house(9, c.BRICK, align=9, cross=True),
    2311825: house(1, CREAM, align=1, cross=True),
    2311832: house(5, c.BRICK, align=5, stories=1, pitch=0.578),
    2311838: house(9, c.BRICK, align=9, cross=True),
    2311845: house(5, CREAM, align=5, stories=1, pitch=0.592),
    2311849: house(8, "Whitewash", align=8, stories=1, door=None),
    2311850: house(5, "Whitewash", align=5, cross=True),
    2311856: Design(CREAM, 1, 3, 2, None, "Zinc", align=3),
    2311858: house(7, "Whitewash", align=7, bays=3, door=0, cross=True),
    2311865: house(9, c.BRICK, align=9, fold="hip"),
    2311872: house(6, "Whitewash", align=6, fold="hip", extra={7: (3, 1)}),
}


class Marye(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i in (2311808, 2311815, 2311832, 2311845):
            dormer_row(mesh, self.site(i), d, z, 1 if i == 2311845 else 2, 1.023)
        if i == 2311726:
            side = walls(self.site(i))[4]
            porch(mesh, side, 1.942, z - 3.85, 4, "redroof", ground=ccpublic)
            porch(mesh, p, 1.887, z - 3.86, 4, "redroof", ground=ccpublic)
        if i == 2311788:
            porch(mesh, p, 2.436, z - 3.742, 4, "redroof", ground=ccpublic)

        return mesh, panels


group = Marye(
    "CC",
    ccpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2311755, 2311772, 2311805, 2311813, 2311825, 2311832, 2311865),
)
POOL = (2311846, 2311842)
REGIONAL = group.ids + POOL
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
