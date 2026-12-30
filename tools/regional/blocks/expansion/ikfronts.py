"""Block IK in the western and northern residential expansion."""

from . import ikpublic
from .districtfronts import (
    District,
    cornice,
    house,
    secondary,
)
from .fronts import BUFF, Design, c
from .westfronts import canopy, mechanical, walls

PROTECTED = ()
PORCHES = {2317474: (1, 2, "Zinc"), 2317525: (0, 2, "Zinc"), 2317531: (2, 2, "Zinc")}
PLANS = {
    **secondary((), aligned=True),
    2317484: Design(BUFF, 1, 7, 3, 1, "Tar", garage=True, service_finish="Sash"),
    2317496: Design(
        c.BRICK,
        1,
        0,
        7,
        (1, 4),
        "Membrane",
        "Sash",
        storefront=True,
        extra={3: (3, 1)},
        raise_eave=1.037,
    ),
    2317528: house(
        0, c.BRICK, leaf_width=0.916, align=1, fold="hip", extra={1: (5, 2)}
    ),
    2317530: Design(c.BRICK, 1, 3, 2, None, c.SLATE, "Sash", align=2),
    2317536: house(0, c.BRICK, align=5, fold="hip", extra={3: (3, 1)}),
    2317537: Design(
        BUFF, 1, 1, 1, None, c.SLATE, align=2, garage=True, service_finish="Sash"
    ),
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

            if i == 2317496:
                cornice(mesh, self.site(i), d, self.grade(p, p.w / 2))
                mechanical(
                    mesh,
                    [
                        c.street(p.pt(x, 0, -8.37))[:2] + (0.936,)
                        for x in (4.31, 9.39, 14.66, 19.331, 24.64)
                    ],
                    z,
                )
                for k in d.door:
                    x = (k + 0.5) * p.w / 7
                    canopy(mesh, p, z - 1.6, "Zinc", 1.077, x - 1.948, x + 1.948)

        return mesh, panels


group = Stafford("IK", ikpublic, PLANS, porches=PORCHES, protected=PROTECTED)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
