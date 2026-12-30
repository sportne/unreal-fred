"""Block DW near Pelham."""

from . import dwpublic
from .districtfronts import (
    District,
    dormer_row,
    house,
    secondary,
)
from .fronts import BUFF, CREAM, MIST, c, h
from .westfronts import walls

PROTECTED = ()
PORCHES = {2320958: (1, 4, "Zinc"), 2320970: (1, 4, "Zinc"), 2321031: (2, 4, "Zinc")}
PLANS = {
    **secondary(
        (
            2320939,
            2320974,
            2320977,
            2320979,
            2320980,
            2320982,
            2320986,
            2320987,
            2320992,
            2320993,
            2320994,
            2320995,
            2320999,
            2321001,
            2321002,
            2321013,
            2321014,
            2321017,
            2321020,
            2321022,
            2321023,
            2321029,
            2321033,
            2321038,
            2321058,
        )
    ),
    2320940: house(0, c.BRICK, align=0, fold="hip", extra={1: (3, None)}),
    2320957: house(2, CREAM, align=2, stories=1, fold="hip"),
    2320971: house(0, MIST, align=0, stories=1),
    2320972: house(1, CREAM, align=1, stories=1),
    2320985: house(1, "Whitewash", align=1, cross=True),
    2320989: house(0, BUFF, align=0, stories=1),
    2321008: house(4, "Whitewash", align=4, pitch=0.54, stories=1),
    2321015: house(
        11, c.BRICK, align=11, stories=1, extra={9: (1, None), 0: (3, None)}
    ),
    2321016: house(4, "Whitewash", align=4, pitch=0.54, stories=1),
    2321025: house(2, "Whitewash", align=2, pitch=0.588, stories=1),
    2321027: house(5, CREAM, align=5, stories=1),
    2321040: house(5, "InfillBrick", align=5, stories=1, extra={7: (1, None)}),
    2321041: house(2, "Whitewash", align=2, pitch=0.563, stories=1),
    2321051: house(2, "tan", align=2, stories=1, fold="hip"),
    2321065: house(2, "InfillBrick", align=2, stories=1),
}


class Pelham(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i in (2321008, 2321016, 2321025, 2321041):
            dormer_row(mesh, self.site(i), d, z, 2, 0.945)
            if i != 2321041:
                u, v, _ = c.street(p.pt(0.923, 0, -3.985))
                h.kit.stack(mesh, u, v, z - 0.118, z + 3.716, 0.957)

        return mesh, panels


group = Pelham(
    "DW",
    dwpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2320957, 2320971, 2320989, 2321025, 2321051),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
