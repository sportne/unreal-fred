"""Block DB near Sunken Road."""

from . import dbpublic
from .districtfronts import (
    District,
    dormer_row,
    house,
    secondary,
)
from .fronts import BLUE, BUFF, CREAM, MIST, Design, c, h
from .nfronts import porch
from .westfronts import walls

PROTECTED = (2311713,)
PORCHES = {
    2310964: (1, 2, "Zinc"),
    2310973: (1, 2, "Zinc"),
    2310977: (1, 2, "Zinc"),
    2310983: (1, 2, "Zinc"),
    2310985: (1, 2, "Zinc"),
    2310987: (0, 2, "Zinc"),
    2310995: (0, 2, "Zinc"),
    2311067: (3, 2, "Zinc"),
}
PLANS = {
    **secondary(
        (
            2310989,
            2310993,
            2310999,
            2311004,
            2311006,
            2311007,
            2311008,
            2311009,
            2311010,
            2311011,
            2311012,
            2311013,
            2311018,
            2311019,
            2311022,
            2311023,
            2311024,
            2311027,
            2311030,
            2311035,
            2311036,
            2311039,
            2311041,
            2311042,
            2311059,
            2311718,
            2311737,
            2311757,
            2311763,
        )
    ),
    2310979: house(3, CREAM, bays=5, align=3, fold="hip", extra={0: (4, None)}),
    2310990: house(7, "Whitewash", "pale", align=7, bays=1, extra={2: (4, None)}),
    2310992: house(0, "Whitewash", stories=1, align=0, bays=3),
    2311000: house(7, MIST, align=7, bays=5, door=1, extra={8: (5, None)}),
    2311001: house(3, BUFF, align=3, cross=True),
    2311002: house(1, BLUE, bays=1, align=1, cross=True),
    2311003: house(0, CREAM, stories=1, align=0),
    2311005: house(3, "Whitewash", align=3, cross=True),
    2311029: house(13, "Whitewash", bays=5, align=13, pitch=0.504),
    2311031: Design(
        "Whitewash", 1, 7, 2, None, "Zinc", align=7, garage=True, extra={0: (4, None)}
    ),
    2311032: house(
        5, CREAM, bays=1, align=5, cross=True, extra={7: (1, None), 9: (1, None)}
    ),
    2311037: house(5, MIST, align=5, cross=True),
    2311044: house(11, "Whitewash", align=11, fold="hip", bays=5),
    2311052: house(5, BUFF, align=5),
    2311056: house(5, BLUE, align=5, cross=True),
    2311063: house(11, "Whitewash", align=11),
    2311065: house(3, CREAM, align=3, fold="hip"),
    2311070: house(7, c.BRICK, align=7, cross=True),
    2311687: house(
        7,
        "Whitewash",
        align=7,
        fold="hip",
        pitch=0.429,
        extra={5: (2, None), 11: (3, None), 12: (4, None), 13: (3, None)},
    ),
    2311690: house(16, MIST, door=None, stories=1, align=16, fold="hip"),
    2311750: house(8, CREAM, align=8, cross=True),
}


class Sunken(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i == 2311044:
            porch(mesh, p, 1.731, z - 3.778, 6, "Zinc", ground=dbpublic)
        if i == 2311029:
            dormer_row(mesh, self.site(i), d, z, 3, 1.165)
        if i == 2311687:
            dormer_row(mesh, self.site(i), d, z, 2, 1.231)
            for u in (923.3, 943.03):
                h.kit.stack(mesh, u, 268.75, z - 0.073, z + 4.085, 1.173)
            porch(mesh, p, 2.131, z - 3.673, 4, c.SLATE, ground=dbpublic)

        return mesh, panels


group = Sunken(
    "DB",
    dbpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2311005, 2311032, 2311037, 2311052, 2311056, 2311063, 2311065),
)
POOL = (2311017, 2311020)
REGIONAL = group.ids + POOL
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
