"""Block GF in the western and northern residential expansion."""

from . import gfpublic
from .districtfronts import (
    District,
    cornice,
    house,
    secondary,
)
from .fronts import BUFF, CREAM, MIST, Design, c
from .westfronts import mechanical, walls

PROTECTED = (2310799,)
PORCHES = {2310764: (1, 2, "Zinc"), 2310776: (1, 2, "Zinc")}
PLANS = {
    **secondary((), aligned=True),
    2310738: Design("Whitewash", 1, 0, 2, None, "Zinc", garage=True, align=1),
    2310753: Design(
        BUFF,
        1,
        23,
        9,
        4,
        "Tar",
        storefront=True,
        extra={21: (3, 1), 22: (4, None), 13: (3, 1)},
    ),
    2310756: house(1, MIST, align=0),
    2310763: house(3, "Whitewash", align=4),
    2310772: Design("Whitewash", 1, 0, 3, None, "Zinc", align=0),
    2310773: house(10, CREAM, align=10, fold="hip", bays=5),
    2310774: house(4, MIST, align=4, stories=1),
    2310795: house(4, c.BRICK, align=1, extra={7: (5, None)}),
    2310813: Design(
        c.BRICK,
        1,
        0,
        9,
        4,
        c.SLATE,
        align=0,
        storefront=True,
        extra={6: (10, 5), 2: (3, 1)},
    ),
    2310819: house(
        10, "Whitewash", align=10, fold="hip", bays=5, extra={9: (5, 2), 11: (5, None)}
    ),
}


class Stafford(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = (
                self.grade(p, p.w / 2)
                + d.floors * 3.35
                + (0.44 if d.shop or d.storefront else 0.12)
                + d.raise_eave
            )
        if i == 2310753:
            cornice(mesh, self.site(i), d, z - 3.79)
            mechanical(mesh, [(1504.02, -939.36, 1.116), (1513.71, -937.17, 1.237)], z)

        return mesh, panels


group = Stafford(
    "GF",
    gfpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2310756, 2310763, 2310773),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
