"""Block BD by Jackson and Lafayette."""

from . import bdpublic
from .districtfronts import District, cornice, secondary, wing
from .fronts import BUFF, CREAM, TEAL, Design, c, h
from .westfronts import canopy, mechanical, walls

PROTECTED = ()
PORCHES = {}
PLANS = {
    **secondary(()),
    2316599: Design(
        CREAM, 2, 0, 7, 3, "Tar", storefront=True, extra={3: (7, 3), 6: (3, 1)}
    ),
    2316602: Design("Whitewash", 1, 3, 3, 1, "Tar"),
    2316631: Design(BUFF, 1, 2, 3, 1, "Zinc", garage=True, align=2, raise_eave=0.779),
    2316633: Design(
        "Whitewash",
        1,
        0,
        4,
        1,
        "Zinc",
        garage=True,
        align=0,
        pitch=0.341,
        raise_eave=1.13,
    ),
    2316648: Design(
        "Whitewash", 1, 1, 5, 2, "Membrane", extra={4: (7, 3)}, raise_eave=1.927
    ),
    2316657: Design(
        "InfillBrick",
        1,
        17,
        5,
        2,
        "Tar",
        garage=True,
        extra={2: (3, 1)},
        raise_eave=1.141,
    ),
    2316668: Design(BUFF, 1, 3, 3, 1, "Zinc", align=3, garage=True, raise_eave=1.234),
    2316690: Design("Whitewash", 1, 33, 9, 4, "Tar"),
}


class Jackson(District):
    def build(self, key):
        if key not in ("VGIN:2316633", "VGIN:2316690"):
            mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i == 2316599:
            canopy(mesh, p, z - 4.554, "Sash", 1.086)
        if i == 2316648:
            for q in walls(self.site(i)):
                j = h.Timber(mesh, q)
                j.box("InfillBrick", 0, q.w, z - 6.719, z - 4.819, 0.069, -0.04)
        if i == 2316657:
            canopy(mesh, p, z - 1.653, "Zinc", 1.366)
        if i == 2316633:
            mesh, panels = self.sections(
                self.site(i),
                (
                    wing(key, list(range(15, 22)) + list(range(10)), d),
                    wing(
                        key,
                        list(range(9, 16)),
                        Design(
                            "InfillBrick",
                            1,
                            13,
                            3,
                            1,
                            "Tar",
                            garage=True,
                            raise_eave=0.856,
                        ),
                    ),
                ),
            )
        if i == 2316690:
            parts = (
                wing(
                    key,
                    list(range(48, 52)),
                    Design(
                        TEAL,
                        1,
                        50,
                        5,
                        2,
                        "tan",
                        align=50,
                        pitch=0.458,
                        fold="hip",
                        ribbon=True,
                        raise_eave=0.838,
                    ),
                ),
                wing(
                    key,
                    list(range(37, 49)) + [51, 52, 0, 1, 2, 3],
                    Design(
                        CREAM,
                        1,
                        52,
                        7,
                        3,
                        "Tar",
                        extra={0: (9, 6), 37: (5, 2)},
                        raise_eave=1.541,
                    ),
                ),
                wing(
                    key,
                    list(range(3, 20)) + [37],
                    Design(
                        "Whitewash",
                        1,
                        7,
                        5,
                        2,
                        "Zinc",
                        extra={3: (5, 2), 14: (5, 2)},
                        garage=True,
                        align=7,
                        fold=2,
                        pitch=0.321,
                        raise_eave=1.256,
                    ),
                ),
                wing(
                    key,
                    list(range(19, 25)) + [36, 37],
                    Design(
                        BUFF,
                        1,
                        21,
                        5,
                        2,
                        "Membrane",
                        garage=True,
                        raise_eave=1.591,
                        extra={22: (0, None)},
                    ),
                ),
                wing(
                    key,
                    list(range(24, 37)),
                    Design(
                        "Whitewash",
                        1,
                        33,
                        9,
                        (1, 4, 7),
                        "Tar",
                        extra={24: (0, None), 29: (3, 1), 31: (5, 2)},
                        raise_eave=1.823,
                    ),
                ),
            )
            mesh, panels = self.sections(self.site(i), parts)
            for j, (shape, recipe) in enumerate(parts):
                if recipe.roof not in ("Tar", "Membrane"):
                    continue
                wall = walls(shape)[recipe.front]
                level = self.grade(wall, wall.w / 2)
                cornice(mesh, shape, recipe, level)
                u, v, _ = c.street((*shape.representative_point().coords[0], 0))
                mechanical(mesh, [(u, v, 1.348)], level + 3.47 + recipe.raise_eave)

        return mesh, panels


group = Jackson("BD", bdpublic, PLANS, porches=PORCHES, protected=PROTECTED)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
