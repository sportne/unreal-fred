"""Block HE in the western and northern residential expansion."""

from . import hepublic
from .districtfronts import (
    District,
    cornice,
    secondary,
)
from .fronts import Design, c, h
from .westfronts import canopy, walls

PROTECTED = ()
PORCHES = {}
PLANS = {
    **secondary((), aligned=True),
    2320132: Design(
        c.BRICK,
        1,
        2,
        9,
        4,
        c.SLATE,
        "Sash",
        align=2,
        fold="hip",
        pitch=0.165,
        extra={1: (7, None), 3: (7, None), 0: (9, None)},
        raise_eave=0.35,
        full_lights=((2, 3), (2, 5)),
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
        if i == 2320132:
            cornice(mesh, self.site(i), d, z - d.raise_eave - 3.47)
            for x in (6.74, 12.5, 20.17):
                h.Timber(mesh, p).box(
                    "Ivory", x - 0.35, x + 0.35, z - 0.03, z + 1.357, -4.762, -5.53
                )
            canopy(mesh, p, z - 0.674, "Sash", 1.81, p.w / 2 - 4.64, p.w / 2 + 4.64)

        return mesh, panels


group = Stafford("HE", hepublic, PLANS, porches=PORCHES, protected=PROTECTED)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
