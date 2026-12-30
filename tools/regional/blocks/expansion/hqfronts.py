"""Block HQ in the western and northern residential expansion."""

from . import hqpublic
from .districtfronts import (
    District,
    dormer_row,
    house,
    secondary,
)
from .fronts import CREAM, c, h
from .westfronts import walls

PROTECTED = (2322294,)
PORCHES = {}
PLANS = {
    **secondary((), aligned=True),
    2322296: house(2, CREAM, align=2, stories=1),
    2322299: house(4, CREAM, c.LIB + "pale", align=4, stories=1, fold="hip"),
    2322306: house(4, CREAM, c.LIB + "tan", align=4, stories=1, bays=5),
    2322322: house(9, "Whitewash", align=9, bays=5, stories=1, pitch=0.43),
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
        if i == 2322322:
            dormer_row(mesh, self.site(i), d, z, 3, 0.867)
        if i == 2322306:
            h.Timber(mesh, p).box(
                c.BRICK, 1.713, 2.417, z - 0.21, z + 3.718, -2.713, -3.417
            )

        return mesh, panels


group = Stafford("HQ", hqpublic, PLANS, porches=PORCHES, protected=PROTECTED)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
