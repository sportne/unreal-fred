"""Block DG near Sunken Road."""

from . import dgpublic
from .districtfronts import (
    District,
    cornice,
    dormer_row,
    house,
    secondary,
    solar_bank,
)
from .fronts import BUFF, CREAM, MIST, Design, c, h
from .nfronts import porch
from .westfronts import mechanical, walls

PROTECTED = (2312233,)
PORCHES = {
    2310432: (0, 0, "Tar"),  # Place posts from the apartment bays below.
    2312127: (2, 2, "Zinc"),
    2312138: (1, 4, "Zinc"),
    2312197: (1, 5, "Zinc"),
}
PLANS = {
    **secondary(
        (
            2312111,
            2312129,
            2312133,
            2312155,
            2312156,
            2312162,
            2312164,
            2312173,
            2312174,
            2312179,
            2312183,
            2312191,
            2312194,
            2312196,
            2312200,
            2312202,
            2312206,
            2312208,
            2312218,
            2312219,
        )
    ),
    2310450: Design(
        c.BRICK,
        3,
        2,
        7,
        3,
        "Tar",
        "Sash",
        extra={
            0: (2, None),
            4: (2, None),
            5: (6, None),
            8: (3, None),
            9: (4, None),
            12: (3, None),
            15: (7, 3),
            21: (3, None),
            22: (5, None),
            23: (7, None),
        },
    ),
    2312117: house(1, CREAM, align=1, bays=5, fold="hip"),
    2312126: house(
        5,
        "Whitewash",
        align=5,
        fold="hip",
        extra={0: (4, None), 2: (5, 2), 17: (2, None)},
    ),
    2312130: house(3, c.BRICK, align=3, pitch=0.533, extra={1: (1, None)}),
    2312140: house(5, "Whitewash", align=5, cross=True, extra={3: (1, None)}),
    2312163: house(9, CREAM, align=9, cross=True, extra={7: (1, None)}),
    2312168: house(1, MIST, align=1),
    2312182: house(
        3, "Whitewash", align=3, fold="hip", extra={7: (3, None), 8: (4, None)}
    ),
    2312193: Design("Whitewash", 1, 1, 2, None, "Zinc", align=1, garage=True),
    2312205: house(
        12,
        "Whitewash",
        align=12,
        pitch=0.463,
        fold="hip",
        extra={18: (3, None), 14: (2, None), 8: (5, 2)},
    ),
    2312214: house(5, BUFF, align=5, cross=True, extra={3: (1, None)}),
    2312220: house(2, CREAM, align=2, stories=1, extra={1: (4, None)}),
    2312224: house(5, MIST, align=5, fold="hip", bays=5),
}


class Sunken(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i == 2312224:
            porch(mesh, p, 1.603, z - 3.739, 6, "Zinc", ground=dgpublic)
        if i == 2310432:
            # The canopy is slightly skewed to the building. Project the
            # four brick piers flanking the entrance and its two windows
            # onto the post line, keeping the published roof and fascia.
            edge = walls(self.site(i))[0]
            hall = PLANS[2310450]
            front = walls(self.site(2310450))[hall.front]
            posts = h.sh.LineString([edge.pt(x, 0, -0.22)[:2] for x in (0, edge.w)])
            j = h.Timber(mesh, edge)
            top = self.grade(edge, edge.w / 2) + 3.06
            for bay in range(2, 6):
                point = front.pt(front.w * bay / hall.bays, 0, 2.5)
                x = posts.project(h.sh.Point(point[:2]))
                foot = self.grade(edge, x, -0.22) - 0.12
                h.column(j, x, -0.22, foot, top, 0.137)
        if i == 2310450:
            cornice(mesh, self.site(i), d, self.grade(p, p.w / 2), levels=False)
            mechanical(
                mesh,
                [
                    (1043.3, -375.7, 1.45),
                    (1046.7, -366.76, 1.23),
                    (1026.04, -354.8, 1.329),
                ],
                z,
            )
        if i == 2312117:
            w = h.plane(
                p.pt(p.w / 2 - 2.433, 0, 0)[:2], p.pt(p.w / 2 + 2.433, 0, 0)[:2]
            )
            porch(mesh, w, 2.389, z - 0.548, 4, c.SLATE, 1.272, ground=dgpublic)
        if i == 2312130:
            dormer_row(mesh, self.site(i), d, z, 2, 1.104)
        if i == 2312168:
            solar_bank(mesh, key, self.site(i), d, z, 6)

        return mesh, panels


group = Sunken(
    "DG",
    dgpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2312126, 2312182, 2312214),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
