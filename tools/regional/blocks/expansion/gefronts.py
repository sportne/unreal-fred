"""Block GE in the western and northern residential expansion."""

from . import gepublic
from .districtfronts import (
    District,
    cornice,
    house,
    secondary,
)
from .fronts import BUFF, Design, c, h
from .westfronts import mechanical, walls

PROTECTED = ()
PORCHES = {2307511: (1, 2, "Zinc"), 2310664: (3, 2, "Zinc")}
PLANS = {
    **secondary((2310696,), aligned=True),
    2310634: Design(
        BUFF,
        1,
        1,
        11,
        6,
        "Tar",
        storefront=True,
        extra={2: (9, 3), 6: (5, 2), 7: (7, 3), 5: (4, 2)},
    ),
    2310667: Design(
        c.BRICK,
        1,
        6,
        7,
        3,
        "Tar",  # Level eaves for the two joined slate hips below.
        extra={12: (5, 2), 2: (11, 6), 1: (0, None), 0: (3, 1)},
        storefront=True,
    ),
    2310689: Design(
        BUFF,
        1,
        0,
        9,
        4,
        "Tar",
        storefront=True,
        extra={1: (4, 2), 4: (7, 4), 7: (3, None)},
    ),
    2310693: Design("Limewash", 1, 0, 5, None, "Zinc", align=0, garage=True),
    2310705: house(5, "Whitewash", align=5, stories=1),
    2310726: Design(
        c.BRICK,
        2,
        6,
        5,
        2,
        c.SLATE,
        align=7,
        fold="hip",
        extra={5: (7, 3), 7: (7, None)},
    ),
}


def corner_hips(mesh, key, z):
    """Turn the ridge at the elbow, following both narrow wings of the strip."""
    t = h.outline(key)
    west = c.xyz(1586.7, -850.21, z + 2.28)
    elbow = c.xyz(1562.61, -851.73, z + 2.28)
    north = c.xyz(1563.39, -883.3, z + 2.28)
    # Each eave edge slopes to one ridge point. Fill the adjoining triangle
    # whenever the ridge advances, leaving a valley over the splayed corner.
    tips = [west] * 2 + [elbow] + [north] * 3 + [elbow] * 4 + [west] * 5
    del mesh[c.LIB + "Tar"]
    for i, tip in enumerate(tips):
        a, b = (*t[i], z), (*t[(i + 1) % len(t)], z)
        c.add(mesh, c.SLATE, a, b, tip)
        if tip != tips[i - 1]:
            c.add(mesh, c.SLATE, a, tip, tips[i - 1])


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
        if i == 2310634:
            t = h.outline(key)
            split = tuple(x * 0.201 + y * 0.799 for x, y in zip(t[1], t[2]))
            a = (
                h.sh.Polygon([t[0], t[1], split, *t[7:]]),
                Design(
                    BUFF,
                    1,
                    1,
                    9,
                    4,
                    "redroof",
                    align=1,
                    fold="hip",
                    storefront=True,
                    extra={0: (3, 1), 3: (7, 3), 2: (0, None)},
                ),
            )
            b = (
                h.sh.Polygon([*t[4:8], split, *t[2:4]]),
                Design(
                    BUFF,
                    1,
                    5,
                    9,
                    4,
                    "Tar",
                    storefront=True,
                    extra={3: (0, None), 2: (5, 2), 1: (4, 2)},
                ),
            )
            mesh, panels = self.sections(self.site(i), [a, b])
            mechanical(
                mesh,
                [(1560.3, -833.69, 1.229), (1566.77, -842.54, 1.329)],
                self.grade(walls(b[0])[5], walls(b[0])[5].w / 2) + 3.79,
            )
        if i == 2310667:
            corner_hips(mesh, key, z)
        if i == 2310689:
            cornice(mesh, self.site(i), d, z - 3.79)
            mechanical(mesh, [(1526.34, -877.63, 1.431), (1517.37, -879.17, 1.162)], z)

        return mesh, panels


group = Stafford("GE", gepublic, PLANS, porches=PORCHES, protected=PROTECTED)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
