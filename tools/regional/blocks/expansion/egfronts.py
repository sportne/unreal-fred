"""Block EG near Bunker."""

from . import egpublic
from .districtfronts import (
    District,
    cornice,
    dormer_row,
    house,
    secondary,
)
from .fronts import CREAM, MIST, c, h
from .westfronts import walls

PROTECTED = ()
PORCHES = {2321161: (0, 2, "Zinc"), 2321165: (2, 2, "Zinc")}
PLANS = {
    **secondary(
        (
            2321129,
            2321131,
            2321150,
            2321153,
            2321155,
            2321158,
            2321159,
            2321169,
            2321178,
            2321185,
            2321189,
        )
    ),
    2321117: house(0, CREAM, align=8, bays=1, stories=1),
    2321125: house(0, "Whitewash", align=0, stories=1),
    2321137: house(0, MIST, align=0, stories=1, pitch=0.538),
    2321147: house(3, CREAM, align=0, bays=1, extra={1: (1, None)}, stories=1),
    2321152: house(0, CREAM, align=0, stories=1),
    2321162: house(1, "Whitewash", "Zinc", bays=9, align=1, pitch=0.329, stories=1),
    2321170: house(2, c.BRICK, align=3, bays=1),
    2321174: house(6, CREAM, align=3, bays=1, stories=1),
    2321176: house(2, "Whitewash", align=2, stories=1),
    2321187: house(4, c.BRICK, align=4, stories=1),
    2321197: house(4, MIST, align=1, bays=1, stories=1),
    2321226: house(
        4,
        CREAM,
        "Tar",
        bays=5,
        extra={3: (6, None), 8: (1, None), 9: (1, None), 10: (1, None)},
    ),
}


class Bunker(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i == 2321137:
            dormer_row(mesh, self.site(i), d, z, 1, 0.926)
        if i == 2321226:
            cornice(mesh, self.site(i), d, self.grade(p, p.w / 2), "Sash", levels=False)
            x = p.w / 2
            j = h.Timber(mesh, p)
            j.box("Ivory", x - 2.66, x + 2.66, z - 0.03, z + 1.214, -6.229, -9.62)
            j.box("Tar", x - 2.89, x + 2.89, z + 1.207, z + 1.483, -6.033, -9.813)
            for t in (-1.77, -0.59, 0.59, 1.77):
                j.box(
                    "RetailDark",
                    x + t - 0.462,
                    x + t + 0.462,
                    z + 0.34,
                    z + 1.067,
                    -6.171,
                    -6.244,
                )

        return mesh, panels


group = Bunker(
    "EG",
    egpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2321125, 2321152, 2321176, 2321187, 2321226),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
