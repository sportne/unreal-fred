"""Block EW near Germania."""

from dataclasses import replace

from . import ewpublic
from .districtfronts import (
    District,
    cornice,
    dormer_row,
    house,
    secondary,
)
from .folded import FoldedRoof
from .fronts import BLUE, BUFF, CREAM, MIST, Design, c
from .westfronts import canopy, walls

PROTECTED = ()
PORCHES = {2320287: (3, (0.25, 4.10), "Zinc"), 2320281: (1, 0, "Zinc")}
PLANS = {
    **secondary(
        (
            2320216,
            2320226,
            2320241,
            2320244,
            2320249,
            2320251,
            2320253,
            2320254,
            2320258,
            2320271,
            2320278,
            2320290,
            2320319,
            2320327,
            2320330,
            2320333,
            2320341,
            2320344,
        )
    ),
    2320220: Design(
        "Whitewash",
        1,
        2,
        3,
        1,
        "Tar",
        storefront=True,
        extra={3: (5, 2), 0: (3, None)},
        raise_eave=0.796,
    ),
    2320225: house(3, MIST, align=4, stories=1),
    2320233: house(3, CREAM, align=0, bays=2, stories=1),
    2320234: house(2, "Whitewash", align=3, bays=1, stories=1),
    2320242: house(5, "Whitewash", align=2, bays=1, stories=1, extra={3: (1, None)}),
    2320246: house(7, BUFF, align=4, bays=2, stories=1, fold="hip"),
    2320252: house(3, MIST, align=0, bays=2, stories=1),
    2320255: house(
        4, BUFF, c.LIB + "tan", align=0, bays=1, extra={5: (1, None)}, stories=1
    ),
    2320261: house(3, CREAM, align=0, bays=1, stories=1, extra={1: (1, None)}),
    2320266: house(
        7, BLUE, align=6, bays=2, stories=1, shutters=False, paint="Mahogany"
    ),
    2320269: house(3, MIST, align=0, bays=2, stories=1),
    2320275: house(9, CREAM, c.LIB + "tan", align=0, stories=1, shield="DeepPine"),
    2320283: house(7, BUFF, align=7, fold="hip", stories=1),
    2320294: house(9, MIST, align=8, stories=1, paint="Mahogany"),
    2320302: house(11, MIST, align=0, bays=2, stories=1),
    2320306: Design(
        CREAM,
        2,
        7,
        16,
        (1, 5, 10, 14),
        c.SLATE,
        "Sash",
        align=7,
        pitch=0.51,
        extra={1: (7, (1, 5)), 3: (7, (1, 5)), 5: (2, None), 6: (4, None)},
    ),
    2320317: house(11, "Whitewash", align=8, fold="hip", extra={13: (3, None)}),
    2320331: house(9, BUFF, align=0, stories=1, fold="hip"),
    2320336: Design(
        "Limewash",
        1,
        3,
        3,
        1,
        "Tar",
        storefront=True,
        raise_eave=0.744,
        extra={1: (4, 2), 5: (2, None), 7: (2, None)},
    ),
    2320350: house(2, CREAM, align=1, stories=1),
    2320359: Design("Stone", 1, 2, 2, 0, "Tar", raise_eave=0.741, workshop=True),
}


class Germania(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i == 2320306:
            dormer_row(mesh, self.site(i), d, z, 8, 0.974)
            roof = FoldedRoof(self.site(i), 0, 1, z, p.n, d.pitch)
            for edge in (1, 3):
                dormer_row(
                    mesh, self.site(i), replace(d, front=edge), z, 4, 0.927, roof=roof
                )
            for k in d.door:
                x = p.w * (k + 0.5) / d.bays
                canopy(mesh, p, z - 4.074, "Zinc", 1.618, x - 1.611, x + 1.611)
        if i in (2320220, 2320336, 2320359):
            cornice(
                mesh, self.site(i), d, self.grade(p, p.w / 2), "Ivory", levels=False
            )
            canopy(mesh, p, z - 1.103, "Sash", 1.071)

        return mesh, panels


group = Germania(
    "EW",
    ewpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2320225, 2320275, 2320294, 2320331, 2320350),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
