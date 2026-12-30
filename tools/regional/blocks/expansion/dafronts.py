"""Block DA near Sunken Road."""

from . import dapublic
from .districtfronts import (
    District,
    dormer_row,
    house,
    secondary,
)
from .fronts import BLUE, BUFF, CREAM, MIST, c
from .nfronts import porch
from .westfronts import walls

PROTECTED = ()
PORCHES = {
    2311049: (1, 4, "Zinc"),
    2311055: (1, 4, "Zinc"),
    2311082: (1, 4, "Zinc"),
    2311091: (9, 4, "Zinc"),
    2311125: (3, 2, "Zinc"),
}
PLANS = {
    **secondary(
        (
            2311051,
            2311058,
            2311061,
            2311062,
            2311064,
            2311072,
            2311073,
            2311075,
            2311076,
            2311077,
            2311078,
            2311079,
            2311083,
            2311085,
            2311092,
            2311095,
            2311097,
            2311099,
            2311101,
            2311102,
            2311103,
            2311104,
            2311105,
            2311109,
            2311110,
            2311111,
            2311112,
            2311114,
            2311115,
            2311117,
            2311118,
            2311119,
            2311120,
            2311127,
        )
    ),
    2311046: house(3, "Whitewash", align=3, fold="hip", extra={0: (4, None)}),
    2311054: house(1, MIST, align=1, cross=True),
    2311057: house(1, "Whitewash", align=1, fold="hip"),
    2311060: house(3, CREAM, "PortWine", align=3),
    2311066: house(1, "Whitewash", align=1, pitch=0.516, paint="PortWine"),
    2311068: house(3, BUFF, align=3, stories=1, pitch=0.539),
    2311074: house(3, "Whitewash", align=3, cross=True),
    2311080: house(1, MIST, align=1),
    2311086: house(5, CREAM, align=5, fold="hip", extra={0: (5, None)}),
    2311088: house(11, "Whitewash", bays=1, align=11, cross=True),
    2311093: house(1, c.BRICK, "PortWine", align=1, cross=True, pitch=0.609),
    2311096: house(1, CREAM, align=1, stories=1, fold="hip"),
    2311098: house(7, c.BRICK, align=7, fold="hip"),
    2311100: house(1, "Whitewash", "Zinc", align=1, stories=1, cross=True),
    2311106: house(7, MIST, bays=2, align=7, cross=True, extra={9: (1, None)}),
    2311107: house(1, BUFF, align=1, fold="hip", stories=1, extra={2: (4, None)}),
    2311116: house(3, CREAM, align=3, fold="hip"),
    2311123: house(7, "Whitewash", bays=5, align=7, fold="hip"),
    2311126: house(5, c.BRICK, bays=1, align=5, extra={3: (2, None)}),
    2311132: house(11, BLUE, align=11, cross=True),
    2311136: house(
        11, "Whitewash", align=11, bays=2, extra={9: (1, None), 6: (3, None)}
    ),
}


class Sunken(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i == 2311080:
            porch(mesh, p, 1.91, z - 3.761, 4, "Zinc", ground=dapublic)
        if i == 2311066:
            dormer_row(mesh, self.site(i), d, z, 2, 1.118)

        return mesh, panels


group = Sunken(
    "DA",
    dapublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(
        2311046,
        2311054,
        2311057,
        2311068,
        2311074,
        2311093,
        2311100,
        2311107,
        2311086,
        2311098,
        2311116,
        2311132,
    ),
)
PORCH_STRIP = (2311071,)
REGIONAL = group.ids + PORCH_STRIP
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
