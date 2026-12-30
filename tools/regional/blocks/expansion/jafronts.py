"""Block JA in the western and northern residential expansion."""

from . import japublic
from .districtfronts import (
    District,
    house,
    secondary,
)
from .fronts import CREAM, c, h
from .westfronts import walls

PROTECTED = ()
PORCHES = {2307254: (0, 2, "Zinc"), 2307262: (2, 2, "Zinc")}
from .beatson import Nolan

RUNS = (
    ((-0.84, 0.53), (2307062, 2307065, 2307070, 2307071, 2307073, 2307076)),
    ((-0.84, 0.53), (2307080, 2307083, 2307090, 2307094, 2307107, 2307119)),
    ((-0.84, 0.53), (2307133, 2307140, 2307148, 2307155, 2307164)),
    ((-0.84, 0.53), (2307182, 2307189, 2307197, 2307204)),
)
town = Nolan("JA", japublic, RUNS, corners=None)
PLANS = {
    **town.units,
    **secondary((), aligned=True),
    2307267: house(2, CREAM, c.SLATE, 5, 2, align=2, door=1, pitch=0.42, gable=5.583),
}


class Stafford(District):
    def build(self, key):
        if key in town.targets:
            return town.build(key)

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

            if i == 2307267:
                u, v, _ = c.street(p.pt(0.715, 0, -6.417))
                h.kit.stack(mesh, u, v, z - 0.46, z + 4.525)

        return mesh, panels


group = Stafford("JA", japublic, PLANS, porches=PORCHES, protected=PROTECTED)
STRIPS = (
    2307064,
    2307068,
    2307074,
    2307077,
    2307082,
    2307092,
    2307108,
    2307120,
    2307145,
    2307165,
    2307181,
    2307188,
    2307205,
)
REGIONAL = group.ids + STRIPS
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
