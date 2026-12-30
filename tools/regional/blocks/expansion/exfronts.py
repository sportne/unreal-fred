"""Block EX near Germania."""

from . import expublic
from .districtfronts import (
    District,
    cornice,
    house,
    secondary,
)
from .fronts import BUFF, CREAM, MIST, Design, c
from .westfronts import canopy, walls

PROTECTED = ()
PORCHES = {2322041: (0, 4, "Zinc"), 2322063: (2, 2, "Zinc")}
PLANS = {
    **secondary((2322043, 2322045, 2322050, 2322052, 2322053, 2322060, 2322064)),
    2322034: house(
        0, "Whitewash", align=11, bays=2, extra={2: (2, None)}, gable=3.446, stories=2
    ),
    2322044: house(0, BUFF, align=0, bays=5, stories=1),
    2322051: house(0, MIST, align=1, stories=1),
    2322055: Design(
        c.BRICK,
        2,
        3,
        5,
        2,
        c.SLATE,
        "Sash",
        align=3,
        fold="hip",
        extra={1: (3, None), 5: (3, None), 7: (11, None), 2: (2, None), 4: (2, None)},
    ),
    2322062: house(2, "Whitewash", align=1, bays=1, stories=1),
    2322072: house(6, CREAM, align=9, bays=2, fold="hip"),
}


class Germania(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i == 2322055:
            cornice(mesh, self.site(i), d, self.grade(p, p.w / 2), levels=False)
            canopy(mesh, p, z - 4.057, "Sash", 1.821, p.w / 2 - 2.31, p.w / 2 + 2.31)

        return mesh, panels


group = Germania(
    "EX",
    expublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2322034, 2322051),
)
LAWN = (2322057, 2322059)
REGIONAL = group.ids + LAWN
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
