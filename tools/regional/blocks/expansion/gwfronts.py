"""Block GW in the western and northern residential expansion."""

import math

from . import gwpublic
from .districtfronts import (
    District,
    cornice,
    secondary,
)
from .fronts import BUFF, CREAM, Design, c, h
from .westfronts import walls

PROTECTED = ()
PORCHES = {2320414: (1, 4, "Zinc")}
PLANS = {
    **secondary((), aligned=True),
    2320385: Design("Limewash", 1, 1, 2, None, "Zinc", align=1, garage=True),
    2320398: Design(BUFF, 1, 1, 5, 3, "Tar", storefront=True),
    2320407: Design("Whitewash", 1, 1, 4, 1, "Tar", garage=True),
    2320430: Design(CREAM, 1, 1, 8, 5, "Zinc", align=1, garage=True, pitch=0.322),
    2320452: Design(
        "Whitewash",
        2,
        10,
        11,
        6,
        "Membrane",
        workshop=True,
        ribbon=True,
        extra={
            0: (5, 1),
            2: (3, None),
            4: (0, None),
            11: (5, 2),
            14: (5, None),
            **{k: (1, None) for k in range(5, 10)},
        },
    ),
    2320494: Design(CREAM, 1, 3, 7, 2, "Tar", storefront=True, extra={4: (4, None)}),
}


class Stafford(District):
    def site(self, i):
        if i != 2320452:
            return super().site(i)
        # Use the same rounded envelope in the aperture clearance index
        # and in the walls. The old square corner blocks all ten lights.
        t = h.outline("VGIN:2320452")
        a, b, e = t[4:7]

        def toward(point):
            return tuple(
                x + 6.41 * (y - x) / math.dist(point, b) for x, y in zip(b, point)
            )

        start, stop = toward(a), toward(e)
        arc = [
            tuple(
                (1 - r) ** 2 * x + 2 * r * (1 - r) * y + r * r * w
                for x, y, w in zip(start, b, stop)
            )
            for r in (0, 0.2, 0.4, 0.6, 0.8, 1)
        ]
        return h.sh.Polygon([*t[:5], *arc, *t[6:]])

    def build(self, key):
        i = int(key[5:])
        if i == 2320452:
            mesh, panels = self.piece(self.site(i), PLANS[i])
        else:
            mesh, panels = super().build(key)
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = (
                self.grade(p, p.w / 2)
                + d.floors * 3.35
                + (0.44 if d.shop or d.storefront else 0.12)
                + d.raise_eave
            )
        if i == 2320452:
            cornice(mesh, self.site(i), d, z - 6.82, "Ivory")
            h.kit.stack(mesh, 527.72, -1794.79, z - 0.231, z + 5.278, 1.38)
            j = h.Timber(mesh, p)
            j.box("Sash", 1.81, p.w - 1.61, z - 0.071, z + 0.084, -2.073, -14.276)
        if i == 2320430:
            from .folded import FoldedRoof

            roof = FoldedRoof(self.site(i), 0, 1, z, p.n, d.pitch)
            for k in range(5):
                x = p.w * (k + 0.5) / 5
                corners = [
                    p.pt(x + a * 1.18, 0, -1.81 + b * 0.79)[:2]
                    for a, b in [(-1, 1), (1, 1), (1, -1), (-1, -1)]
                ]
                c.add(
                    mesh,
                    "RetailGlass",
                    *[(*xy, roof.height(xy) + 0.075) for xy in corners],
                )

        return mesh, panels


group = Stafford("GW", gwpublic, PLANS, porches=PORCHES, protected=PROTECTED)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
