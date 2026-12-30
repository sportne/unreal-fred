"""Block CT near the canal."""

from . import ctpublic
from .districtfronts import (
    District,
    cornice,
    house,
    secondary,
)
from .fronts import BUFF, CREAM, MIST, Design, c
from .westfronts import canopy, walls

PROTECTED = (2321709,)
PORCHES = {2321700: (1, 4, "Zinc")}
PLANS = {
    **secondary(
        (
            2321708,
            2321717,
            2321729,
            2321730,
            2321734,
            2321740,
            2321749,
            2321761,
            2321765,
        )
    ),
    2321694: house(1, CREAM, align=1, fold="hip", bays=5, extra={0: (3, 1)}),
    2321695: house(0, MIST, align=0, fold="hip"),
    2321703: house(0, "Whitewash", align=0, fold="hip"),
    2321713: house(3, CREAM, "redroof", align=3, fold="hip"),
    2321718: house(1, MIST, align=1, fold="hip"),
    2321720: house(5, CREAM, align=5, stories=1, door=None),
    2321726: house(0, CREAM, align=0, fold="hip", bays=5),
    2321739: house(4, "Whitewash", align=4, fold="hip", closed=(5,)),
    2321743: Design(
        c.BRICK,
        1,
        1,
        5,
        1,
        "Tar",
        "Sash",
        workshop=True,
        extra={2: (4, 1), 4: (3, 1), 11: (5, 2)},
        raise_eave=1.196,
    ),
    2321754: house(4, BUFF, align=4, stories=1, cross=True),
    2321760: Design(
        c.BRICK,
        1,
        0,
        5,
        2,
        "Tar",
        "Sash",
        workshop=True,
        extra={3: (3, 1)},
        raise_eave=0.924,
    ),
    2321764: house(4, MIST, align=4, cross=True, stories=1),
    2321766: house(4, "Whitewash", align=4, cross=True, stories=1),
    2321767: Design(
        "InfillBrick",
        1,
        0,
        6,
        1,
        "Tar",
        "Mahogany",
        garage=True,
        extra={3: (3, 1)},
        raise_eave=0.878,
    ),
    2321772: house(3, CREAM, stories=1, align=3),
    2321775: house(6, "Whitewash", align=6, cross=True, stories=1),
    2321780: house(2, c.BRICK, align=2, fold="hip", extra={3: (3, 1)}),
}


class Canal(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i in (2321743, 2321760, 2321767):
            cornice(mesh, self.site(i), d, z - 3.47 - d.raise_eave, "Sash")
        if i == 2321760:
            canopy(mesh, p, z - 1.681, "Zinc", 1.328)

        return mesh, panels


group = Canal(
    "CT",
    ctpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2321703, 2321718, 2321726, 2321739, 2321754, 2321764, 2321766, 2321775),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
