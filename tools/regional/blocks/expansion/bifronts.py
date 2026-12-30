"""Block BI between Hawke and Pitt."""

from . import bipublic
from .districtfronts import District, cornice, house, secondary, wing
from .fronts import BLUE, BUFF, CREAM, MIST, Design, c, check_panel, h
from .rfronts import YELLOW
from .vfronts import OLIVE
from .westfronts import canopy, mechanical, walls

PROTECTED = ()
PORCHES = {
    2324481: (2, 2, "Zinc"),
    2324488: (0, 2, "Zinc"),
    2324492: (4, 2, "Zinc"),
    2324497: (3, 2, "Zinc"),
}
PLANS = {
    **secondary((2324505,)),
    2324467: Design(
        CREAM,
        1,
        0,
        5,
        2,
        "Zinc",
        align=1,
        pitch=0.234,
        extra={1: (9, (2, 6)), 2: (3, 1)},
        raise_eave=1.131,
    ),
    2324473: house(3, "Whitewash", cross=True),
    2324477: house(4, MIST, fold="hip", extra={3: (5, 2)}),
    2324480: house(0, BUFF, stories=1),
    2324482: Design(
        BUFF, 1, 1, 6, 1, "Tar", garage=True, extra={0: (3, 1)}, raise_eave=1.548
    ),
    2324484: Design("Whitewash", 1, 1, 3, 1, "Tar", garage=True),
    2324486: house(8, MIST, cross=True),
    2324491: house(2, "Whitewash", fold="hip", bays=5),
    2324500: house(2, OLIVE, "Zinc", cross=True),
    2324535: Design(CREAM, 1, 0, 5, 2, "Membrane"),
}


class Pitt(District):
    def build(self, key):
        if key != "VGIN:2324535":
            mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i == 2324491:
            h.kit.stack(mesh, 24.17, -511.745, z - 0.718, z + 4.131, 0.916)
        if i == 2324482:
            cornice(mesh, self.site(i), d, z - 3.47 - d.raise_eave)
            u = c.east(68.11, -522.745, z)
            j = h.Timber(mesh, u)
            for n in range(9):
                x = n * 1.513
                check_panel(
                    self.site(i),
                    key,
                    [
                        u.pt(a, 0, b)
                        for a, b in (
                            (-1.426, x),
                            (1.426, x),
                            (1.426, x + 1.433),
                            (-1.426, x + 1.433),
                        )
                    ],
                )
                j.box("Sash", -1.426, 1.426, 0.0, 0.107, x + 1.433, x)
        if i == 2324535:
            parts = (
                wing(
                    key,
                    [0, 1, 2, 11, 12, 13],
                    Design(
                        CREAM,
                        1,
                        0,
                        5,
                        2,
                        "Membrane",
                        extra={13: (9, (2, 6))},
                        raise_eave=1.371,
                        ribbon=True,
                    ),
                ),
                wing(
                    key,
                    [2, 3, 10, 11],
                    Design(BUFF, 1, 2, 2, None, "Tar", raise_eave=0.729),
                ),
                wing(
                    key,
                    [3, 4, 5, 6, 7, 10],
                    Design(
                        "Whitewash",
                        1,
                        4,
                        7,
                        3,
                        "Zinc",
                        garage=True,
                        fold=2,
                        align=4,
                        cross=True,
                        pitch=0.238,
                        extra={5: (7, 3)},
                        raise_eave=2.121,
                    ),
                ),
                wing(
                    key,
                    [7, 8, 9, 10],
                    Design(
                        CREAM,
                        1,
                        7,
                        5,
                        2,
                        "Zinc",
                        align=7,
                        pitch=0.276,
                        raise_eave=1.428,
                    ),
                ),
            )
            mesh, panels = self.sections(self.site(i), parts)
            shape, d = parts[0]
            q = walls(shape)[d.front]
            level = self.grade(q, q.w / 2)
            cornice(mesh, shape, d, level)
            mechanical(
                mesh,
                [(62.25, -571.22, 1.518), (74.11, -575.26, 1.948)],
                level + 3.47 + d.raise_eave,
            )
            wall = walls(self.site(i))[1]
            j = h.Timber(mesh, wall)
            for n, finish in enumerate(
                (BUFF, MIST, "Mahogany", YELLOW, "InfillBrick", BLUE, CREAM)
            ):
                x = n * wall.w / 7
                j.box(
                    finish,
                    x,
                    x + wall.w / 7 - 0.042,
                    level + 2.846,
                    level + 4.275,
                    0.083,
                    -0.051,
                )
            canopy(mesh, q, level + 2.78, "Sash", 1.355)

        return mesh, panels


group = Pitt("BI", bipublic, PLANS, porches=PORCHES, protected=PROTECTED)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
