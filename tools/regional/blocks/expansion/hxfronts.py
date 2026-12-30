"""Block HX in the western and northern residential expansion."""

from . import hxpublic
from .districtfronts import (
    District,
    cornice,
    secondary,
)
from .fronts import BLUE, MIST, PAINT, Design, c, h
from .westfronts import canopy, mechanical, walls

PROTECTED = ()
PORCHES = {}
PLANS = {
    **secondary((2322225, 2322229), aligned=True),
    2322201: Design(
        MIST,
        1,
        0,
        7,
        2,
        "Zinc",
        align=0,
        pitch=0.154,
        service_bays=((0, 4), (0, 5)),
        raise_eave=0.665,
    ),
    2322227: Design(c.BRICK, 1, 3, 5, 2, "Membrane", storefront=True, raise_eave=0.887),
    2322246: Design(
        "Whitewash",
        1,
        0,
        9,
        4,
        "tan",
        # A shallow fall from the existing center seam keeps the curb of
        # each roof light above the field and embedded at its base.
        align=3,
        pitch=0.004,
        storefront=True,
        extra={1: (9, 1)},
        raise_eave=1.246,
    ),
}


class Stafford(District):
    def service_wall(self, mesh, p, z, bays):
        paint = PAINT + "SoWhiteDoor_0fd2d960e9993074"
        j = h.Timber(mesh, p)
        spacing = p.w / bays
        for k in range(1, bays):
            x = k * spacing
            j.box(
                paint,
                x - 0.085,
                x + 0.085,
                self.grade(p, x) - 0.176,
                z - 0.265,
                0.094,
                -0.042,
            )
        j.box(BLUE, 0, p.w, z - 0.584, z - 0.416, 0.132, -0.031)
        for k in range(1, bays, 4):
            x = (k + 0.5) * spacing
            j.box(BLUE, x - 0.816, x + 0.816, z - 1.561, z - 0.926, 0.071, -0.026)
            for step in range(5):
                t = z - 1.498 + step * 0.113
                j.box("Zinc", x - 0.756, x + 0.756, t, t + 0.051, 0.124, 0.069)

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

            j = h.Timber(mesh, p)
            if i == 2322227:
                cornice(mesh, self.site(i), d, z - 4.677, levels=False)
                canopy(mesh, p, z - 1.294, BLUE, 2.736, 0.277, p.w - 0.277)
                for x in (0.513, p.w * 0.304, p.w * 0.696, p.w - 0.513):
                    j.box(
                        "Ivory",
                        x - 0.068,
                        x + 0.068,
                        self.grade(p, x, 2.388) - 0.153,
                        z - 1.234,
                        2.476,
                        2.308,
                    )
                mechanical(mesh, [(236.54, -1992.82, 1.026)], z)
            if i == 2322246:
                cornice(mesh, self.site(i), d, z - 5.036, levels=False)
                edges = walls(self.site(i))
                for side in (2, 3):
                    self.service_wall(mesh, edges[side], z, round(edges[side].w / 3.7))
                for a, b in ((0.17, 3.83), (4.03, 5.0), (5.17, 8.82)):
                    canopy(mesh, p, z - 1.715, BLUE, 1.446, p.w * a / 9, p.w * b / 9)
                j.box("Zinc", 17.656, 17.876, z - 0.054, z + 0.218, -0.409, -38.662)
                for delta in (8, 16, 24, 32):
                    for x in (6.44, 13.6, 22.4, 29.5):
                        j.box(
                            "Zinc",
                            x - 0.823,
                            x + 0.823,
                            z - 0.077,
                            z + 0.242,
                            -delta + 1.529,
                            -delta - 1.529,
                        )
                        j.box(
                            "Sash",
                            x - 0.762,
                            x + 0.762,
                            z + 0.227,
                            z + 0.293,
                            -delta + 1.48,
                            -delta - 1.48,
                        )
                for x in (4, 21, 30):
                    u, v, _ = c.street(p.pt(x, 0, -19.507))
                    mechanical(mesh, [(u, v, 0.736)], z)

        return mesh, panels


group = Stafford("HX", hxpublic, PLANS, porches=PORCHES, protected=PROTECTED)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
