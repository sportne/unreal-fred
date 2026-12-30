"""Block EF near Bunker."""

from . import efpublic
from .districtfronts import (
    District,
    dormer_row,
    house,
    secondary,
)
from .fronts import BUFF, CREAM, MIST, Design, c
from .westfronts import walls

PROTECTED = ()
PORCHES = {
    2321212: (1, 4, "Zinc"),
    2321222: (1, 4, "Zinc"),
    2321296: (3, 4, "Zinc"),
    2321334: (2, 4, "Zinc"),
}
PLANS = {
    **secondary(
        (
            2321206,
            2321207,
            2321209,
            2321214,
            2321219,
            2321225,
            2321230,
            2321232,
            2321234,
            2321238,
            2321250,
            2321251,
            2321256,
            2321259,
            2321263,
            2321269,
            2321273,
            2321275,
            2321278,
            2321281,
            2321283,
            2321286,
            2321287,
            2321291,
            2321294,
            2321295,
            2321300,
            2321302,
            2321309,
            2321314,
            2321316,
            2321320,
            2321324,
            2321339,
            2321837,
            2321838,
            2321842,
        )
    ),
    2321194: house(
        2,
        c.BRICK,
        align=6,
        stories=1,
        bays=1,
        pitch=0.543,
        gable=2.55,
        extra={0: (1, None), 4: (1, None)},
    ),
    2321204: house(
        2,
        c.BRICK,
        align=6,
        stories=1,
        bays=1,
        pitch=0.543,
        gable=2.78,
        extra={0: (1, None), 4: (1, None)},
    ),
    2321215: house(
        2,
        c.BRICK,
        align=6,
        stories=1,
        bays=1,
        pitch=0.543,
        gable=2.55,
        extra={0: (1, None), 4: (1, None)},
    ),
    2321228: house(
        2,
        c.BRICK,
        align=6,
        stories=1,
        bays=1,
        pitch=0.543,
        gable=2.78,
        extra={0: (1, None), 4: (1, None)},
    ),
    2321243: house(
        2,
        c.BRICK,
        align=6,
        stories=1,
        bays=1,
        pitch=0.543,
        gable=2.55,
        extra={0: (1, None), 4: (1, None)},
    ),
    2321255: house(
        2,
        c.BRICK,
        align=6,
        stories=1,
        bays=1,
        pitch=0.543,
        gable=2.78,
        extra={0: (1, None), 4: (1, None)},
    ),
    2321227: house(1, "Whitewash", align=0, stories=1),
    2321245: house(1, CREAM, align=0, fold="hip"),
    2321252: house(1, MIST, align=0, stories=1),
    2321258: house(3, CREAM, align=0, fold="hip", stories=1),
    2321266: house(1, "Whitewash", align=0),
    2321267: house(
        2, c.BRICK, bays=3, align=2, pitch=0.677, stories=1, extra={0: (1, None)}
    ),
    2321268: Design(MIST, 1, 2, 3, None, "Zinc", align=2),
    2321272: house(1, BUFF, align=0, stories=1),
    2321279: house(1, CREAM, align=0, fold="hip"),
    2321284: house(5, "Whitewash", align=0),
    2321285: house(1, MIST, align=0, stories=1),
    2321290: house(7, CREAM, align=0),
    2321293: house(3, "Whitewash", align=0),
    2321299: house(1, CREAM, align=0, fold="hip", extra={3: (2, None)}),
    2321301: house(7, MIST, align=0, stories=1),
    2321308: house(11, "Whitewash", align=8, bays=2),
    2321312: house(4, CREAM, align=3),
    2321319: house(7, BUFF, align=0, fold="hip"),
    2321321: house(2, "Whitewash", align=1),
    2321328: house(7, CREAM, align=0, stories=1, bays=2),
    2321332: house(2, c.BRICK, align=1),
    2321335: house(9, MIST, align=0),
    2321345: house(4, CREAM, align=5, bays=2, stories=1),
    2321843: house(6, MIST, align=7),
    2321848: house(2, "Whitewash", align=1, fold="hip"),
}


class Bunker(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i == 2321267:
            dormer_row(mesh, self.site(i), d, z, 3, 0.77)

        return mesh, panels


group = Bunker(
    "EF",
    efpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2321252, 2321266, 2321279, 2321285, 2321301, 2321312, 2321319, 2321848),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
