"""Block GY in the western and northern residential expansion."""

from . import gypublic
from .civic import pediment
from .districtfronts import (
    cornice,
    secondary,
)
from .fronts import BUFF, Design, c, h
from .westfronts import canopy, mechanical, walls

PROTECTED = ()
PORCHES = {2320406: (3, 2, "Zinc")}
PLANS = {
    **secondary((), aligned=True),
    2320367: Design(
        BUFF,
        2,
        3,
        5,
        2,
        c.SLATE,
        align=7,
        fold="hip",
        extra={0: (4, None), 5: (0, None), 7: (9, None)},
    ),
    2320405: Design(
        "Whitewash",
        2,
        1,
        7,
        3,
        "Tar",
        "Sash",
        workshop=True,
        full_lights=((1, 2), (1, 4)),
        extra={0: (6, None), 2: (5, None), 3: (7, 3)},
        raise_eave=0.466,
    ),
    2320423: Design(
        "Limewash",
        1,
        1,
        4,
        1,
        "Membrane",
        extra={2: (3, None), 3: (3, None)},
        workshop=True,
    ),
}


from .arcades import Dropoff


class Stafford(Dropoff):
    canopy = (2320367, 5, 8)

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
        if i == 2320367:
            from dataclasses import replace

            j = h.Timber(mesh, p)
            for dx in (-4.472, -1.651, 1.651, 4.472):
                x = p.w / 2 + dx
                h.column(j, x, 1.518, self.grade(p, x, 1.518) - 0.157, z - 0.331, 0.2)
            j.box(
                "Ivory",
                p.w / 2 - 4.871,
                p.w / 2 + 4.871,
                z - 0.369,
                z + 0.02,
                1.841,
                -0.087,
            )
            pediment(mesh, replace(p, origin=p.pt(0, 0, 1.722)), z, 9.84, 2.272, 3.856)
            top = z - 2.179
            edge = self.shelter(mesh, top, 0.482, c.SLATE, "Ivory")[5]
            k = h.Timber(mesh, edge)
            for x in (5.24, 11.517, 18.09):
                for y in (-0.717, -7.56):
                    k.box(
                        BUFF,
                        x - 0.248,
                        x + 0.248,
                        self.grade(edge, x, y) - 0.169,
                        top - 0.411,
                        y + 0.264,
                        y - 0.264,
                    )
        if i == 2320405:
            cornice(mesh, self.site(i), d, z - 6.82 - d.raise_eave, levels=False)
            mechanical(
                mesh,
                [
                    (652.14, -1821.92, 1.237),
                    (659.244, -1826.178, 1.077),
                    (651.55, -1826.229, 0.748),
                ],
                z,
            )
            north = walls(self.site(i))[3]
            canopy(
                mesh,
                north,
                z - 3.61,
                "Sash",
                2.417,
                north.w / 2 - 3.394,
                north.w / 2 + 3.394,
            )

        return mesh, panels


group = Stafford("GY", gypublic, PLANS, porches=PORCHES, protected=PROTECTED)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
