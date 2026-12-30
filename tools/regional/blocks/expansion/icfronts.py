"""Block IC in the western and northern residential expansion."""

from . import icpublic
from .districtfronts import (
    District,
    house,
    secondary,
)
from .fronts import BUFF, CREAM, MIST, Design, c, h
from .nfronts import porch
from .westfronts import walls

PROTECTED = ()
PORCHES = {
    2316006: (0, 2, "Zinc"),
    2316030: (2, 2, "Zinc"),
    2316063: (1, 2, "Zinc"),
    2316064: (0, 2, "Zinc"),
    2316072: (2, 4, "Zinc"),
    2316095: (2, 4, "Zinc"),
    2316111: (4, 2, "Zinc"),
    2316123: (1, 2, "Zinc"),
    2316131: (0, 2, "Zinc"),
    2316142: (3, 2, "Zinc"),
    2316160: (2, 2, "Zinc"),
    2316164: (4, 2, "Zinc"),
    2317566: (2, 2, "Zinc"),
    2317579: (1, 2, "Zinc"),
    2317580: (0, 2, "Zinc"),
    2317585: (3, 2, "Zinc"),
    2317587: (5, 2, "Zinc"),
    2317599: (0, 2, "Zinc"),
    2317617: (5, 2, "Zinc"),
}
PLANS = {
    **secondary((2316054, 2316114, 2316145, 2317581, 2317608), aligned=True),
    2316013: house(0, "Whitewash", align=0, bays=7, fold="hip"),
    2316014: Design(CREAM, 1, 6, 3, None, "Zinc", ribbon=True, align=6),
    2316045: house(10, c.BRICK, align=10, fold="hip", extra={23: (5, 2)}),
    2316046: Design(CREAM, 1, 6, 5, None, "Zinc", ribbon=True, align=6),
    2316074: house(0, MIST, align=0, fold="hip"),
    2316078: Design("Whitewash", 1, 10, 4, None, "Membrane", ribbon=True),
    2316085: house(0, "Whitewash", align=1),
    2316094: house(0, CREAM, align=1),
    2316102: house(0, c.BRICK, align=1),
    2316117: house(0, CREAM, align=19, fold="hip"),
    2316126: house(4, "Whitewash", align=5, bays=1),
    2316141: house(0, BUFF, align=1),
    2316153: Design("Whitewash", 1, 8, 3, None, "Membrane", ribbon=True),
    2316158: house(
        0,
        CREAM,
        bays=5,
        align=0,
        fold="hip",
        extra={7: (7, None), 8: (3, None)},
        pitch=0.382,
    ),
    2316162: house(0, "Whitewash", align=1),
    2316168: house(0, MIST, bays=1, align=1),
    2317572: house(0, c.BRICK, align=5),
    2317586: house(0, "Whitewash", align=1),
    2317588: Design(BUFF, 1, 0, 3, None, "Membrane"),
    2317595: house(0, "Whitewash", bays=1, align=1, stories=1),
    2317604: house(0, BUFF, align=0, bays=5, fold="hip"),
    2317614: house(2, MIST, bays=1, align=16),
    2317615: house(0, "Whitewash", align=0),
    2317620: Design("Whitewash", 1, 5, 3, None, "Membrane", ribbon=True),
    2317624: house(0, c.BRICK, align=49, bays=3, fold="hip", extra={49: (5, 2)}),
}


class Stafford(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = (
                self.grade(p, p.w / 2)
                + d.floors * 3.35
                + (0.44 if d.shop or d.storefront else 0.12)
                + d.raise_eave
            )

            if i == 2316158:
                porch(
                    mesh,
                    p,
                    1.9,
                    z - 3.824,
                    6,
                    c.SLATE,
                    0.621,
                    ground=icpublic,
                    radius=0.103,
                )
                center = p.pt(p.w - 2.176, 0, -2.316)
                ring = h.sh.Point(center[:2]).buffer(1.702, quad_segs=2)
                ring = h.sh.orient_polygons(ring)
                for side in walls(ring):
                    j = h.Timber(mesh, side)
                    j.box("Whitewash", 0, side.w, z - 0.45, z + 2.04, 0.018, -0.187)
                    j.box(
                        "Ivory",
                        -0.036,
                        side.w + 0.036,
                        z + 1.99,
                        z + 2.165,
                        0.142,
                        -0.216,
                    )
                    c.add(
                        mesh,
                        c.SLATE,
                        side.pt(-0.076, z + 2.158, 0.163),
                        side.pt(side.w + 0.076, z + 2.158, 0.163),
                        (*center[:2], z + 5.11),
                    )

        return mesh, panels


group = Stafford("IC", icpublic, PLANS, porches=PORCHES, protected=PROTECTED)
POOL = (2316152, 2316157)
REGIONAL = group.ids + POOL
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
