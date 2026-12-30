"""Block BO near Frederick and Lafayette."""

from collections import defaultdict

from . import bopublic
from .districtfronts import District, cornice, house, secondary
from .fronts import BUFF, CREAM, MIST, Design, c, h
from .jfronts import rooflights
from .westfronts import mechanical, walls

PROTECTED = ()
PORCHES = {
    2316426: (1, 2, "Zinc"),
    2316450: (0, 2, "Zinc"),
    2316460: (0, 2, "Zinc"),
    2316498: (0, 2, "Zinc"),
    2316552: (0, 2, "Zinc"),
}
PLANS = {
    **secondary(
        (
            2316387,
            2316462,
            2316463,
            2316464,
            2316466,
            2316473,
            2316476,
            2316482,
            2316485,
            2316488,
            2316493,
            2316511,
            2316524,
            2316525,
            2316539,
            2316553,
            2316567,
            2316568,
            2316570,
            2316574,
            2316635,
        )
    ),
    2311568: house(0, "Whitewash", cross=True),
    2311579: house(0, CREAM, align=0, fold="hip"),
    2316397: house(0, "Whitewash", align=0, extra={1: (3, 1)}, fold="hip"),
    2316418: house(0, CREAM, "Zinc", align=0, cross=True, stories=1),
    2316429: house(0, MIST, cross=True),
    2316431: house(1, "Whitewash", stories=1, door=None),
    2316432: house(1, MIST, cross=True, align=1),
    2316442: house(1, "Whitewash", align=1),
    2316457: house(0, "Whitewash", align=0, cross=True),
    2316461: house(0, CREAM, align=0, cross=True),
    2316467: house(1, CREAM, align=1, fold="hip"),
    2316484: house(0, MIST, bays=2, align=0, cross=True),
    2316495: house(1, "Whitewash", align=1, cross=True),
    2316510: house(1, MIST, align=1, cross=True),
    2316519: Design("Ivory", 1, 0, 0, None, "Tar"),
    2316521: house(0, CREAM, align=0, cross=True),
    2316540: house(0, "Whitewash", align=0, fold="hip"),
    2316550: house(5, MIST, bays=3, align=5, cross=True, extra={9: (3, 1)}),
    2316554: house(6, "Whitewash", stories=1, align=9),
    2316558: Design(BUFF, 1, 0, 3, None, "Zinc", align=0, garage=True),
    2316561: house(3, CREAM, stories=1, align=3),
    2316566: Design("Whitewash", 1, 3, 2, None, "Zinc"),
    2316594: house(7, "Whitewash", stories=1, align=6, bays=1),
    2316603: house(11, MIST, stories=1, align=11),
    2316615: Design(BUFF, 2, 2, 11, (2, 8), "Tar", ribbon=True, extra={1: (5, 2)}),
    2316616: Design(
        "InfillBrick",
        1,
        19,
        3,
        1,
        "Zinc",
        "Mahogany",
        align=10,
        garage=True,
        pitch=0.247,
        raise_eave=1.662,
        extra={16: (7, 3), 13: (3, 1)},
    ),
    2316674: Design(
        "Whitewash",
        1,
        14,
        7,
        3,
        "Membrane",
        ribbon=True,
        extra={4: (11, (2, 8)), 5: (11, 5), 15: (9, 4)},
        raise_eave=2.018,
    ),
}


class Frederick(District):
    def build(self, key):
        mesh, panels = (
            (defaultdict(list), []) if key == "VGIN:2316519" else super().build(key)
        )
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i in (2311568, 2316429):
            rooflights(mesh, key, self, 5, 1)
        if i == 2316615 or i == 2316674:
            level = z - d.floors * 3.35 - 0.12 - d.raise_eave
            cornice(mesh, self.site(i), d, level)
            for x in (0.22, 0.53, 0.79):
                u, v, _ = c.street(p.pt(p.w * x, 0, -6.966))
                mechanical(mesh, [(u, v, 1.416)], z)
        if i == 2316519:
            # A partial open pergola at the round garden terrace.
            import math

            u, v, _ = c.street((*self.site(2316512).centroid.coords[0], 0))
            datum = bopublic.surface(c.xyz(u, v, 0)[:2])[0] + 2.618
            previous = ()
            for k in range(25):
                angle = math.radians(15 + k * 8.5)

                def pt(r, angle=angle):
                    return c.xyz(u + r * math.cos(angle), v - r * math.sin(angle), 0)[
                        :2
                    ]

                j = h.Timber(mesh, h.plane(pt(2.806), pt(4.421)))
                j.box("Ivory", -0.182, 1.824, datum, datum + 0.147, 0.054, -0.054)
                if k % 4 == 0:
                    for station in (0, 1.615):
                        foot = bopublic.surface(pt(station + 2.806))[0] - 0.04
                        j.box(
                            "Ivory",
                            station - 0.085,
                            station + 0.085,
                            foot,
                            datum,
                            0.087,
                            -0.087,
                        )
                if k:
                    for a, b in zip(previous, (pt(2.806), pt(4.421))):
                        q = h.plane(a, b)
                        h.Timber(mesh, q).box(
                            "Ivory",
                            -0.033,
                            q.w + 0.033,
                            datum - 0.171,
                            datum,
                            0.087,
                            -0.087,
                        )
                previous = (pt(2.806), pt(4.421))

        return mesh, panels


group = Frederick(
    "BO",
    bopublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2311568, 2311579, 2316397, 2316429, 2316540, 2316510),
)
COURTS = (2316443, 2316512)
REGIONAL = group.ids + COURTS
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
