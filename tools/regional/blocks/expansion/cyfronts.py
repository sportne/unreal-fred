"""Block CY near Dixon."""

from . import cypublic
from .civic import pediment
from .districtfronts import (
    District,
    house,
    secondary,
    solar_bank,
)
from .fronts import BUFF, CREAM, MIST, Design, c, h
from .nfronts import porch
from .rfronts import YELLOW
from .westfronts import walls

PROTECTED = ()
PORCHES = {
    2316293: (0, 2, "Zinc"),
    2316306: (0, 2, "Zinc"),
    2316361: (0, 0, "Zinc"),
    2317631: (2, 0, "Zinc"),
    2317644: (2, 2, "Zinc"),
}
PLANS = {
    **secondary(
        (
            2316339,
            2316368,
            2316371,
            2316453,
            2316465,
            2316486,
            2316523,
            2316532,
            2317594,
            2317597,
            2317600,
            2317610,
            2317611,
            2317613,
            2317618,
            2317622,
            2317625,
            2317626,
        )
    ),
    2316304: house(0, "Whitewash", align=0, cross=True, bays=2),
    2316320: house(0, MIST, align=0, cross=True, bays=2),
    2316337: house(
        2, CREAM, bays=1, align=2, fold="hip", extra={0: (1, None), 3: (3, None)}
    ),
    2316369: house(0, CREAM, align=0, fold="hip", balconies=(0,), paint="Mahogany"),
    2316392: house(0, "Whitewash", align=0, cross=True),
    2316410: house(0, BUFF, align=1),
    2316449: house(
        4,
        "Whitewash",
        align=4,
        fold="hip",
        extra={0: (3, None), 6: (3, None), 7: (3, None), 10: (3, None), 16: (3, None)},
    ),
    2316483: house(
        0,
        "Whitewash",
        "redroof",
        align=0,
        cross=True,
        pitch=0.619,
        extra={11: (1, None)},
    ),
    2316509: house(5, CREAM, align=5, fold="hip"),
    2316541: house(14, "Whitewash", align=14, fold="hip", bays=5, extra={17: (4, 2)}),
    2317596: house(0, "Whitewash", align=0, fold="hip", bays=5, extra={1: (2, 0)}),
    2317601: Design("Whitewash", 1, 0, 2, None, "Zinc", garage=True, align=0),
    2317605: Design(
        c.BRICK,
        2,
        1,
        11,
        (2, 5, 8),
        "Sash",
        "Sash",
        align=1,
        pitch=0.361,
        extra={0: (3, 1), 3: (11, None)},
    ),
    2317607: house(
        4, "Whitewash", align=4, fold="hip", bays=5, balconies=(4,), extra={3: (5, 2)}
    ),
    2317612: house(6, YELLOW, align=6, fold="hip"),
    2317616: house(
        3,
        BUFF,
        stories=2,
        bays=1,
        align=3,
        fold="hip",
        door=None,
        extra={2: (1, None), 4: (1, None), 0: (0, None)},
    ),
    2317619: house(
        10, BUFF, bays=5, door=1, align=10, fold="hip", extra={8: (2, None)}
    ),
    2317621: house(0, "Whitewash", stories=1, door=None, align=0),
    2317623: house(2, CREAM, align=2, fold="hip", extra={1: (6, None)}),
    2317628: house(
        7,
        YELLOW,
        align=7,
        fold="hip",
        shutters=False,
        extra={1: (2, None), 6: (2, None)},
    ),
    2317633: house(2, "Whitewash", align=2, fold="hip"),
    2317639: house(2, BUFF, align=2, fold="hip", bays=5),
}


