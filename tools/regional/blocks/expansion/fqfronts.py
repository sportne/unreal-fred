"""Block FQ south of Lafayette."""

from . import fqpublic
from .civic import steps
from .districtfronts import (
    District,
    dormer_row,
    house,
    secondary,
    solar_bank,
)
from .fronts import CREAM, MIST, Design, c
from .westfronts import walls

PROTECTED = (2315550, 2315576, 2315599, 2315611, 2315620)
PORCHES = {
    2315521: (0, 2, "Zinc"),
    2315525: (2, 2, "Zinc"),
    2315546: (3, 2, "Zinc"),
    2315547: (3, 2, "Zinc"),
    2315571: (0, 2, "Zinc"),
}
PLANS = {
    **secondary(
        (
            2315533,
            2315554,
            2315566,
            2315570,
            2315575,
            2315582,
            2315584,
            2315586,
            2315588,
            2315589,
            2315592,
            2315605,
            2315608,
            2315612,
        )
    ),
    2315526: house(0, CREAM, align=1, stories=1),
    2315534: house(1, "Whitewash", align=0, bays=2, stories=1),
    2315540: house(1, MIST, align=1, stories=1, extra={4: (2, None)}),
    2315542: house(1, c.BRICK, align=1, bays=5, stories=1),
    2315545: house(1, CREAM, align=1, fold="hip", stories=1),
    2315551: house(0, "Whitewash", align=1, bays=2, stories=1, cover=True),
    2315560: house(2, MIST, align=1, bays=2, stories=1),
    2315568: house(0, CREAM, align=1, bays=2, stories=1),
    2315577: Design("Whitewash", 1, 2, 1, None, "Zinc", garage=True, align=1),
    2315590: house(2, c.BRICK, align=1, stories=1),
    2315595: house(0, "Whitewash", align=1),
    2315609: house(2, "Whitewash", align=1, bays=2, stories=1),
    2315613: house(
        5, MIST, c.LIB + "tan", align=5, stories=1, pitch=0.623, landing=0.253
    ),
    2315614: house(7, CREAM, align=7, bays=3, pitch=0.647, stories=1),
    2315615: house(3, "Whitewash", c.LIB + "pale", align=3, stories=1, landing=0.244),
    2315618: house(3, "Whitewash", align=0, bays=2),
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
        if i in (2315613, 2315614):
            dormer_row(mesh, self.site(i), d, z, 2, 0.762)
        if i == 2315590:
            solar_bank(mesh, key, self.site(i), d, z, 5, 1)

        return mesh, panels


group = StationRows(
    "FQ",
    fqpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2315545, 2315595, 2315613, 2315615),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
