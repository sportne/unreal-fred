"""Block FO south of Lafayette."""

from . import fopublic
from .civic import steps
from .districtfronts import (
    District,
    house,
    secondary,
)
from .fronts import BUFF, CREAM, MIST, c

PROTECTED = (2315632, 2315635, 2315640)
PORCHES = {
    2315623: (1, 2, "Zinc"),
    2315625: (1, 2, "Zinc"),
    2315637: (3, 2, "Zinc"),
    2315643: (3, 2, "Zinc"),
    2315644: (3, 2, "Zinc"),
    2315680: (2, 2, "Zinc"),
    2315693: (6, (0.25, 2.42, 5.06, 8.41), "Zinc"),
}
PLANS = {
    **secondary(
        (
            2315629,
            2315634,
            2315641,
            2315648,
            2315655,
            2315657,
            2315659,
            2315660,
            2315667,
            2315670,
            2315672,
            2315673,
            2315674,
            2315677,
            2315681,
            2315682,
            2315684,
        )
    ),
    2315624: house(4, CREAM, align=0, bays=2, stories=1),
    2315630: house(1, "Whitewash", align=0, bays=2, stories=1),
    2315633: house(1, MIST, align=0, bays=2, landing=0.253),
    2315636: house(1, "Whitewash", align=0, bays=2, landing=0.257),
    2315638: house(0, c.BRICK, align=0, stories=1, extra={5: (4, None)}),
    2315639: house(1, BUFF, align=0, bays=2),
    2315642: house(1, "Whitewash", align=0, bays=2),
    2315645: house(3, "Whitewash", c.LIB + "pale", align=3, stories=1),
    2315665: house(3, MIST, align=3, bays=5, stories=1),
    2315687: house(2, CREAM, align=2, stories=1, bays=5),
    2315691: house(6, "Whitewash", align=6, fold="hip", stories=1),
    2315692: house(4, CREAM, align=5, stories=1),
    2315694: house(4, c.BRICK, align=4, stories=1),
    2315695: house(7, "Whitewash", align=7, stories=1),
    2315696: house(5, MIST, align=0, stories=1),
    2315697: house(2, "Whitewash", align=2, fold="hip"),
}


class StationRows(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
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

        return mesh, panels


group = StationRows(
    "FO",
    fopublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2315642, 2315645, 2315692, 2315695, 2315697),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
