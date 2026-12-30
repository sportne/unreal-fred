"""Block JK in the western and northern residential expansion."""

from . import jkpublic
from .districtfronts import (
    District,
    house,
    secondary,
)
from .fronts import CREAM, c
from .westfronts import canopy, walls

PROTECTED = ()
PORCHES = {}
PLANS = {
    **secondary((), aligned=True),
    2307502: house(
        5, CREAM, "Tar", 5, 1, storefront=True, shutters=False, raise_eave=1.577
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

            from .districtfronts import roof_rim

            roof_rim(mesh, self.site(i), z, c.SLATE, 2.349, 1.145)
            canopy(mesh, p, z - 1.63, "Sash", 1.398)

        return mesh, panels


group = Stafford("JK", jkpublic, PLANS, porches=PORCHES, protected=PROTECTED)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
