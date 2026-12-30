"""Block IH in the western and northern residential expansion."""

from . import ihpublic
from .districtfronts import (
    District,
    cornice,
    secondary,
)
from .fronts import BUFF, Design, h
from .westfronts import walls

PROTECTED = (2317674,)
PORCHES = {}
PLANS = {
    **secondary((), aligned=True),
    2317671: Design(
        BUFF, 1, 0, 1, 0, "Tar", raise_eave=0.594, extra={2: (2, None)}, closed=(1, 3)
    ),
    2317672: Design(BUFF, 1, 0, 1, None, "Tar", raise_eave=6.17),
}


class Stafford(District):
    def facade(self, mesh, panels, wall, i, d, base, level, cap):
        from .beatson import panel_band

        if d.raise_eave == 6.17:
            n = 2 if wall.w < 6 else 3
            openings = [
                (wall.w * (k + 0.5) / n, 0.834, cap - 1.974, 0.777, "")
                for k in range(n)
            ]
            panel_band(mesh, panels, wall, i, 0, d.wall, base, cap, openings)
        elif i == 2:
            panel_band(
                mesh,
                panels,
                wall,
                i,
                0,
                d.wall,
                base,
                cap,
                [(x, 1.274, level + 1.011, 1.274, "") for x in (4.319, 10.689)],
            )
        else:
            super().facade(mesh, panels, wall, i, d, base, level, cap)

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

            cornice(mesh, self.site(i), d, self.grade(p, p.w / 2))
            if i == 2317671:
                j = h.Timber(mesh, p)
                for x in (2.96, 7.53, 11.99):
                    j.box(
                        "Whitewash",
                        x - 1.07,
                        x + 1.07,
                        z - 0.031,
                        z + 0.377,
                        -1.177,
                        -3.317,
                    )
                    j.box(
                        "Sash",
                        x - 0.924,
                        x + 0.924,
                        z + 0.361,
                        z + 0.437,
                        -1.323,
                        -3.171,
                    )
                    for k in range(6):
                        l = x - 0.816 + k * 0.315
                        j.box("Zinc", l, l + 0.049, z + 0.43, z + 0.48, -1.265, -3.19)

        return mesh, panels


group = Stafford("IH", ihpublic, PLANS, porches=PORCHES, protected=PROTECTED)
POOL = (2317673,)
REGIONAL = group.ids + POOL
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
