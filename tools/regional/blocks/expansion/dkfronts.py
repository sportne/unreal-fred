"""Block DK near Littlepage."""

from . import dkpublic
from .civic import pediment
from .districtfronts import (
    District,
    dormer_row,
    house,
    secondary,
)
from .fronts import CREAM, MIST, c, h
from .nfronts import porch
from .rfronts import YELLOW
from .westfronts import walls

PROTECTED = ()
PORCHES = {}
PLANS = {
    **secondary((2311429, 2311436, 2311447, 2311458, 2311464, 2311468)),
    2311411: house(
        5, YELLOW, align=5, fold="hip", bays=1, extra={3: (1, None), 0: (4, None)}
    ),
    2311422: house(3, "Whitewash", align=3, cross=True),
    2311432: house(3, CREAM, align=3, cross=True),
    2311443: house(
        5, "PortWine", align=5, fold="hip", extra={6: (3, None), 8: (2, None)}
    ),
    2311492: house(3, "Whitewash", align=3, fold="hip", extra={0: (4, None)}),
    2311495: house(8, CREAM, align=8, cross=True),
    2311496: house(7, MIST, bays=1, align=7, cross=True),
    2311499: house(3, "Whitewash", align=3, cross=True),
    2311517: house(
        17,
        MIST,
        bays=5,
        align=17,
        fold="hip",
        pitch=0.583,
        extra={14: (3, 1), 19: (2, None), 21: (1, None)},
    ),
}


class Littlepage(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i == 2311411:
            porch(mesh, p, 1.897, z - 3.81, 2, "DeepPine", ground=dkpublic)
        if i == 2311443:
            a = h.Timber(mesh, walls(self.site(i))[6])
            a.box("Ivory", 1.915, 2.924, z - 0.418, z + 3.862, -0.772, -1.871)
            a.box("Whitewash", 1.837, 3.002, z + 3.777, z + 3.967, -0.69, -1.953)
        if i == 2311517:
            dormer_row(mesh, self.site(i), d, z, 2, 0.871)
            porch(mesh, p, 2.16, z - 3.806, 6, c.SLATE, ground=dkpublic)
            pediment(mesh, p, z - 0.074, 4.536, 1.276, 2.481, c.SLATE, "Ivory")

        return mesh, panels


group = Littlepage(
    "DK",
    dkpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2311422, 2311432, 2311492, 2311495, 2311499),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
