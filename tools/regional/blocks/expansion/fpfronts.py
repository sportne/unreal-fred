"""Block FP south of Lafayette."""

from . import fppublic
from .civic import steps
from .districtfronts import (
    District,
    house,
    secondary,
    solar_bank,
)
from .fronts import BUFF, CREAM, MIST, c
from .westfronts import walls

PROTECTED = (2315678,)
PORCHES = {2315658: (3, 2, "Zinc"), 2315663: (1, 2, "Zinc")}
PLANS = {
    **secondary((2315649, 2315661, 2315666, 2315685)),
    2315650: house(1, "Whitewash", c.LIB + "sage", align=0, bays=1, landing=0.264),
    2315653: house(3, CREAM, c.LIB + "sage", align=0, bays=1, landing=0.263),
    2315654: house(3, "Whitewash", align=0, bays=2),
    2315656: house(2, BUFF, c.LIB + "tan", align=9, bays=2),
    2315662: house(1, c.BRICK, align=1, bays=5, stories=1),
    2315668: house(1, MIST, align=0, bays=2),
    2315675: house(4, "Whitewash", align=4, extra={3: (3, None)}, stories=1),
    2315679: house(0, "Whitewash", align=0, bays=5, gable=4.603, extra={3: (4, None)}),
    2315686: house(2, c.BRICK, align=2, bays=5, stories=1),
    2315688: house(9, CREAM, align=0, bays=2, stories=1),
}


class StationRows(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i in PLANS and d.landing:
            steps(
                mesh,
                next(q for q in panels if q.mat == "HouseDoor"),
                0.913,
                1.752,
                2,
                finish="Ivory",
                rise=0.127,
            )
        if i == 2315679:
            solar_bank(mesh, key, self.site(i), d, z, 4, 2, sides=(-1,))

        return mesh, panels


group = StationRows(
    "FP",
    fppublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2315650, 2315653, 2315668, 2315679),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
