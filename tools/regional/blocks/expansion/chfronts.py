"""Block CH near Littlepage."""

from . import chpublic
from .districtfronts import District, dormer_row, house, secondary
from .fronts import BUFF, CREAM, MIST, Design, c, h
from .westfronts import walls

PROTECTED = (2312154,)
PORCHES = {
    2312103: (1, 4, "Zinc"),
    2312180: (3, 4, "Zinc"),
    2312181: (3, 4, "Zinc"),
    2312188: (3, 2, "Zinc"),
    2312195: (3, 2, "Zinc"),
    2312201: (3, 2, "Zinc"),
}
PLANS = {
    **secondary(
        (
            2312109,
            2312115,
            2312119,
            2312131,
            2312134,
            2312135,
            2312136,
            2312139,
            2312142,
            2312144,
            2312149,
            2312150,
            2312158,
            2312161,
            2312165,
            2312167,
            2312170,
            2312171,
            2312176,
            2312185,
        )
    ),
    2312104: house(3, CREAM, align=3, fold="hip", stories=1, door=None),
    2312106: house(2, c.BRICK, align=2, bays=5, pitch=0.553, extra={3: (3, None)}),
    2312113: house(1, "Whitewash", align=1, cross=True),
    2312118: house(3, c.BRICK, align=3, stories=1),
    2312128: house(3, MIST, align=3, fold="hip", stories=1),
    2312141: house(7, "Whitewash", align=7, door=None, stories=1, bays=1),
    2312143: house(3, BUFF, stories=1, align=3),
    2312159: house(
        11, "Whitewash", align=11, bays=2, fold="hip", extra={13: (2, None)}
    ),
    2312172: house(11, MIST, align=11, cross=True),
    2312178: house(7, CREAM, stories=1, align=7, cross=True),
    2312186: house(7, c.BRICK, align=7),
    2312199: Design(
        BUFF,
        2,
        15,
        3,
        1,
        c.SLATE,
        "Sash",
        align=15,
        fold="hip",
        pitch=0.364,
        extra={13: (3, 1), 17: (3, 1), 10: (2, None)},
    ),
}


class Littlepage(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i == 2312106:
            dormer_row(mesh, self.site(i), d, z, 3, 1.028)
        if i == 2312199:
            for u, v in ((785.86, -262.644), (799.88, -262.174)):
                h.kit.stack(mesh, u, v, z - 0.256, z + 3.721, 0.934)

        return mesh, panels


group = Littlepage(
    "CH",
    chpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2312118, 2312128, 2312143, 2312159, 2312186),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
