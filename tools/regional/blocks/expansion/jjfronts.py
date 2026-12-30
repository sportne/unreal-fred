"""Block JJ in the western and northern residential expansion."""

from . import jjpublic
from .districtfronts import (
    District,
    house,
    secondary,
)
from .fronts import c
from .westfronts import canopy, mechanical, walls

PROTECTED = ()
PORCHES = {}
PLANS = {
    **secondary((), aligned=True),
    2307460: house(
        2,
        c.BRICK,
        "Membrane",
        7,
        2,
        door=4,
        workshop=True,
        shutters=False,
        raise_eave=0.634,
        extra={1: (5, None), 8: (4, None)},
        service_bays=((2, 1), (2, 2)),
        service_finish="RetailGlass",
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

            from .decks import service_apron

            service_apron(mesh, panels, self.grade)
            canopy(mesh, p, z - 3.777, "Sash", 1.911, 1.53, 29.21)
            mechanical(mesh, [(1784, -632, 1.394), (1793, -631, 1.355)], z)

        return mesh, panels


group = Stafford("JJ", jjpublic, PLANS, porches=PORCHES, protected=PROTECTED)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
