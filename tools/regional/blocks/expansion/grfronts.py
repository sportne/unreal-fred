"""Block GR in the western and northern residential expansion."""

from . import grpublic
from .civic import steps
from .districtfronts import (
    District,
    cornice,
    secondary,
)
from .fronts import Design, c
from .westfronts import canopy, mechanical, walls

PROTECTED = ()
PORCHES = {}
PLANS = {
    **secondary((), aligned=True),
    2322048: Design(
        c.BRICK,
        2,
        0,
        5,
        2,
        "Tar",
        "Sash",
        portal=True,
        portal_width=1.451,
        landing=0.381,
        extra={1: (7, None), 2: (5, 2), 7: (4, None)},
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
        if i == 2322048:
            cornice(mesh, self.site(i), d, z - 6.82)
            mechanical(
                mesh,
                [
                    (250.39, -1694.44, 1.091),
                    (248.7, -1698.89, 1.316),
                    (253.6, -1700.9, 1.227),
                ],
                z,
            )
            door = next(
                q for q in panels if q.mat == "HouseDoor" and q.indices == (0, 2, 0)
            )
            steps(mesh, door, 1.537, 3.255, 3)
            canopy(mesh, p, z - 3.747, "Sash", 2.36, p.w / 2 - 2.724, p.w / 2 + 2.724)

        return mesh, panels


group = Stafford("GR", grpublic, PLANS, porches=PORCHES, protected=PROTECTED)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
