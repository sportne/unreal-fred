"""Block IR in the western and northern residential expansion."""

from . import irpublic
from .civic import pediment
from .districtfronts import (
    District,
    house,
    secondary,
)
from .fronts import BUFF, CREAM, MIST, c, h
from .westfronts import mechanical, walls

PROTECTED = (2322300,)
PORCHES = {}
from .fronts import PAINT

ASH = PAINT + "SoAsh_03f2c62ad6868ce5"
PLANS = {
    **secondary((), aligned=True),
    2322284: house(0, "Whitewash", c.SLATE, 3, 1, align=1, cover=True),
    2322290: house(0, CREAM, "Zinc", 3, 1, align=1),
    2322288: house(
        5,
        c.BRICK,
        c.SLATE,
        5,
        3,
        align=5,
        pitch=0.327,
        extra={4: (3, None), 6: (3, None)},
        cover=False,
        shutters=False,
    ),
    2322298: house(1, "InfillBrick", "Tar", 7, 2, shutters=False, extra={2: (7, None)}),
    2322304: house(6, BUFF, c.SLATE, 3, 2, align=7, fold="hip", cover=True),
    2322307: house(6, "Limewash", c.SLATE, 3, 2, align=7),
    2322310: house(2, c.BRICK, c.SLATE, 3, 1, align=2, fold="hip"),
    2322315: house(2, CREAM, "Zinc", 3, 1, align=2, cover=True),
    2322317: house(4, MIST, c.SLATE, 3, 2, align=3),
    2322320: house(2, "Whitewash", "Tar", 3, 1, storefront=True, shutters=False),
    2322323: house(8, "InfillBrick", ASH, 3, 2, align=7, fold="hip"),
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

            if i == 2322288:
                for u, v in ((-114.031, -2287.639), (-125.884, -2290.409)):
                    h.kit.stack(mesh, u, v, z - 1.16, z + 4.127, 1.19)
            if i == 2322288:
                q = next(q for q in panels if q.mat == "HouseDoor")
                j = h.Timber(mesh, q)
                j.box("Sash", -2.87, 2.87, 2.644, 2.97, q.depth + 1.82, q.depth - 0.043)
            if i == 2322298:
                from .districtfronts import inset_hip

                roof = inset_hip(mesh, p, z, 0.09, 10.87, 15.13, c.LIB + "tan")
                pediment(
                    mesh, roof, z + 0.254, 4.15, 1.399, 4.37, c.LIB + "tan", d.wall
                )
                mechanical(mesh, [(-140, -2306, 1.414), (-136, -2311, 1.116)], z)

        return mesh, panels


group = Stafford(
    "IR",
    irpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2322290, 2322310),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
