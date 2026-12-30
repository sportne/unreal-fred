"""Block CJ near Littlepage."""

from . import cjpublic
from .districtfronts import District, dormer_row, house, secondary, wing
from .fronts import BUFF, CREAM, Design, c
from .westfronts import walls

PROTECTED = (2312322,)
PORCHES = {}
PLANS = {
    **secondary(
        (
            2312294,
            2312297,
            2312298,
            2312301,
            2312304,
            2312305,
            2312310,
            2312317,
            2312326,
            2312328,
            2312334,
            2312349,
            2312350,
            2312361,
            2312365,
            2312370,
        )
    ),
    2312291: house(0, CREAM, door=None, align=0, stories=1),
    2312292: house(3, c.BRICK, align=3, fold="hip", extra={0: (1, None), 22: (3, 1)}),
    2312307: house(0, c.BRICK, stories=1, align=0, pitch=0.452),
    2312320: Design(
        BUFF,
        2,
        5,
        5,
        2,
        "Zinc",
        align=6,
        pitch=0.351,
        extra={
            6: (2, None),
            8: (2, 0),
            10: (2, None),
            12: (2, 0),
            14: (2, None),
            15: (5, 2),
        },
    ),
    2312327: house(
        0,
        c.BRICK,
        stories=1,
        align=0,
        pitch=0.424,
        bays=1,
        extra={4: (1, None), 2: (1, None)},
    ),
    2312335: Design(
        BUFF,
        2,
        11,
        10,
        None,
        "Zinc",
        align=11,
        pitch=0.383,
        extra={1: (3, 1), 3: (3, 1), 5: (2, None), 7: (3, 1), 9: (3, 1), 10: (4, 1)},
    ),
    2312341: house(0, c.BRICK, stories=1, align=0, pitch=0.559),
    2312351: house(0, c.BRICK, stories=1, align=0, pitch=0.619),
    2312359: house(0, c.BRICK, stories=1, align=0, pitch=0.448),
    2312360: Design("Whitewash", 1, 1, 2, None, "Zinc", garage=True, align=1),
    2312363: house(0, CREAM, stories=1, align=0, fold="hip", extra={9: (3, None)}),
    2312367: Design(
        BUFF,
        1,
        0,
        1,
        None,
        c.SLATE,
        align=0,
        extra={1: (1, None), 3: (1, None)},
        pitch=0.383,
    ),
    2312376: Design(
        BUFF,
        2,
        2,
        12,
        (3, 8),
        c.SLATE,
        "Sash",
        align=2,
        pitch=0.337,
        extra={10: (5, 2), 12: (6, None), 14: (5, 2), 16: (0, None), 3: (0, None)},
    ),
    2312308: house(0, BUFF, "redroof", stories=1, bays=2, align=0, door=None),
    2312313: house(0, BUFF, "redroof", stories=1, bays=2, align=0, door=None),
    2312330: house(3, BUFF, "redroof", stories=1, bays=1, align=3, door=None),
    2312333: house(5, BUFF, "redroof", stories=1, bays=1, align=5, door=None),
    2312337: house(5, BUFF, "redroof", stories=1, bays=1, align=5, door=None),
    2312339: house(3, BUFF, "redroof", stories=1, bays=1, align=3, door=None),
}


class Littlepage(District):
    def build(self, key):
        if key != "VGIN:2312376":
            mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i in (2312307, 2312341, 2312351, 2312359):
            dormer_row(mesh, self.site(i), d, z, 2, 1.041)
        if i == 2312376:
            north = Design(
                BUFF,
                2,
                1,
                10,
                (2, 7),
                c.SLATE,
                "Sash",
                align=1,
                pitch=0.337,
                extra={2: (0, None), 0: (3, None), 19: (5, 2)},
            )
            south = Design(
                BUFF,
                2,
                3,
                7,
                (1, 5),
                c.SLATE,
                "Sash",
                align=3,
                pitch=0.337,
                extra={9: (0, None), 4: (3, None), 5: (5, 2)},
            )
            parts = (
                wing(key, [0, 1, 2, *range(16, 22)], north),
                wing(key, [2, 3, *range(9, 17)], d),
                wing(key, list(range(3, 10)), south),
            )
            mesh, panels = self.sections(self.site(i), parts)

        return mesh, panels


group = Littlepage("CJ", cjpublic, PLANS, porches=PORCHES, protected=PROTECTED)
POOL = (2312295, 2312296)
REGIONAL = group.ids + POOL
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
