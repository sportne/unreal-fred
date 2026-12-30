"""Block ED near Grove."""

from itertools import pairwise

from . import edpublic
from .districtfronts import (
    District,
    dormer_row,
    house,
    secondary,
    wing,
)
from .fronts import BUFF, CREAM, Design, c, h
from .westfronts import walls

PROTECTED = (2319877, 2319931)
PORCHES = {2310906: (1, 2, "Zinc")}
PLANS = {
    **secondary(
        (
            2310907,
            2310909,
            2319885,
            2319891,
            2319893,
            2319896,
            2319905,
            2319908,
            2319913,
            2319916,
            2319917,
            2319924,
            2319928,
            2319933,
            2319941,
        )
    ),
    2310887: house(0, "Whitewash", align=0, fold="hip", stories=1),
    2310896: house(0, c.BRICK, align=0, stories=1, cross=True),
    2310901: house(4, CREAM, align=4, stories=1),
    2310912: house(0, c.BRICK, align=0, fold="hip", stories=1),
    2319881: house(0, "Whitewash", align=0, stories=1),
    2319898: house(0, c.BRICK, align=0, fold="hip", stories=1),
    2319901: house(3, CREAM, align=3, pitch=0.605, bays=5, stories=1),
    2319907: house(0, CREAM, align=0, cross=True, stories=1),
    2319912: house(3, c.BRICK, align=3, pitch=0.603, bays=5, stories=1),
    2319921: house(
        6, "Whitewash", align=4, stories=1, cross=True, extra={4: (2, None)}
    ),
    2319930: house(0, "Whitewash", align=0, fold="hip", extra={2: (3, None)}),
    2319939: house(4, BUFF, align=4, fold="hip", bays=7),
    2319954: Design(
        c.BRICK,
        1,
        2,
        1,
        0,
        c.SLATE,
        "Sash",
        align=2,
        fold="hip",
        extra={17: (1, 0), 5: (7, None), 9: (0, None), 20: (0, None)},
        raise_eave=1.178,
    ),
}


class Grove(District):
    def build(self, key):
        if key != "VGIN:2319954":
            mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i in (2319901, 2319912):
            dormer_row(mesh, self.site(i), d, z, 2, 0.848)
        if i == 2319954:
            north = Design(
                c.BRICK,
                1,
                25,
                11,
                None,
                c.SLATE,
                align=25,
                fold="hip",
                raise_eave=1.037,
                extra={21: (7, None), 27: (0, None)},
            )
            south = Design(
                c.BRICK,
                1,
                9,
                11,
                None,
                c.SLATE,
                align=9,
                fold="hip",
                raise_eave=1.037,
                extra={11: (5, None), 12: (0, None)},
            )
            mesh, panels = self.sections(
                self.site(i),
                (
                    wing(key, list(range(20, 28)), north),
                    wing(key, list(range(9, 13)), south),
                    wing(key, [*range(10), *range(12, 21), *range(27, 32)], d),
                ),
            )
            q = walls(self.site(i))[17]
            j = h.Timber(mesh, q)
            top = self.grade(q, q.w / 2) + 2.86
            for x in (0.33, q.w - 0.33):
                j.box("Ivory", x - 0.115, x + 0.115, top - 3.26, top, 2.86, 2.63)
                j.box("Ivory", x - 0.117, x + 0.117, top, top + 0.174, 3.02, -0.003)
            for n in range(7):
                j.box(
                    "Whitewash",
                    0,
                    q.w,
                    top + 0.172,
                    top + 0.319,
                    0.28 + 0.44 * n,
                    0.153 + 0.44 * n,
                )
            q = walls(self.site(i))[11]
            j = h.Timber(mesh, q)
            low = self.grade(q, q.w / 2)
            arc = [
                (q.w / 2 + 2.73 * n / 6, 0.091 + 1.32 * (1 - (n / 6) ** 2))
                for n in range(-6, 7)
            ]
            for x, r in arc:
                j.box(
                    "Ivory",
                    x - 0.042,
                    x + 0.042,
                    low + 0.48,
                    low + 3.28,
                    r + 0.045,
                    r - 0.045,
                )
            for (a, b), (x, r) in pairwise(arc):
                for m, w, t in (
                    (c.BRICK, -0.38, 0.54),
                    ("RetailDark", 0.54, 3.19),
                    ("Whitewash", 3.19, 3.32),
                ):
                    c.add(
                        mesh,
                        m,
                        q.pt(a, low + w, b),
                        q.pt(x, low + w, r),
                        q.pt(x, low + t, r),
                        q.pt(a, low + t, b),
                    )
                c.add(
                    mesh,
                    c.SLATE,
                    q.pt(a, low + 3.32, b),
                    q.pt(x, low + 3.32, r),
                    q.pt(x, low + 3.32, -0.012),
                    q.pt(a, low + 3.32, -0.012),
                )

        return mesh, panels


group = Grove("ED", edpublic, PLANS, porches=PORCHES, protected=PROTECTED)
POOL = (2310890, 2310892, 2319946)
REGIONAL = group.ids + POOL
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
