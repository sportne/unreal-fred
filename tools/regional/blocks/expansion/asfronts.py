"""Block AS along the western streets."""

from . import aspublic
from .districtfronts import District, cornice, house, secondary, wing
from .fronts import BUFF, CREAM, PAINT, Design, c, h
from .westfronts import canopy, mechanical, walls

PROTECTED = (2311980, 2311981, 2312462)
PORCHES = {2312455: (1, 2, "Zinc"), 2312474: (3, 2, "Zinc")}
PLANS = {
    **secondary((2311974, 2311976, 2312451)),
    2311944: house(1, CREAM, "Zinc", stories=1, align=1),
    2311968: house(
        2,
        BUFF,
        PAINT + "ReBrown_2bd4802a05e398c3",
        stories=1,
        bays=7,
        align=2,
        ribbon=True,
        shutters=False,
        pitch=0.241,
    ),
    2311973: Design("Whitewash", 1, 0, 3, None, "Zinc", align=0),
    2311978: Design("Whitewash", 1, 3, 2, None, c.SLATE),
    2311979: Design(CREAM, 1, 2, 2, None, "Zinc"),
    2311982: Design(c.BRICK, 3, 25, 11, 5, "Membrane"),
    2312447: house(3, BUFF, stories=1, door=None),
    2312450: house(1, "Ivory", stories=1, door=None),
    2312454: house(5, BUFF, bays=5, fold="hip", extra={4: (9, 4)}),
    2312461: house(3, CREAM, cross=True, pitch=0.587),
    2312467: house(
        22, "Whitewash", bays=1, fold="steep", extra={16: (3, 1), 0: (3, 1)}
    ),
    2312477: house(5, "Whitewash", stories=1, cross=True),
}


class Hawke(District):
    def build(self, key):
        i = int(key[5:])
        if i != 2311982:
            mesh, panels = super().build(key)
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i == 2312467:
            canopy(mesh, p, z - 4.24, "Sash", 1.625)
        if i == 2311982:
            wings = (
                wing(
                    key,
                    list(range(37, 48)) + list(range(7)),
                    Design(
                        c.BRICK,
                        3,
                        2,
                        5,
                        2,
                        "Membrane",
                        "Sash",
                        extra={40: (5, 2), 43: (3, None)},
                        raise_eave=0.946,
                    ),
                ),
                wing(
                    key,
                    list(range(6, 12)) + list(range(32, 38)),
                    Design(
                        "InfillBrick",
                        2,
                        8,
                        3,
                        None,
                        "Membrane",
                        ribbon=True,
                        raise_eave=0.407,
                    ),
                ),
                wing(
                    key,
                    list(range(11, 26)) + list(range(28, 33)),
                    Design(
                        c.BRICK,
                        3,
                        14,
                        9,
                        4,
                        "Membrane",
                        "Sash",
                        extra={19: (1, 0), 30: (3, 1)},
                        raise_eave=0.944,
                    ),
                ),
                wing(
                    key,
                    list(range(25, 29)),
                    Design(
                        c.BRICK,
                        3,
                        25,
                        11,
                        5,
                        "Membrane",
                        "Sash",
                        extra={27: (9, 4), 26: (5, 2)},
                        raise_eave=0.536,
                    ),
                ),
            )
            mesh, panels = self.sections(self.site(i), wings)
            for panel in panels:
                if panel.mat != "HousePane":
                    continue
                j = h.Timber(mesh, panel)
                width = panel.w / 2
                j.box(
                    "Ivory",
                    -width - 0.116,
                    width + 0.116,
                    panel.h + 0.015,
                    panel.h + 0.144,
                    panel.depth + 0.137,
                )
                j.box(
                    "Ivory",
                    -width - 0.177,
                    width + 0.177,
                    panel.h + 0.144,
                    panel.h + 0.219,
                    panel.depth + 0.205,
                )
            for (shape, recipe), units in zip(
                wings,
                (
                    [(592.819, 79.014, 1.384), (587.31, 85.32, 1.614)],
                    [],
                    [(552.61, 111.32, 1.844), (562.705, 103.841, 1.179)],
                    [(535.61, 90.66, 1.324)],
                ),
            ):
                p = walls(shape)[recipe.front]
                level = self.grade(p, p.w / 2)
                cornice(mesh, shape, recipe, level)
                mechanical(
                    mesh,
                    units,
                    level + 3.35 * recipe.floors + 0.134 + recipe.raise_eave,
                )
                if recipe.door is not None:
                    x = p.w / 2
                    canopy(mesh, p, level + 2.634, "Ivory", 1.215, x - 2.346, x + 2.346)

        return mesh, panels


group = Hawke("AS", aspublic, PLANS, porches=PORCHES, protected=PROTECTED)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
