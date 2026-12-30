"""Block GK in the western and northern residential expansion."""

from . import gkpublic
from .districtfronts import (
    District,
    house,
    secondary,
)
from .fronts import BUFF, CREAM, MIST, Design, c, h
from .westfronts import walls

PROTECTED = ()
PORCHES = {
    2309528: (0, 4, "Zinc"),
    2309533: (4, 4, "Zinc"),
    2309534: (1, 2, "Zinc"),
    2309537: (1, 2, "Zinc"),
    2309540: (3, 2, "Zinc"),
    2309545: (1, 2, "Zinc"),
    2309551: (0, 2, "Zinc"),
    2309561: (1, 2, "Zinc"),
}
PLANS = {
    **secondary(
        (2309522, 2309529, 2309530, 2309536, 2309539, 2309544, 2309548, 2309556),
        aligned=True,
    ),
    2309514: house(1, "Whitewash", align=1, bays=5, stories=1),
    2309520: house(
        1, CREAM, align=1, fold="hip", stories=1, extra={3: (1, None), 5: (1, None)}
    ),
    2309524: Design("Whitewash", 1, 9, 3, None, c.SLATE, align=9),
    2309532: house(0, BUFF, align=0, fold="hip", extra={2: (3, None)}),
    2309535: house(
        1, "Whitewash", align=1, fold="hip", extra={3: (3, None), 4: (3, None)}
    ),
    2309543: house(3, c.BRICK, align=3, bays=5, stories=1),
    2309546: house(8, MIST, align=8, stories=1, extra={10: (2, None), 7: (3, None)}),
    2309553: house(7, "Whitewash", align=7, extra={5: (1, None)}),
    2309558: house(10, CREAM, align=11, stories=1, bays=1),
    2309560: house(11, MIST, align=11, fold="hip"),
    2309565: house(5, "Whitewash", align=5, stories=1, cross=True),
    2309569: house(5, c.BRICK, align=5),
    2309570: house(6, "Whitewash", align=6, stories=1, extra={4: (1, None)}),
    2309571: Design("Whitewash", 1, 1, 3, None, c.SLATE, align=1),
    2309582: house(3, CREAM, align=3, bays=5, stories=1),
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
        if i in (2309514, 2309543, 2309569):
            u, v, _ = c.street(p.pt(0.29 * p.w, 0, -3.757))
            h.kit.stack(mesh, u, v, z - 0.32, z + 3.427, 0.841)

        return mesh, panels


group = Stafford(
    "GK",
    gkpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2309514, 2309535, 2309553, 2309565, 2309569, 2309582),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
