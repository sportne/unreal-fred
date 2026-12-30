"""Block BT north of Amelia."""

from . import btpublic
from .districtfronts import District, dormer_row, house, secondary
from .fronts import BUFF, CREAM, MIST, Design, c, h
from .nfronts import porch
from .westfronts import walls

PROTECTED = (2312715,)
PORCHES = {
    2312236: (1, 2, "Zinc"),
    2312357: (2, (0.25, 1.66), "Zinc"),
    2312390: (2, 2, "Zinc"),
    2312746: (2, 3, "Zinc"),
    2312379: (4, 2, "Zinc"),
}
PLANS = {
    **secondary(
        (
            2312253,
            2312256,
            2312274,
            2312282,
            2312299,
            2312309,
            2312352,
            2312368,
            2312377,
            2312380,
            2312382,
            2312388,
            2312391,
            2312398,
        )
    ),
    2312246: house(1, CREAM, align=1, cross=True, extra={0: (5, 2)}),
    2312248: house(1, "Whitewash", align=1, bays=6, door=2, fold="hip"),
    2312260: house(
        3, "Whitewash", align=3, bays=2, extra={1: (1, None), 5: (1, None)}, fold="hip"
    ),
    2312267: house(1, CREAM, align=1, cross=True, extra={5: (1, None)}),
    2312283: house(5, "Whitewash", align=5, fold="hip", bays=2),
    2312290: house(
        8, c.BRICK, align=8, fold="hip", extra={6: (1, None), 10: (1, None)}
    ),
    2312318: Design(CREAM, 1, 7, 2, None, "Zinc", align=7, garage=True),
    2312332: house(
        6,
        "Whitewash",
        align=6,
        fold="steep",
        pitch=0.426,
        bays=1,
        extra={3: (5, 2), 5: (2, None), 7: (1, None), 8: (1, None), 9: (1, None)},
    ),
    2312343: Design("Whitewash", 1, 1, 2, None, "Zinc", align=1, garage=True),
    2312354: house(8, "Whitewash", align=8, cross=True, extra={3: (5, 2)}),
    2312358: house(7, MIST, align=7, cross=True, bays=4, door=1),
    2312366: Design(c.BRICK, 1, 1, 1, None, "Tar", extra={2: (1, None)}),
    2312371: Design(c.BRICK, 1, 3, 1, None, "Tar", extra={2: (1, None)}),
    2312372: house(
        8,
        c.BRICK,
        align=8,
        fold="hip",
        extra={5: (5, 2), 6: (1, None), 10: (1, None)},
        pitch=0.371,
    ),
    2312378: house(4, "Whitewash", align=4, cross=True, bays=2),
    2312381: Design(
        "Whitewash", 1, 0, 2, None, c.SLATE, garage=True, align=0, cross=True
    ),
    2312384: house(2, CREAM, align=2, door=None, stories=1),
    2312394: house(12, c.BRICK, align=12, pitch=0.337, bays=5, extra={9: (3, None)}),
    2312396: house(2, BUFF, align=2, cross=True),
    2312397: house(
        6,
        CREAM,
        align=6,
        cross=True,
        bays=1,
        extra={3: (7, None), 5: (1, None), 7: (1, None), 8: (1, None), 9: (1, None)},
    ),
    2312400: house(4, CREAM, align=4, bays=5, fold="hip", extra={3: (5, None)}),
    2312402: house(2, "Whitewash", align=2, fold="hip", extra={3: (3, None)}),
    2312734: house(
        5,
        "Whitewash",
        align=5,
        fold="hip",
        pitch=0.423,
        extra={4: (3, None), 1: (7, 3), 6: (5, None)},
    ),
}


class Canal(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i == 2312746:
            edges = walls(self.site(i))
            q = edges[2]
            level = self.grade(q, q.w / 2) + 3.06
            for edge in edges:
                j = h.Timber(mesh, edge)
                j.box(
                    "Ivory",
                    -0.073,
                    edge.w + 0.073,
                    level - 0.081,
                    level + 0.218,
                    0.101,
                    -0.073,
                )
                j.box(
                    c.SLATE,
                    -0.173,
                    edge.w + 0.173,
                    level + 0.218,
                    level + 0.434,
                    0.193,
                    -0.186,
                )
            side = edges[1]
            h.column(
                h.Timber(mesh, side),
                0.432,
                -0.197,
                self.grade(side, 0.432, -0.197) - 0.091,
                level,
                0.138,
            )
        if i == 2312397:
            porch(mesh, p, 1.815, z - 3.838, 2, c.SLATE, 0.431, ground=btpublic)
        if i == 2312372:
            for v in (-408.02, -416.33):
                h.kit.stack(mesh, 616.02, v, z - 0.141, z + 5.82, 1.176)
            porch(mesh, p, 2.137, z - 3.661, 4, "Zinc", ground=btpublic)
        if i == 2312394:
            dormer_row(mesh, self.site(i), d, z, 3, 1.42)
        if i == 2312400:
            porch(mesh, p, 1.602, z - 3.741, 6, "Zinc", ground=btpublic)
        if i == 2312734:
            dormer_row(mesh, self.site(i), d, z, 1, 0.964)

        return mesh, panels


group = Canal(
    "BT",
    btpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2312246, 2312267, 2312283, 2312290, 2312354, 2312396, 2312734),
)
POOL = (2312362, 2312364, 2312385, 2312386, 2312387, 2312389)
REGIONAL = group.ids + POOL
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
