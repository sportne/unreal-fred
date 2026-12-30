"""Block AU along the western streets."""

from . import aupublic
from .civic import pediment
from .districtfronts import District, house, secondary
from .fronts import BLUE, CREAM, MIST, Design, c
from .westfronts import walls

PROTECTED = (
    2316727,
    2316749,
    2316754,
    2316781,
    2316803,
    2316805,
    2316842,
    2316865,
    2316901,
    2316922,
    2316929,
)
PORCHES = {2316722: (1, 2, "Zinc"), 2316898: (1, 2, "Zinc"), 2316910: (3, 2, "Zinc")}
PLANS = {
    **secondary(
        (
            2316725,
            2316730,
            2316740,
            2316752,
            2316756,
            2316757,
            2316764,
            2316766,
            2316768,
            2316769,
            2316770,
            2316773,
            2316776,
            2316782,
            2316785,
            2316790,
            2316793,
            2316794,
            2316802,
            2316819,
        )
    ),
    2316726: house(3, "Whitewash", align=3),
    2316732: house(1, CREAM, align=1, bays=5),
    2316737: house(1, MIST, align=1, bays=3),
    2316738: house(
        7, "Whitewash", bays=1, align=14, extra={4: (1, None), 10: (1, None)}
    ),
    2316746: house(
        4, BLUE, align=4, cross=True, bays=1, extra={0: (2, None), 5: (2, None)}
    ),
    2316758: house(
        6, "Whitewash", faces={1: c.BRICK, 3: c.BRICK, 5: c.BRICK}, extra={3: (1, 0)}
    ),
    2316759: house(0, CREAM, align=0, extra={6: (1, 0)}),
    2316797: house(
        9, "Whitewash", align=7, bays=1, extra={7: (2, None), 11: (2, None)}
    ),
    2316806: house(
        23, "Whitewash", align=21, extra={21: (3, 1), 25: (3, 1)}, pitch=0.475
    ),
    2316823: Design("Ivory", 1, 0, 0, None, "Tar", closed=(1, 2, 3)),
    2316845: Design(
        "Whitewash",
        1,
        1,
        7,
        3,
        "Zinc",
        garage=True,
        align=1,
        pitch=0.291,
        raise_eave=1.581,
        extra={5: (7, 1)},
    ),
    2316870: house(5, "Whitewash", align=5, cross=True),
}


class Hawke(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i == 2316806:
            for edge in (21, 23, 25):
                q = walls(self.site(i))[edge]
                pediment(
                    mesh, q, z - 0.032, q.w - 0.076, 2.123, 6.818, c.SLATE, "Whitewash"
                )

        return mesh, panels


group = Hawke("AU", aupublic, PLANS, porches=PORCHES, protected=PROTECTED)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
