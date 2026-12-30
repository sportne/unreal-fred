"""Block JB in the western and northern residential expansion."""

from . import jbpublic
from .districtfronts import (
    District,
    house,
    secondary,
)
from .fronts import BUFF, Design, c, h
from .westfronts import canopy, mechanical, walls

PROTECTED = ()
PORCHES = {2306480: (2, 2, "Zinc"), 2306487: (0, 3, "Zinc")}
PLANS = {
    **secondary(
        (2306389, 2306417, 2306469, 2306470, 2306471, 2306474, 2306476), aligned=True
    ),
    2306423: house(2, "Whitewash", "Tar", 2, 1, shutters=False),
    2306444: Design(
        BUFF,
        1,
        11,
        5,
        2,
        "Membrane",
        workshop=True,
        extra={15: (4, 1), 22: (9, 3), 24: (8, None), 29: (8, None)},
        raise_eave=3.524,
        service_bays=((11, 0), (11, 1), (11, 3), (11, 4)),
        service_finish="Sash",
    ),
    2306460: Design(
        "InfillBrick",
        1,
        1,
        5,
        2,
        "Tar",
        workshop=True,
        raise_eave=1.224,
        service_bays=((1, 3), (1, 4)),
    ),
    2306479: house(2, "Limewash", c.SLATE, 3, 1, align=3),
    2306494: house(7, BUFF, "Tar", 5, 1, storefront=True, shutters=False),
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

            if i in (2306444, 2306460):
                from .decks import service_apron

                service_apron(mesh, panels, self.grade)
                canopy(mesh, p, z - d.raise_eave - 0.14, "Zinc", 1.594)
            if i == 2306444:
                for edge in walls(self.site(i)):
                    h.Timber(mesh, edge).box(
                        "Ivory", 0, edge.w, z - 0.257, z + 0.108, 0.115, -0.095
                    )
                vents = []
                for u in range(2350, 2440, 13):
                    for v in range(15, 100, 14):
                        if (
                            self.site(i)
                            .buffer(-4)
                            .contains(h.sh.Point(c.xyz(u, v, 0)[:2]))
                        ):
                            vents.append((u, v, 1.218))
                mechanical(mesh, vents, z)

        return mesh, panels


group = Stafford("JB", jbpublic, PLANS, porches=PORCHES, protected=PROTECTED)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
