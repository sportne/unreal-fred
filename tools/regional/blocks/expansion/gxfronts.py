"""Block GX in the western and northern residential expansion."""

from . import gxpublic
from .districtfronts import (
    District,
    cornice,
    secondary,
)
from .fronts import CREAM, Design, c, h
from .westfronts import mechanical, walls

PROTECTED = ()
PORCHES = {2320366: (1, 2, "Zinc")}
PLANS = {
    **secondary((), aligned=True),
    2320384: Design(
        CREAM,
        1,
        3,
        14,
        (1, 5, 9, 12),
        "Tar",
        workshop=True,
        raise_eave=1.649,
        extra={
            5: (10, (2, 7)),
            0: (7, None),
            6: (9, None),
            11: (5, 2),
            13: (4, 1),
            15: (5, None),
        },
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
        if i == 2320384:
            from .districtfronts import arcade

            cornice(mesh, self.site(i), d, z - 3.47 - d.raise_eave)
            for k, count in [(3, 14), (5, 10)]:
                arcade(
                    mesh, walls(self.site(i))[k], z - 1.241, count, self.grade, CREAM
                )
            j = h.Timber(mesh, p)
            j.box("Whitewash", 2.36, p.w - 2.37, z - 0.061, z + 0.058, -2.128, -31.44)
            for k in (3, 5):
                q = walls(self.site(i))[k]
                units = []
                for t in range(5):
                    u, v, _ = c.street(
                        q.pt(q.w * (t + 0.5) / 5, 0, -22.67 + 3.1 * (t % 2))
                    )
                    units.append((u, v, 1.51 if t % 2 else 1.251))
                mechanical(mesh, units, z + (0.061 if k == 3 else 0))

        return mesh, panels


group = Stafford("GX", gxpublic, PLANS, porches=PORCHES, protected=PROTECTED)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