def gallery(mesh, p, left, right, level, paint, group):
    j = h.Timber(mesh, p)
    z = level + 3.35
    j.box("Ivory", left, right, z - 0.186, z + 0.157, 2.089, -0.052)
    j.box(paint, left - 0.05, right + 0.05, z + 3.017, z + 3.284, 2.106, -0.036)
    j.box(c.SLATE, left - 0.14, right + 0.14, z + 3.284, z + 3.416, 2.182, -0.025)
    count = 4 if right - left < 9 else 6
    for k in range(count):
        x = left + 0.251 + (right - left - 0.502) * k / (count - 1)
        h.column(j, x, 1.849, group.grade(p, x, 1.849) - 0.107, z - 0.169, 0.137)
        h.column(j, x, 1.849, z + 0.157, z + 3.023, 0.137)
    j.box(paint, left + 0.232, right - 0.232, z + 1.157, z + 1.263, 1.925, 1.769)
    n = round((right - left) * 5.4)
    for k in range(n):
        x = left + 0.251 + (right - left - 0.502) * k / (n - 1)
        j.box("Whitewash", x - 0.028, x + 0.028, z + 0.153, z + 1.157, 1.889, 1.811)
    for x in (left + 0.251, right - 0.251):
        j.box(paint, x - 0.067, x + 0.067, z + 1.157, z + 1.263, 1.821)
        for k in range(9):
            d = 0.16 + 0.186 * k
            j.box(
                "Whitewash",
                x - 0.033,
                x + 0.033,
                z + 0.153,
                z + 1.16,
                d + 0.033,
                d - 0.033,
            )


class Dixon(District):
    def site(self, i):
        if i != 2317616:
            return super().site(i)
        q = walls(super().site(i))[2]
        pts = h.outline("VGIN:2317616")
        return h.sh.Polygon(
            [
                pts[0],
                pts[1],
                q.pt(-0.027, 0, -0.914)[:2],
                q.pt(0.921, 0, 0)[:2],
                q.pt(q.w - 0.921, 0, 0)[:2],
                q.pt(q.w + 0.027, 0, -0.914)[:2],
            ]
        )

    def build(self, key):
        mesh, panels = (
            self.piece(self.site(2317616), PLANS[2317616])
            if key == "VGIN:2317616"
            else super().build(key)
        )
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i in (2316361, 2317607):
            if i == 2316361:
                from collections import defaultdict

                mesh = defaultdict(list)
                p = walls(self.site(2316369))[0]
                z = self.grade(p, p.w / 2) + 6.82
            color = "Mahogany" if i == 2316361 else "Whitewash"
            left, right = (3.914, p.w) if i == 2316361 else (0.156, p.w - 0.156)
            gallery(mesh, p, left, right, z - 6.82, color, self)
        if i == 2317623:
            from dataclasses import replace

            q = replace(p, origin=p.pt(p.w / 2 - 2.177, 0, 0), w=4.354)
            porch(mesh, q, 1.57, z - 4.124, 2, "Zinc", 0.669, ground=cypublic)
        if i == 2317628:
            porch(mesh, p, 1.594, z - 3.921, 4, c.SLATE, ground=cypublic)
        if i == 2317639:
            porch(mesh, p, 1.557, z - 3.95, 6, "Zinc", ground=cypublic)
        if i == 2317596:
            porch(mesh, p, 1.661, z - 3.862, 6, "Zinc", ground=cypublic)
        if i == 2316410:
            solar_bank(mesh, key, self.site(i), d, z, 8, 1)
        if i == 2317619:
            pediment(mesh, p, z - 0.103, 4.957, 1.772, 4.751, c.SLATE, "Ivory")
        if i in (2316541, 2317612, 2317619, 2317628, 2317633, 2317639):
            u, v, _ = c.street(p.pt(0.989, 0, -4.943))
            h.kit.stack(mesh, u, v, z - 0.109, z + 3.657, 0.851)
        if i in (2316449, 2316483):
            porch(mesh, p, 1.756, z - 3.84, 4, "Zinc", ground=cypublic)

        return mesh, panels


group = Dixon(
    "CY",
    cypublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(
        2316337,
        2316392,
        2316410,
        2316509,
        2316541,
        2317612,
    ),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
