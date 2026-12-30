"""Block BQ north of Amelia."""

from . import bqpublic
from .districtfronts import District, dormer_row, house, secondary
from .fronts import CREAM, Design, c, h
from .nfronts import porch
from .westfronts import walls

PROTECTED = (2312239, 2312457, 2312623, 2312651)
PORCHES = {2312211: (3, 2, "Zinc"), 2312237: (3, 2, "Zinc")}
PLANS = {
    **secondary(
        (
            2312098,
            2312100,
            2312116,
            2312122,
            2312124,
            2312125,
            2312157,
            2312187,
            2312190,
            2312198,
            2312216,
            2312225,
            2312226,
            2312229,
            2312448,
            2312453,
            2312465,
            2312470,
            2312482,
            2312608,
            2312644,
            2312666,
            2312670,
        )
    ),
    2312095: house(
        2, CREAM, bays=5, align=2, stories=1, cross=True, extra={5: (3, None)}
    ),
    2312107: house(2, c.BRICK, align=2, stories=1, cross=True),
    2312112: Design(
        "Whitewash", 1, 1, 2, None, "Zinc", extra={0: (1, None), 2: (1, None)}
    ),
    2312110: house(3, CREAM, align=3, stories=1, door=None, bays=2),
    2312121: house(
        2,
        "Whitewash",
        align=2,
        stories=1,
        cross=True,
        bays=1,
        extra={0: (1, None), 4: (1, None), 6: (1, None), 7: (3, None)},
    ),
    2312145: house(2, c.BRICK, align=2, cross=True, stories=1),
    2312166: house(2, CREAM, align=2, cross=True, stories=1),
    2312192: house(2, c.BRICK, align=2, cross=True, stories=1),
    2312210: house(0, CREAM, align=0, stories=1, cross=True, extra={9: (3, None)}),
    2312212: house(7, CREAM, bays=7, align=7, fold="hip", stories=1),
    2312222: house(7, "Whitewash", align=7, cross=True),
    2312231: house(3, "Whitewash", align=3, cross=True),
    2312232: house(7, CREAM, align=7, cross=True),
    2312238: house(9, "Whitewash", bays=6, door=2, align=9, pitch=0.517),
    2312452: house(0, CREAM, align=0, stories=1, bays=5),
    2312459: Design("Whitewash", 1, 2, 2, None, "Zinc", align=2),
    2312464: Design(CREAM, 1, 4, 3, None, "Zinc", align=4),
    2312472: house(0, c.BRICK, align=0, bays=5, fold="hip"),
    2312478: Design(c.BRICK, 1, 2, 3, None, "Zinc", align=2),
    2312479: Design("Limewash", 1, 0, 2, None, "Zinc", align=0),
    2312481: house(2, "Whitewash", align=2, bays=5, fold="hip"),
    2312485: house(2, c.BRICK, bays=5, align=2, stories=1, cross=True),
    2312684: house(4, "Limewash", align=4, extra={5: (5, 2)}, fold="hip"),
}


class Canal(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i in (
            2312095,
            2312107,
            2312121,
            2312145,
            2312166,
            2312192,
            2312210,
            2312485,
        ):
            u, v, _ = c.street(p.pt(p.w * 0.246, 0, -3.188))
            h.kit.stack(mesh, u, v, z - 0.278, z + 3.352, 0.816)
        if i in (2312095, 2312452, 2312472, 2312481, 2312485):
            porch(
                mesh, p, 1.622, z - d.floors * 3.35 - 0.491, 6, "Zinc", ground=bqpublic
            )
        if i == 2312121:
            porch(mesh, p, 1.862, z - 0.735, 2, c.SLATE, 0.738, ground=bqpublic)
        if i == 2312238:
            dormer_row(mesh, self.site(i), d, z, 3, 1.08)

        return mesh, panels


group = Canal(
    "BQ",
    bqpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(
        2312107,
        2312145,
        2312166,
        2312192,
        2312210,
        2312222,
        2312231,
        2312232,
        2312684,
    ),
)
POOL = (2312146, 2312148)
REGIONAL = group.ids + POOL
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
