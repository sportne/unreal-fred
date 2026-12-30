"""Block BB by Jackson and Lafayette."""

from . import bbpublic
from .districtfronts import District, cornice, house, secondary
from .fronts import BLUE, BUFF, CREAM, Design, c, h
from .westfronts import canopy, mechanical, walls

PROTECTED = (2316788, 2316795)
PORCHES = {
    2316706: (2, 2, "Zinc"),
    2316719: (1, 2, "Zinc"),
    2316741: (2, 2, "Zinc"),
    2316761: (3, 2, "Zinc"),
    2316767: (4, 2, "Zinc"),
    2316771: (5, 2, "Zinc"),
    2316810: (3, 2, "Zinc"),
}
PLANS = {
    **secondary(
        (
            2316710,
            2316762,
            2316763,
            2316775,
            2316779,
            2316780,
            2316784,
            2316786,
            2316791,
            2316792,
            2316808,
        )
    ),
    2316697: Design(BUFF, 1, 1, 3, 1, "Membrane"),
    2316698: Design("Whitewash", 1, 1, 3, 1, "Tar", extra={0: (3, 1)}),
    2316699: Design("Whitewash", 1, 1, 2, 0, "Tar"),
    2316718: Design("InfillBrick", 2, 3, 3, 1, "Membrane", extra={8: (3, 1)}),
    2316734: Design(
        BUFF,
        2,
        3,
        5,
        2,
        "Tar",
        extra={1: (5, 2), 4: (13, (3, 9)), 11: (3, 1)},
        raise_eave=0.525,
    ),
    2316742: house(5, c.BRICK, "tan", align=6, door=0, extra={0: (2, 0), 2: (2, 0)}),
    2316750: house(12, c.BRICK, "tan", align=12, extra={10: (2, 0), 14: (2, 0)}),
    2316760: Design(BUFF, 1, 3, 3, 1, "Membrane", extra={4: (3, 1)}),
    2316765: house(3, c.BRICK, bays=5, door=(1, 3), align=3, extra={0: (3, 1)}),
    2316787: house(3, c.BRICK, align=3, extra={1: (3, 1), 5: (3, 1)}),
    2316798: house(3, CREAM, "Zinc", stories=1, door=None),
    2316799: house(9, BLUE, "Zinc", cross=True, align=9),
    2316804: Design(BUFF, 2, 7, 3, 1, "Tar", extra={8: (7, 3)}),
    2316807: house(5, CREAM, "redroof", align=5),
    2316814: house(5, "Whitewash", fold="hip", align=5, pitch=0.319),
    2316818: house(9, CREAM, "tan", fold="hip", align=9, pitch=0.363),
    2316820: house(3, "Whitewash", stories=1, door=None),
    2316837: house(3, CREAM, "redroof", align=3, cross=True),
    2316853: Design(BLUE, 3, 3, 5, 2, "Membrane", extra={5: (3, 1)}),
    2316891: Design(
        "Whitewash",
        1,
        10,
        5,
        2,
        "sage",
        storefront=True,
        extra={5: (3, 1)},
        align=10,
        pitch=0.279,
        raise_eave=0.245,
    ),
}


class Jackson(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i in (2316718, 2316734, 2316804, 2316853):
            cornice(mesh, self.site(i), d, z - 3.35 * d.floors - 0.12 - d.raise_eave)
            u, v, _ = c.street((*self.site(i).representative_point().coords[0], 0))
            mechanical(mesh, [(u, v, 1.118)], z)
        if i in (2316750, 2316742, 2316787, 2316765):
            u, v, _ = c.street((*self.site(i).representative_point().coords[0], 0))
            h.kit.stack(mesh, u, v, z - 0.412, z + 3.683, 0.834)
        if i == 2316891:
            canopy(mesh, p, z - 0.951, "DeepPine", 0.889)

        return mesh, panels


group = Jackson("BB", bbpublic, PLANS, porches=PORCHES, protected=PROTECTED)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
