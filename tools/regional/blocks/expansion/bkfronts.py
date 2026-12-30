"""Block BK near Frederick and Lafayette."""

from . import bkpublic
from .districtfronts import District, cornice, house, secondary
from .fronts import BLUE, BUFF, CREAM, Design, h
from .westfronts import canopy, mechanical, walls

PROTECTED = ()
PORCHES = {2316612: (1, 6, "Zinc"), 2316623: (2, 2, "Zinc"), 2316638: (2, 4, "Zinc")}
PLANS = {
    **secondary((2316655,)),
    2316636: Design(
        CREAM,
        1,
        7,
        5,
        0,
        "Tar",
        "Sash",
        extra={9: (9, 4), 0: (3, 1)},
        garage=True,
        raise_eave=2.279,
    ),
    2316643: house(
        4, BLUE, bays=3, extra={3: (5, 2)}, fold="hip", align=4, pitch=0.578
    ),
    2316647: Design("Whitewash", 1, 2, 1, None, "Zinc"),
    2316653: Design("InfillBrick", 1, 0, 1, None, "redroof"),
    2316656: house(2, "Whitewash", bays=3),
    2316679: Design(
        BUFF,
        1,
        2,
        5,
        2,
        "Tar",
        "DeepPine",
        extra={4: (3, 1)},
        ribbon=True,
        raise_eave=0.926,
    ),
}


class Frederick(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i in (2316636, 2316679):
            level = z - d.floors * 3.35 - d.raise_eave - 0.12
            cornice(mesh, self.site(i), d, level)
            if i == 2316679:
                side = walls(self.site(i))[4]
                canopy(mesh, side, z - 1.288, "Ivory", 0.967)
            else:
                mechanical(mesh, [(172.43, 693.59, 1.084)], z)
                # Square tower on the short Charles return. The contrast band
                # wraps all four corners below a pair of projecting ledges.
                q = walls(self.site(i))[4]
                x = q.w / 2
                j = h.Timber(mesh, q)
                j.box(
                    "Whitewash",
                    x - 2.25,
                    x + 2.25,
                    z - 0.438,
                    z + 8.346,
                    -0.093,
                    -4.593,
                )
                for k in range(2):
                    for n in range(10):
                        a = x - 2.25 + 0.45 * n
                        b = -0.093 - 0.45 * n
                        low = z + 6.951 + 0.45 * k
                        color = "Sash" if (k + n) % 2 else "Ivory"
                        for y in (-0.061, -4.578):
                            j.box(color, a, a + 0.45, low, low + 0.45, y, y - 0.054)
                        for t in (x - 2.283, x + 2.233):
                            j.box(color, t, t + 0.052, low, low + 0.45, b, b - 0.45)
                j.box(
                    "Ivory", x - 2.407, x + 2.407, z + 7.974, z + 8.393, 0.057, -4.746
                )
                j.box("Tar", x - 2.431, x + 2.431, z + 8.393, z + 8.488, 0.106, -4.782)

        return mesh, panels


group = Frederick("BK", bkpublic, PLANS, porches=PORCHES, protected=PROTECTED)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
