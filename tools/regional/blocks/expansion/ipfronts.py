"""Block IP in the western and northern residential expansion."""

from . import ippublic
from .districtfronts import (
    District,
    house,
    secondary,
    wing,
)
from .fronts import CREAM, Design, h
from .westfronts import walls

PROTECTED = ()
PORCHES = {}
PLANS = {
    **secondary((), aligned=True),
    2322277: house(3, CREAM, align=3, cover=True),
    2322286: house(
        3, "Limewash", align=3, pitch=0.47, extra={2: (2, None)}, cover=True
    ),
    2322303: house(8, CREAM, align=3, cover=True),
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

            if i == 2322286:
                mesh, panels = self.sections(
                    self.site(i),
                    (
                        wing(key, [1, 2, 3, 4, 5], d),
                        wing(
                            key,
                            [1, 5, 6, 7, 0],
                            Design("Whitewash", 1, 7, 5, None, "Tar", ribbon=True),
                        ),
                    ),
                )
            point = {
                2322277: (-175.84, -2206.1),
                2322286: (-191.98, -2234.1),
                2322303: (-219.25, -2264.76),
            }[i]
            h.kit.stack(mesh, *point, z - 0.41, z + 3.281)

        return mesh, panels


group = Stafford("IP", ippublic, PLANS, porches=PORCHES, protected=PROTECTED)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
