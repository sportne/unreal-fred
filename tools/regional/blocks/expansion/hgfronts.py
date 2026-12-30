"""Block HG in the western and northern residential expansion."""

from . import hgpublic
from .districtfronts import (
    District,
    cornice,
    house,
    secondary,
)
from .fronts import BUFF, CREAM, MIST, Design, c, h
from .westfronts import canopy, mechanical, walls

PROTECTED = (2319358, 2320215, 2320257)
PORCHES = {
    2319362: (0, 2, "Zinc"),
    2319390: (0, 4, "Zinc"),
    2319395: (0, 2, "Zinc"),
    2319480: (3, 2, "Zinc"),
    2319500: (0, 2, "Zinc"),
    2319516: (3, 2, "Zinc"),
    2319539: (0, 4, "Zinc"),
    2319569: (3, 2, "Zinc"),
    2320139: (0, 2, "Zinc"),
    2320137: (1, 2, "Zinc"),
    2320143: (2, 2, "Zinc"),
    2320163: (1, 2, "Zinc"),
    2320177: (1, 2, "Zinc"),
    2320198: (1, 2, "Zinc"),
    2320260: (0, 2, "Zinc"),
    2320272: (1, 2, "Zinc"),
}
PLANS = {
    **secondary(
        (
            2319357,
            2319373,
            2319378,
            2319380,
            2319387,
            2319402,
            2319404,
            2319407,
            2319417,
            2319421,
            2319469,
            2319478,
            2319493,
            2319495,
            2319529,
            2319586,
            2320182,
            2320185,
            2320194,
            2320205,
            2320237,
            2320240,
            2320265,
            2320274,
            2320308,
            2320310,
        ),
        aligned=True,
    ),
    2319336: Design(
        c.BRICK, 1, 7, 7, 3, c.SLATE, align=7, fold="hip", pitch=0.19, ribbon=True
    ),
    2319349: Design(
        BUFF, 1, 5, 11, 5, "Membrane", "Sash", ribbon=True, raise_eave=1.451
    ),
    2319361: house(2, MIST, align=2, stories=1, bays=5),
    2319364: house(2, c.BRICK, align=2, stories=1, bays=5),
    2319371: house(4, CREAM, align=4, fold="hip", stories=1, bays=5),
    2319398: house(4, c.BRICK, align=0, stories=1),
    2319405: house(2, "Whitewash", c.LIB + "tan", align=2, stories=1),
    2319416: house(2, c.BRICK, c.SLATE, align=2, stories=1, bays=5),
    2319420: house(2, BUFF, c.LIB + "pale", align=2, stories=1, bays=5),
    2319427: house(4, "Whitewash", align=4, stories=1),
    2319429: house(2, MIST, c.LIB + "pale", align=2, stories=1),
    2319441: house(2, c.BRICK, c.LIB + "tan", align=2, stories=1, bays=5),
    2319458: house(4, CREAM, c.LIB + "pale", align=0, stories=1),
    2319472: house(2, "Whitewash", align=0, stories=1),
    2319489: house(4, c.BRICK, align=4, stories=1),
    2319503: house(2, BUFF, c.LIB + "tan", align=2, stories=1),
    2319514: house(6, CREAM, align=6, stories=1),
    2319531: house(2, c.BRICK, align=2, stories=1),
    2319543: house(2, "Whitewash", align=2, stories=1),
    2319561: house(2, MIST, c.LIB + "pale", align=2, stories=1),
    2319567: house(2, CREAM, align=2, stories=1, bays=5),
    2320124: Design(
        "Whitewash",
        1,
        1,
        9,
        4,
        "Membrane",
        workshop=True,
        raise_eave=1.728,
        extra={4: (4, 1)},
    ),
    2320133: Design(
        c.BRICK,
        1,
        2,
        5,
        2,
        "Membrane",
        ribbon=True,
        raise_eave=1.321,
        extra={12: (7, 3)},
    ),
    2320140: Design(
        BUFF, 1, 2, 3, 1, "Membrane", workshop=True, extra={4: (3, 1)}, raise_eave=0.932
    ),
    2320141: Design(BUFF, 2, 5, 9, 4, "Membrane", ribbon=True, extra={0: (5, 2)}),
    2320142: Design(
        c.BRICK,
        1,
        4,
        3,
        1,
        "Membrane",
        ribbon=True,
        extra={6: (5, 2)},
        raise_eave=1.112,
    ),
    2320145: Design(MIST, 1, 2, 7, 3, "Membrane", ribbon=True, raise_eave=1.642),
    2320151: Design(BUFF, 1, 1, 7, 3, "Membrane", workshop=True, raise_eave=1.223),
    2320178: house(3, CREAM, align=0, stories=1),
    2320190: Design("Limewash", 1, 1, 2, None, "Membrane"),
    2320193: Design(BUFF, 1, 3, 5, 2, "Membrane", workshop=True),
    2320196: house(3, c.BRICK, align=0, stories=1),
    2320208: house(3, "Whitewash", align=1, stories=1),
    2320219: Design(BUFF, 1, 3, 3, 1, "Membrane", workshop=True),
    2320222: house(5, BUFF, align=4, stories=1),
    2320232: house(7, c.BRICK, align=1, stories=1),
    2320245: house(6, CREAM, align=2, stories=1),
    2320248: Design("Whitewash", 1, 1, 8, None, "Membrane", garage=True),
    2320250: Design(BUFF, 1, 2, 3, 1, "Membrane", workshop=True),
    2320256: Design(
        BUFF,
        1,
        5,
        23,
        (1, 5, 9, 13, 17, 21),
        "Membrane",
        "Sash",
        storefront=True,
        raise_eave=2.112,
        extra={
            3: (5, 2),
            4: (23, (2, 6, 10, 14, 18, 22)),
            6: (11, (2, 5, 8)),
            8: (9, (2, 6)),
        },
        closed=(0, 1, 2, *range(10, 25)),
        service_bays=((26, 3), (26, 4), (26, 5)),
    ),
    2320268: house(5, CREAM, align=4, bays=1, stories=1),
    2320276: Design(
        c.BRICK,
        1,
        3,
        7,
        3,
        "Membrane",
        workshop=True,
        extra={1: (5, 2)},
        raise_eave=1.861,
    ),
    2320280: house(3, MIST, align=1, stories=1),
    2320293: house(5, "Whitewash", align=0, stories=1),
    2320305: house(5, CREAM, align=0, stories=1),
    2320323: house(9, "Whitewash", align=2, stories=1),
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
        if i == 2319336:
            j = h.Timber(mesh, p)
            for x in (9.263, 12.125):
                j.box("Sash", x - 0.717, x + 0.717, z + 0.03, z + 2.142, -6.715, -8.34)
        if i in (
            2319398,
            2319405,
            2319420,
            2319441,
            2319514,
            2319543,
            2320208,
            2320232,
        ):
            j = h.Timber(mesh, p)
            j.box(c.BRICK, 0.77, 1.47, z - 0.48, z + 3.16, -2.78, -3.66)
        if i in (
            2320124,
            2320133,
            2320140,
            2320141,
            2320142,
            2320145,
            2320256,
            2320276,
            2319349,
        ):
            cornice(mesh, self.site(i), d, self.grade(p, p.w / 2))
            for x in range(4, int(p.w), 9):
                for y in range(5, 45, 17):
                    center = p.pt(x, 0, -y)[:2]
                    if self.site(i).contains(h.sh.Point(center).buffer(2.483)):
                        u, v, _ = c.street((*center, 0))
                        mechanical(mesh, [(u, v, 1.19)], z)
        if i == 2320256:
            for wall in (4, 5, 6, 8):
                canopy(mesh, walls(self.site(i))[wall], z - 2.123, "Ivory", 1.77)

        return mesh, panels


group = Stafford("HG", hgpublic, PLANS, porches=PORCHES, protected=PROTECTED)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
