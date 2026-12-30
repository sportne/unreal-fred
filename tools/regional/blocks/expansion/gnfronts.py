"""Bridgewater workshops, with light roll-ups and multi-light office fronts."""

from dataclasses import replace

from . import gnpublic
from .districtfronts import (
    District,
    cornice,
    secondary,
)
from .fronts import BUFF, CREAM, Design, c
from .westfronts import mechanical, walls

PROTECTED = ()
PORCHES = {}
PLANS = {
    **secondary((2320289,), aligned=True),
    2320267: Design(
        BUFF,
        1,
        15,
        4,
        2,
        "Tar",
        garage=True,
        paint="Sash",
        faces={7: "Whitewash", 9: "Whitewash"},
        extra={3: (1, None), 7: (3, 1), 9: (4, 2)},
    ),
    2320295: Design(
        "Whitewash",
        1,
        7,
        4,
        1,
        c.SLATE,
        align=8,
        fold="well",
        pitch=0.459,
        garage=True,
        extra={8: (4, None)},
    ),
    2320301: Design(
        CREAM,
        1,
        9,
        8,
        4,
        "Tar",
        garage=True,
        paint="Flashing",
        faces={1: "RoseInfill", 3: "RoseInfill", 5: "RoseInfill"},
        raise_eave=0.91,
        extra={0: (2, 1), 1: (6, 2), 3: (4, 1), 5: (4, 1), 11: (6, None)},
    ),
    2320304: Design("Whitewash", 1, 3, 1, None, "Zinc", align=0, garage=True),
    2320320: Design(
        "Limewash", 1, 0, 4, 1, "Tar", garage=True, extra={1: (2, None), 5: (2, None)}
    ),
}


class Stafford(District):
    def facade(self, mesh, panels, wall, i, recipe, base, level, cap):
        # Keep sectional doors on the vehicle side. The glazed returns face
        # the opposite aisle, where there is no access for more roll-ups.
        # Leave the narrow side lights beside the two return corners.
        if (
            recipe.garage
            and i != recipe.front
            and (recipe.front == 9 or recipe.front == 15 and i not in (2, 17))
        ):
            recipe = replace(recipe, workshop=True)
        return super().facade(mesh, panels, wall, i, recipe, base, level, cap)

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
        if i in (2320267, 2320301, 2320320):
            cornice(mesh, self.site(i), d, z - 3.47 - d.raise_eave)
        if i == 2320267:
            mesh[c.LIB + "tan"] = mesh.pop(c.LIB + "Tar")
            for edge in (7, 9):
                face = walls(self.site(i))[edge]
                c.Joinery(mesh, face).box(
                    "Flashing", 0, face.w, z - 0.674, z - 0.527, 0.314
                )
        if i == 2320295:
            from .folded import FoldedRoof

            top = FoldedRoof(
                self.site(i), 0, d.fold, z, walls(self.site(i))[8].n, d.pitch
            )
            mechanical(
                mesh,
                [(556.19, -1634.42, 1.019)],
                top.height(c.xyz(556.19, -1634.42, 0)[:2]),
            )
        if i == 2320301:
            mechanical(mesh, [(592.22, -1650.79, 1.247), (610.49, -1640.22, 1.213)], z)

        return mesh, panels


group = Stafford("GN", gnpublic, PLANS, porches=PORCHES, protected=PROTECTED)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
