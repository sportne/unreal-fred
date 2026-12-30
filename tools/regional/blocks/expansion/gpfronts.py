"""Block GP in the western and northern residential expansion."""

from . import gppublic
from .districtfronts import (
    District,
    cornice,
    house,
    secondary,
    solar_bank,
)
from .fronts import BLUE, BUFF, CREAM, Design, c
from .westfronts import canopy, mechanical, walls

PROTECTED = ()
PORCHES = {2320416: (1, 4, "Zinc")}
PLANS = {
    **secondary((2320409, 2320412), aligned=True),
    2320356: Design(
        CREAM, 1, 1, 3, 1, "Tar", extra={4: (3, None), 7: (4, None)}, storefront=True
    ),
    2320362: Design("Whitewash", 1, 3, 2, 1, "Tar", garage=True, extra={0: (2, None)}),
    2320372: Design(
        BUFF,
        1,
        1,
        5,
        2,
        c.SLATE,
        align=1,
        storefront=True,
        extra={2: (4, None), 3: (5, None)},
    ),
    2320388: Design(
        CREAM, 1, 10, 3, 1, "Tar", extra={0: (6, None), 6: (2, None)}, storefront=True
    ),
    2320399: house(2, "Whitewash", align=1, stories=1),
    2320400: house(2, BLUE, align=1, stories=1, bays=1),
    2320402: Design(
        BUFF,
        1,
        2,
        3,
        1,
        "Membrane",
        extra={3: (5, 1), 5: (3, 1), 6: (10, None), 8: (3, None)},
        storefront=True,
        ribbon=True,
        paint="Sash",
        faces={8: "RoseInfill", 9: "RoseInfill", 11: "Whitewash"},
    ),
    2320424: Design(
        "Limewash", 1, 3, 2, 1, c.SLATE, align=7, extra={6: (2, None)}, garage=True
    ),
    2320444: Design(
        CREAM,
        1,
        7,
        5,
        2,
        "Tar",
        extra={4: (3, 1), 10: (4, 2), 3: (4, None), 2: (12, None)},
        storefront=True,
        workshop=True,
        faces={1: "Whitewash", 7: BUFF, 10: "Whitewash"},
        paint="Flashing",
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
        if i in (2320399, 2320400):
            solar_bank(mesh, key, self.site(i), d, z, 7, 1)
        if i == 2320372:
            from .folded import FoldedRoof

            roof = FoldedRoof(self.site(i), 0, 1, z, p.n, d.pitch)
            for k in range(4):
                x = p.w * (k + 0.5) / 4
                for mat, size, rise in [
                    ("Zinc", 0.875, 0.08),
                    ("RetailGlass", 0.783, 0.115),
                ]:
                    corners = [
                        p.pt(x + a * size, 0, -2.51 + b * size)[:2]
                        for a, b in [(-1, 1), (1, 1), (1, -1), (-1, -1)]
                    ]
                    c.add(mesh, mat, *[(*xy, roof.height(xy) + rise) for xy in corners])
        if i in (2320402, 2320444):
            cornice(mesh, self.site(i), d, z - 3.47)
            if i == 2320444:
                mesh[c.LIB + "tan"] = mesh.pop(c.LIB + "Tar")
                canopy(mesh, p, z - 1.014, "Flashing", 0.877, 0.27, p.w - 0.27)
            units = {
                2320402: [
                    (437.117, -1697.36, 1.334),
                    (431.234, -1699.2, 1.415),
                    (435.61, -1713.9, 1.037),
                ],
                2320444: [
                    (438.09, -1734.23, 1.182),
                    (425.54, -1738.88, 1.63),
                    (415.34, -1741.73, 1.134),
                ],
            }
            mechanical(mesh, units[i], z)

        return mesh, panels


group = Stafford(
    "GP", gppublic, PLANS, porches=PORCHES, protected=PROTECTED, porch_ids=(2320399,)
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
