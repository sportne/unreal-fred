"""Block DX near Pelham."""

from . import dxpublic
from .districtfronts import (
    District,
    dormer_row,
    house,
    secondary,
)
from .fronts import BUFF, CREAM, MIST, Design, c, h
from .westfronts import walls

PROTECTED = (2321047, 2321059, 2321110)
PORCHES = {
    2321088: (0, 4, "Zinc"),
    2321099: (0, 2, "Zinc"),
    2321097: (0, 2, "Zinc"),
    2321113: (0, 2, "Zinc"),
}
PLANS = {
    **secondary(
        (
            2321060,
            2321063,
            2321068,
            2321072,
            2321073,
            2321079,
            2321089,
            2321094,
            2321096,
            2321103,
            2321107,
            2321111,
            2321121,
            2321122,
            2321128,
        )
    ),
    2321035: house(
        8, CREAM, align=8, stories=1, fold="hip", extra={5: (2, None), 7: (2, None)}
    ),
    2321062: house(3, "Whitewash", align=3, stories=1),
    2321070: house(0, "Whitewash", align=0, stories=1, pitch=0.612),
    2321071: house(3, BUFF, align=3, stories=1),
    2321083: house(2, "Whitewash", align=2, stories=1, pitch=0.538),
    2321090: house(0, MIST, align=0, fold="hip", stories=1, extra={1: (3, None)}),
    2321093: house(6, "Whitewash", bays=1, align=6, stories=1, pitch=0.532),
    2321098: house(0, CREAM, align=0, stories=1),
    2321104: house(4, BUFF, align=4, cross=True, stories=1, extra={6: (3, 1)}),
    2321116: house(0, CREAM, align=0, fold="hip", stories=1),
    2321118: house(7, BUFF, align=7, stories=1, extra={5: (1, None)}),
    2321124: house(0, CREAM, align=0, stories=1),
    2321136: house(
        15,
        c.BRICK,
        bays=5,
        align=15,
        fold="hip",
        extra={0: (3, None), 17: (2, None)},
        stories=1,
    ),
    2321086: Design("Whitewash", 1, 3, 1, None, c.SLATE, align=3, garage=True),
    2321080: Design("Whitewash", 1, 0, 1, None, "Zinc", align=0, garage=True),
}


class Pelham(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i in (2321070, 2321083):
            dormer_row(mesh, self.site(i), d, z, 2, 0.716)
        if i == 2321104:
            front = walls(self.site(i))[6]
            x = front.w / 2
            j = h.Timber(mesh, front)
            j.box(
                "Whitewash", x - 0.517, x + 0.517, z + 0.268, z + 0.988, 0.091, -0.068
            )
            for k in range(6):
                t = z + 0.333 + k * 0.098
                j.box("Sash", x - 0.421, x + 0.421, t, t + 0.063, 0.133, 0.079)
        if i == 2321093:
            dormer_row(mesh, self.site(i), d, z, 1, 0.716)

        return mesh, panels


group = Pelham(
    "DX",
    dxpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2321070, 2321062, 2321071),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
