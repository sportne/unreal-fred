"""Block DU near Pelham."""

from . import dupublic
from .civic import pediment
from .districtfronts import (
    District,
    house,
    secondary,
    wing,
)
from .fronts import BUFF, CREAM, MIST, Design, c, h
from .westfronts import canopy, mechanical, walls

PROTECTED = (2320967,)
PORCHES = {
    2320718: (0, 2, "Zinc"),
    2320727: (0, 2, "Zinc"),
    2320728: (1, 4, "Zinc"),
    2320750: (1, 4, "Zinc"),
    2320756: (1, 4, "Zinc"),
    2320823: (1, 4, "Zinc"),
    2320873: (1, 4, "Zinc"),
    2320899: (1, 4, "Zinc"),
    2320837: (1, 2, "Zinc"),
    2320802: (3, 2, "Zinc"),
    2320907: (3, 2, "Zinc"),
    2320931: (3, 2, "Zinc"),
    2320947: (3, 2, "Zinc"),
}
PLANS = {
    **secondary(
        (
            2320729,
            2320732,
            2320739,
            2320747,
            2320748,
            2320755,
            2320758,
            2320762,
            2320780,
            2320782,
            2320784,
            2320792,
            2320800,
            2320803,
            2320805,
            2320826,
            2320840,
            2320860,
            2320867,
            2320872,
            2320879,
            2320880,
            2320883,
            2320885,
            2320912,
            2320915,
            2320916,
            2320917,
            2320919,
            2320921,
            2320922,
            2320923,
            2320929,
        )
    ),
    2320723: house(
        4,
        c.BRICK,
        align=4,
        fold="hip",
        extra={11: (3, 1), 17: (3, None), 14: (7, None)},
    ),
    2320733: house(0, "Whitewash", bays=1, align=2, stories=1),
    2320734: house(1, CREAM, align=1, cross=True),
    2320745: house(0, CREAM, bays=1, align=2, stories=1),
    2320751: house(3, "Whitewash", align=3, cross=True),
    2320777: house(3, MIST, align=3, cross=True),
    2320778: house(3, "Whitewash", align=3, cross=True),
    2320781: house(0, c.BRICK, align=0, fold="hip", extra={9: (3, None)}),
    2320794: house(5, BUFF, align=5, stories=1),
    2320798: house(5, "Whitewash", bays=1, align=5, stories=1),
    2320804: house(1, "Whitewash", "redroof", bays=5, align=1, stories=1),
    2320817: house(3, CREAM, align=3, stories=1, cross=True),
    2320821: house(3, BUFF, align=3, stories=1, fold="hip"),
    2320835: house(5, "Whitewash", align=5, cross=True),
    2320836: house(1, CREAM, align=1, stories=1),
    2320841: house(8, MIST, align=8, cross=True),
    2320858: house(3, CREAM, align=3, cross=True),
    2320862: house(9, c.BRICK, align=9, fold="hip", extra={7: (2, None)}),
    2320866: house(1, "Whitewash", align=1, stories=1),
    2320887: house(7, BUFF, align=7, fold="hip"),
    2320895: house(1, MIST, align=1, cross=True),
    2320903: house(3, "Whitewash", align=3, cross=True),
    2320906: house(1, CREAM, bays=1, align=1, cross=True, extra={3: (1, None)}),
    2320909: house(3, c.BRICK, align=3, cross=True),
    2320918: house(1, "Whitewash", align=1),
    2320927: house(5, MIST, align=5, stories=1),
    2320938: house(11, "Whitewash", align=11, stories=1),
    2320944: house(3, CREAM, align=3, stories=1),
    2320955: house(7, MIST, align=7, stories=1),
    2320997: Design(
        c.BRICK,
        2,
        10,
        7,
        3,
        "DeepPine",
        "Sash",
        fold="well",
        align=10,
        pitch=0.716,
        storefront=True,
        extra={7: (2, None), 11: (3, None), 8: (3, None), 13: (0, None)},
    ),
}


class Pelham(District):
    def build(self, key):
        if key != "VGIN:2320997":
            mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i == 2320997:
            central = Design(
                c.BRICK,
                2,
                3,
                3,
                1,
                "DeepPine",
                "Sash",
                fold="well",
                align=3,
                pitch=0.541,
                extra={13: (3, None), 5: (0, None), 15: (0, None)},
                raise_eave=0.621,
            )
            west = Design(
                c.BRICK,
                2,
                0,
                7,
                None,
                "DeepPine",
                "Sash",
                fold="well",
                align=0,
                pitch=0.761,
                extra={2: (0, None)},
            )
            parts = [
                wing(key, list(range(5, 14)), d),
                wing(key, [2, 3, 4, 5, 13, 14, 15], central),
                wing(key, [0, 1, 2, 15], west),
            ]
            mesh, panels = self.sections(self.site(i), parts)
            from .folded import FoldedRoof

            for shape, design in parts[:2]:
                align = walls(shape)[design.align]
                front = walls(shape)[design.front]
                level = (
                    self.grade(front, front.w / 2)
                    + 6.82
                    + design.raise_eave
                    + (0.32 if design.storefront else 0)
                )
                roof = FoldedRoof(shape, 0, "well", level, align.n, design.pitch)
                a, b, l, r, _ = roof.cells[0]
                points = []
                for offset in (-0.13, 0.13):
                    xy = (
                        roof.xy(((a + b) / 2 + offset * (b - a), (l + r) / 2))
                        if b - a > r - l
                        else roof.xy(((a + b) / 2, (l + r) / 2 + offset * (r - l)))
                    )
                    u, v, _ = c.street((*xy, 0))
                    if shape.contains(h.sh.Point(xy)):
                        points.append((u, v, 0.847 if design.storefront else 1.235))
                mechanical(
                    mesh, points, roof.height(roof.xy(((a + b) / 2, (l + r) / 2)))
                )
            pediment(mesh, p, z + 0.21, 6.829, 1.187, 2.297, "DeepPine", c.BRICK)
            canopy(mesh, p, z - 3.531, "DeepPine", 2.046, 6.873, p.w - 6.873)
            side = walls(self.site(i))[8]
            t = self.grade(side, side.w / 2) + 3.427
            j = h.Timber(mesh, side)
            for x in (0.332, side.w - 0.332):
                j.box(
                    c.BRICK,
                    x - 0.201,
                    x + 0.201,
                    self.grade(side, x, 1.65) - 0.137,
                    t,
                    1.885,
                    1.46,
                )
            j.box("Ivory", -0.085, side.w + 0.085, t, t + 0.24, 1.922, -0.115)
            g = h.plane(side.pt(0, 0, 1.874)[:2], side.pt(side.w, 0, 1.874)[:2])
            pediment(mesh, g, t + 0.183, g.w, 1.412, 2.237, "DeepPine", c.BRICK)

        return mesh, panels


group = Pelham(
    "DU",
    dupublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(
        2320734,
        2320817,
        2320821,
        2320835,
        2320841,
        2320866,
        2320887,
        2320909,
        2320938,
        2320955,
    ),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
