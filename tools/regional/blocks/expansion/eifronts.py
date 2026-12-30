"""Block EI near Bunker."""

from . import eipublic
from .districtfronts import (
    District,
    dormer_row,
    house,
    secondary,
)
from .fronts import BUFF, CREAM, MIST, c
from .westfronts import walls

PROTECTED = (2320037, 2320040)
PORCHES = {
    2320025: (1, 2, "Zinc"),
    2320046: (4, 2, "Zinc"),
    2320049: (2, 2, "Zinc"),
    2320056: (2, 2, "Zinc"),
    2320060: (2, (0.25, 4.69), "Zinc"),
    2320067: (2, 2, "Zinc"),
}
PLANS = {
    **secondary(
        (
            2320013,
            2320014,
            2320015,
            2320022,
            2320023,
            2320030,
            2320031,
            2320034,
            2320035,
            2320036,
            2320038,
            2320041,
            2320042,
            2320045,
            2320047,
            2320052,
            2320055,
            2320058,
            2320061,
            2320062,
            2320068,
        )
    ),
    2320009: house(3, CREAM, align=3, bays=5, stories=1),
    2320017: house(1, c.BRICK, align=1, bays=5, stories=1, pitch=0.603),
    2320024: house(1, c.BRICK, align=1, bays=5, stories=1, pitch=0.61),
    2320027: house(1, MIST, align=1, stories=1),
    2320032: house(1, "Whitewash", align=1, stories=1),
    2320033: house(11, CREAM, align=8, fold="hip"),
    2320044: house(4, CREAM, align=4, stories=1),
    2320048: house(5, c.BRICK, align=5, bays=5, stories=1),
    2320051: house(4, MIST, door=2, align=4, stories=1),
    2320054: house(7, "Whitewash", align=7, fold="hip", stories=1),
    2320057: house(2, c.BRICK, align=2, stories=1),
    2320059: house(11, BUFF, align=0),
    2320064: house(6, "Whitewash", align=6, stories=1),
    2320066: house(4, CREAM, align=4, stories=1),
    2320069: house(4, c.BRICK, align=4, fold="hip", stories=1),
}


class Bunker(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i in (2320017, 2320024):
            dormer_row(mesh, self.site(i), d, z, 2, 0.931)

        return mesh, panels


group = Bunker(
    "EI",
    eipublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2320027, 2320032, 2320054, 2320059),
)
POOL = (2320026, 2320050, 2320053)
REGIONAL = group.ids + POOL
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
