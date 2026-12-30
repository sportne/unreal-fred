"""Block DV near Pelham."""

from . import dvpublic
from .districtfronts import (
    District,
    dormer_row,
    house,
    secondary,
    solar_bank,
)
from .fronts import BLUE, BUFF, CREAM, MIST, c, h
from .westfronts import walls

PROTECTED = (2320857, 2320877, 2321009, 2321074)
PORCHES = {
    2320799: (0, 2, "Zinc"),
    2320811: (0, 2, "Zinc"),
    2320820: (0, 2, "Zinc"),
    2320833: (0, 2, "Zinc"),
    2320853: (0, 2, "Zinc"),
    2320863: (0, 2, "Zinc"),
    2320851: (1, 2, "Zinc"),
    2320886: (1, 2, "Zinc"),
    2320925: (1, 2, "Zinc"),
    2320978: (1, 2, "Zinc"),
    2320946: (3, 2, "Zinc"),
    2320954: (3, 2, "Zinc"),
    2320973: (3, 2, "Zinc"),
    2320965: (4, 4, "Zinc"),
}
PLANS = {
    **secondary(
        (
            2320818,
            2320830,
            2320832,
            2320843,
            2320850,
            2320875,
            2320888,
            2320889,
            2320893,
            2320894,
            2320900,
            2320902,
            2320911,
            2320913,
            2320914,
            2320920,
            2320924,
            2320933,
            2320937,
            2320942,
            2320948,
            2320950,
            2320951,
            2320952,
            2320960,
            2320961,
            2320963,
            2320966,
            2320968,
            2320976,
            2320981,
            2320984,
            2320988,
            2320991,
            2320998,
            2321000,
            2321003,
            2321005,
            2321006,
            2321010,
            2321011,
            2321012,
            2321018,
            2321019,
            2321028,
            2321030,
            2321032,
            2321034,
            2321042,
            2321052,
            2321054,
            2321055,
        )
    ),
    2320812: house(0, "Whitewash", align=0, cross=True, stories=1),
    2320827: house(0, MIST, align=0, cross=True, stories=1),
    2320838: house(0, "Whitewash", align=0, cross=True),
    2320847: house(0, CREAM, align=0, cross=True),
    2320865: house(1, "Whitewash", align=1, cross=True, stories=1),
    2320881: house(0, MIST, align=0, cross=True),
    2320884: house(0, CREAM, align=0, cross=True, stories=1),
    2320890: house(1, MIST, align=1, cross=True, stories=1),
    2320898: house(1, "Whitewash", align=1, cross=True, stories=1),
    2320904: house(1, CREAM, align=1, stories=1, door=None),
    2320928: house(5, MIST, align=5, cross=True),
    2320932: house(7, "Whitewash", align=7, stories=1, bays=1, extra={9: (2, None)}),
    2320941: house(1, CREAM, bays=1, align=1, cross=True, extra={2: (1, None)}),
    2320943: house(3, MIST, align=3, cross=True, stories=1),
    2320945: house(1, "Whitewash", align=1, cross=True, stories=1),
    2320953: house(3, "Whitewash", align=3, cross=True, stories=1),
    2320956: house(5, BUFF, align=5),
    2320962: house(3, CREAM, align=3, cross=True),
    2320964: house(3, MIST, align=3, cross=True),
    2320969: house(3, "Whitewash", align=3, cross=True),
    2320975: house(7, CREAM, "DeepPine", bays=5, align=7),
    2320983: house(3, "Whitewash", align=3, fold="hip"),
    2320990: house(1, "Whitewash", "redroof", align=1),
    2320996: house(3, BUFF, align=3, cross=True),
    2321004: house(5, "Whitewash", align=5, cross=True, extra={7: (2, None)}),
    2321007: house(5, "Whitewash", align=5, cross=True),
    2321021: house(11, CREAM, align=11),
    2321024: house(1, "Whitewash", align=1, stories=1, extra={3: (3, None)}),
    2321026: house(9, MIST, align=9, fold="hip"),
    2321036: house(3, CREAM, align=3),
    2321037: house(4, c.BRICK, align=4, pitch=0.527),
    2321046: house(5, "Whitewash", align=5, cross=True),
    2321048: house(
        10, c.BRICK, align=10, pitch=0.444, extra={8: (2, None), 9: (3, None)}
    ),
    2321049: house(13, BLUE, align=13),
    2321056: house(4, c.BRICK, align=4, pitch=0.493),
    2321067: house(2, "Whitewash", align=2, fold="hip"),
}


class Pelham(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i == 2320956:
            solar_bank(mesh, key, self.site(i), d, z, 6, 3)
        if i in (2321037, 2321048, 2321056):
            dormer_row(mesh, self.site(i), d, z, 2, 0.938)
            q = walls(self.site(i))[d.front]
            u, v, _ = c.street(q.pt(0.949, 0, -4.64))
            if self.site(i).covers(h.sh.Point(c.xyz(u, v, 0)[:2])):
                h.kit.stack(mesh, u, v, z - 0.381, z + 4.621, 1.086)

        return mesh, panels


group = Pelham(
    "DV",
    dvpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(
        2320890,
        2320928,
        2320945,
        2320956,
        2320964,
        2320983,
        2321004,
        2321007,
        2321021,
        2321026,
        2321036,
        2321046,
        2321049,
    ),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
