"""Block HU in the western and northern residential expansion."""

from . import hupublic
from .districtfronts import (
    District,
    house,
    secondary,
    solar_bank,
)
from .fronts import BLUE, BUFF, CREAM, MIST, Design, c, h
from .vfronts import OLIVE
from .westfronts import walls

PROTECTED = (2307430, 2309450)
PORCHES = {
    2307046: (1, 2, "Zinc"),
    2307048: (2, 2, "Zinc"),
    2307055: (2, 2, "Zinc"),
    2307206: (0, 4, "Zinc"),
    2307353: (2, 2, "Zinc"),
    2307373: (1, 2, "Zinc"),
    2307377: (1, 2, "Zinc"),
    2307376: (5, 2, "Zinc"),
    2307392: (3, 2, "Zinc"),
    2307396: (3, 2, "Zinc"),
    2307426: (1, 2, "Zinc"),
    2307443: (0, 2, "Zinc"),
    2307446: (0, 2, "Zinc"),
    2309382: (0, 2, "Zinc"),
    2309383: (1, 2, "Zinc"),
    2309391: (3, 2, "Zinc"),
    2309406: (1, 2, "Zinc"),
    2309417: (3, 2, "Zinc"),
    2309425: (5, 2, "Zinc"),
    2309428: (7, 2, "Zinc"),
    2309434: (7, 4, "Zinc"),
    2309437: (4, 2, "Zinc"),
    2309443: (3, 4, "Zinc"),
    2309452: (2, 2, "Zinc"),
    2309455: (3, 2, "Zinc"),
    2309457: (3, 4, "Zinc"),
    2309466: (3, 2, "Zinc"),
    2309478: (0, 2, "Zinc"),
    2309488: (0, 2, "Zinc"),
    2309498: (0, 2, "Zinc"),
    2309743: (0, 2, "Zinc"),
    2309795: (2, 2, "Zinc"),
}
PLANS = {
    **secondary(
        (
            2307043,
            2307051,
            2307144,
            2307183,
            2307384,
            2307437,
            2307442,
            2309400,
            2309401,
            2309410,
            2309412,
            2309413,
            2309416,
            2309418,
            2309421,
            2309422,
            2309426,
            2309432,
            2309433,
            2309440,
            2309445,
            2309449,
            2309451,
            2309453,
            2309456,
            2309464,
            2309480,
            2309497,
            2309768,
        ),
        aligned=True,
    ),
    2307044: Design(
        CREAM, 1, 0, 3, 2, "Zinc", leaf_width=0.898, align=3, storefront=True
    ),
    2307045: Design("Whitewash", 1, 0, 3, 1, OLIVE, align=11, storefront=True),
    2307047: Design(
        "Whitewash",
        1,
        2,
        3,
        1,
        "Membrane",
        extra={5: (6, 3)},
        storefront=True,
        service_bays=((5, 0), (5, 1)),
    ),
    2307049: Design("Whitewash", 1, 0, 1, 0, "Zinc", align=13),
    2307050: Design(MIST, 1, 0, 3, 1, OLIVE, align=9, storefront=True),
    2307053: Design(CREAM, 1, 1, 5, 2, "tan", align=3, garage=True),
    2307220: house(2, "Whitewash", align=2, stories=1),
    2307337: house(4, c.BRICK, align=1, stories=1),
    2307349: house(7, CREAM, align=4, stories=2),
    2307351: house(1, "Whitewash", bays=1, align=0),
    2307380: house(3, c.BRICK, bays=1, align=6),
    2307387: house(3, "Whitewash", bays=1, align=0),
    2307389: house(3, c.BRICK, align=3),
    2307393: house(3, c.BRICK, align=3, fold="hip"),
    2307397: house(3, CREAM, align=3),
    2307417: house(8, c.BRICK, align=5, stories=1),
    2307423: house(1, CREAM, align=1),
    2307433: house(12, c.BRICK, bays=7, align=12, fold="hip"),
    2307447: house(4, c.BRICK, align=1, stories=1),
    2309388: Design("Whitewash", 1, 0, 3, 1, "Zinc", align=12, storefront=True),
    2309390: house(7, CREAM, align=0, stories=1),
    2309392: house(0, c.BRICK, align=0, stories=1),
    2309402: house(3, c.BRICK, align=4),
    2309407: house(3, "Whitewash", align=3, fold="hip", stories=1),
    2309411: Design(BUFF, 1, 11, 3, 1, "Tar"),
    2309415: house(1, MIST, align=0),
    2309419: house(1, c.BRICK, align=1),
    2309420: house(3, CREAM, align=0),
    2309424: house(1, c.BRICK, bays=5, align=1),
    2309427: house(7, BUFF, align=6, stories=1),
    2309431: house(3, CREAM, align=3, stories=1),
    2309435: house(0, "Whitewash", bays=7, align=0, stories=1, fold="hip"),
    2309438: house(3, c.BRICK, align=3, bays=7, stories=1, fold="hip"),
    2309439: house(2, CREAM, align=2, stories=1),
    2309442: house(1, "Whitewash", align=1),
    2309448: house(3, "Whitewash", align=8, stories=1, fold="hip"),
    2309454: house(5, c.BRICK, bays=1, align=6),
    2309461: house(3, CREAM, align=3, stories=1),
    2309462: house(11, c.BRICK, align=16, stories=1, fold="hip"),
    2309467: house(2, "Whitewash", align=2, stories=1),
    2309469: house(3, c.BRICK, align=3),
    2309476: house(4, BUFF, align=3, stories=1),
    2309479: house(0, CREAM, bays=5, door=1, align=0, fold="hip"),
    2309491: house(0, "Whitewash", align=0),
    2309502: house(0, c.BRICK, align=0, stories=1),
    2309503: Design("Whitewash", 1, 3, 3, 1, "Zinc", align=3),
    2309512: house(3, CREAM, align=3, stories=1),
    2309518: house(1, BLUE, align=0),
    2309527: house(2, c.BRICK, align=3),
    2309773: house(
        6,
        c.BRICK,
        roof="Zinc",
        bays=5,
        align=6,
        fold=2,
        pitch=0.344,
        extra={5: (9, 4), 9: (7, 3)},
    ),
    2309802: house(4, c.BRICK, align=4),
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

            if i == 2307047:
                from .campusfronts import penthouses, vents

                plate = penthouses(mesh, self.site(i), z, 8, 1.131, "Membrane")
                vents(mesh, plate, z + 1.131, 2)
            if i in (2309424, 2309438):
                solar_bank(mesh, key, self.site(i), d, z, 5, 1)
            if i in (2307389, 2309802):
                u, v, _ = c.street(p.pt(1.58, 0, -3.379))
                h.kit.stack(mesh, u, v, z - 0.36, z + 3.582, 0.874)

        return mesh, panels


group = Stafford("HU", hupublic, PLANS, porches=PORCHES, protected=PROTECTED)
POOL = (2309408, 2309409, 2309764)
REGIONAL = group.ids + POOL
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
