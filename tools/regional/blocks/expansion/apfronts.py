"""Block AP along Fauquier and Hawke."""

from . import appublic
from .civic import pediment
from .districtfronts import District, house, secondary
from .fronts import BLUE, BUFF, CREAM, MIST, Design, c
from .jfronts import rooflights
from .rfronts import YELLOW
from .westfronts import canopy, mechanical, walls

PROTECTED = (2324367, 2324415, 2324416, 2324454, 2324465)
PORCHES = {
    2317559: (1, 2, "Zinc"),
    2324365: (0, 2, "Zinc"),
    2324378: (2, 2, "Zinc"),
    2324381: (2, 2, "Zinc"),
    2324382: (0, 2, "Zinc"),
    2324442: (2, 2, "Zinc"),
}
PLANS = {
    **secondary(
        (
            2324368,
            2324372,
            2324373,
            2324374,
            2324392,
            2324394,
            2324399,
            2324406,
            2324409,
            2324421,
            2324431,
            2324432,
            2324433,
            2324439,
            2324443,
            2324444,
            2324445,
            2324447,
            2324455,
        )
    ),
    2317563: house(3, MIST, stories=1, bays=1, align=3, fold="hip", pitch=0.367),
    2324366: house(0, "Whitewash", bays=5, extra={1: (3, 1)}),
    2324369: house(0, "Whitewash", cross=True),
    2324370: house(7, CREAM, cross=True, bays=1),
    2324376: house(1, "Whitewash", stories=1, bays=1),
    2324377: house(0, BUFF, cross=True),
    2324379: house(4, "Whitewash", "redroof", cross=True, extra={3: (3, 1)}),
    2324380: house(0, "Whitewash", cross=True),
    2324386: house(0, "Whitewash", cross=True),
    2324395: house(6, BLUE, bays=5, fold="hip"),
    2324397: house(0, CREAM, cross=True),
    2324408: house(6, CREAM, cross=True, pitch=0.556),
    2324418: Design(
        YELLOW,
        1,
        0,
        2,
        1,
        "Tar",
        "Mahogany",
        shop="TEA",
        extra={3: (5, 2), 5: (3, 1)},
        faces={0: c.BRICK},
    ),
    2324430: house(4, MIST, "sage", cross=True),
    2324437: Design(CREAM, 1, 3, 4, 1, "Tar", "Sash", garage=True, raise_eave=0.804),
    2324440: Design(
        BUFF,
        1,
        7,
        5,
        1,
        "Membrane",
        "Sash",
        garage=True,
        raise_eave=0.886,
        extra={0: (4, 1), 5: (3, 1)},
    ),
    2324441: house(4, BLUE, "redroof", cross=True),
    2324457: house(2, c.BRICK, "Membrane", stories=1),
}


class Hawke(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i == 2317563:
            pediment(mesh, p, z + 0.152, 3.489, 1.096, 4.193, c.SLATE, "Ivory")
        if i == 2324369:
            rooflights(mesh, key, self, 5, 1)
        if i == 2324418:
            canopy(mesh, p, z - 0.759, "Mahogany", 1.158)
        if i == 2324395:
            from .westfronts import east_dormers

            east_dormers(
                mesh,
                10.321,
                (-388.514, -393.616),
                z + 0.555,
                1.371,
                0.961,
                0.319,
                4.615,
            )
        if i == 2324440:
            mechanical(
                mesh, [(67.541, -458.572, 0.877), (80.04, -450.164, 1.234)], z + 0.011
            )

        return mesh, panels


group = Hawke("AP", appublic, PLANS, porches=PORCHES, protected=PROTECTED)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
