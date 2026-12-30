"""Block FR south of Lafayette."""

from . import frpublic
from .districtfronts import (
    District,
    house,
    secondary,
    solar_bank,
)
from .fronts import CREAM, MIST, Design, c
from .westfronts import walls

PROTECTED = (2315516, 2315524)
PORCHES = {
    2315513: (0, 2, "Zinc"),
    2315515: (2, 2, "Zinc"),
    2315522: (0, 2, "Zinc"),
    2315530: (3, 2, "Zinc"),
    2315531: (3, 2, "Zinc"),
    2315539: (0, 2, "Zinc"),
    2315559: (0, 2, "Zinc"),
    2315578: (0, 2, "Zinc"),
    2315579: (1, 2, "Zinc"),
}
PLANS = {
    **secondary(
        (
            2315519,
            2315520,
            2315523,
            2315538,
            2315548,
            2315564,
            2315565,
            2315569,
            2315587,
        )
    ),
    2315512: house(3, CREAM, align=0, bays=2, extra={1: (1, None)}),
    2315514: house(2, "Whitewash", align=1, stories=1),
    2315517: house(1, c.BRICK, align=1, stories=1),
    2315518: house(1, "Whitewash", align=0, stories=1, bays=2),
    2315527: house(1, MIST, align=0, bays=2),
    2315528: house(2, CREAM, c.LIB + "pale", align=1, stories=1),
    2315529: house(1, "Whitewash", align=0, bays=2),
    2315532: house(0, CREAM, align=1, stories=1, extra={5: (6, None)}),
    2315543: house(2, "Whitewash", align=1, stories=1),
    2315563: house(2, CREAM, c.LIB + "tan", align=1, stories=1),
    2315573: house(0, MIST, align=1, bays=2, stories=1),
    2315580: house(2, "Whitewash", align=1, stories=1),
    2315591: house(3, c.BRICK, align=3, bays=5, stories=1),
    2315594: house(3, "Whitewash", align=3, stories=1),
    2315597: Design(c.BRICK, 1, 5, 4, 2, c.SLATE, align=5, extra={7: (3, 1)}),
    2315606: house(5, MIST, align=5, stories=1),
}


class StationRows(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i == 2315543:
            solar_bank(mesh, key, self.site(i), d, z, 4, 1)

        return mesh, panels


group = StationRows(
    "FR",
    frpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2315518, 2315527, 2315529, 2315594, 2315606),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
