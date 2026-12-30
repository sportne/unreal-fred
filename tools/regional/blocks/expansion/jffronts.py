"""Block JF in the western and northern residential expansion."""

from . import jfpublic
from .districtfronts import (
    District,
    dormer_row,
    house,
    secondary,
)
from .fronts import CREAM, c, h
from .westfronts import canopy, walls

PROTECTED = ()
PORCHES = {}
PLANS = {
    **secondary((), aligned=True),
    2316171: house(
        2,
        CREAM,
        "Tar",
        3,
        1,
        extra={0: (4, None), 4: (4, None), 8: (3, 1)},
        storefront=True,
        shutters=False,
        cover=True,
    ),
    2316172: house(1, "Whitewash", c.SLATE, 3, 1, align=1, pitch=0.59),
    2317681: house(
        0,
        "PortWine",
        c.SLATE,
        5,
        1,
        align=0,
        pitch=0.759,
        extra={4: (5, None)},
        paint="Sash",
    ),
}


class Stafford(District):
    def facade(self, mesh, panels, wall, i, d, base, level, cap):
        if d is not PLANS[2317681] or i != 4:
            return super().facade(mesh, panels, wall, i, d, base, level, cap)

        from .beatson import panel_band

        # The rear garden is about a metre above the river frontage.
        # Estimate shorter sash at a common head below the low eave.
        bays, _ = d.extra[i]
        lights = []
        for k in range(bays):
            x = wall.w * (k + 0.5) / bays
            if self.clear(wall, x - 0.66, x + 0.66, 0.78):
                lights.append((x, 1.08, level + 1.66, 1.15, ""))
        panel_band(mesh, panels, wall, i, 0, d.wall, base, cap, lights)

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

            if i == 2317681:
                dormer_row(mesh, self.site(i), d, z, 4, 0.863)
                for x in (-0.124, p.w + 0.123):
                    u, v, _ = c.street(p.pt(x, 0, -3.345))
                    h.kit.stack(mesh, u, v, z - 3.713, z + 4.529, 1.214)
                j = h.Timber(mesh, p)
                for edge in walls(self.site(i)):
                    h.Timber(mesh, edge).box(
                        "Ivory", 0, edge.w, z - 0.133, z + 0.033, 0.143, -0.015
                    )
                for pos in (0.064, p.w - 0.064):
                    j.box(
                        "Ivory",
                        pos - 0.065,
                        pos + 0.065,
                        self.grade(p, pos) - 0.079,
                        z,
                        0.102,
                        -0.013,
                    )
            if i == 2316171:
                for edge in walls(self.site(i)):
                    h.Timber(mesh, edge).box(
                        "Whitewash", 0, edge.w, z - 0.229, z + 0.09, 0.162, -0.068
                    )
                canopy(mesh, p, z - 0.714, "Zinc", 1.411)

        return mesh, panels


group = Stafford("JF", jfpublic, PLANS, porches=PORCHES, protected=PROTECTED)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
