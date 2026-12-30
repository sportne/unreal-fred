"""Block FY near William and Augustine."""

from . import fypublic
from .districtfronts import (
    District,
    dormer_row,
    house,
    secondary,
)
from .fronts import CREAM, MIST, Design, c
from .westfronts import walls

PROTECTED = (2309710,)
PORCHES = {
    2309702: (3, 4, "Zinc"),
    2309721: (3, 3, "Zinc"),
    2309745: (1, 5, "Zinc"),
    2309766: (1, 4, "Zinc"),
    2309765: (1, 2, "Zinc"),
    2309804: (5, 2, "Zinc"),
}
PLANS = {
    **secondary(
        (
            2309705,
            2309729,
            2309730,
            2309732,
            2309734,
            2309736,
            2309742,
            2309744,
            2309747,
            2309748,
            2309749,
            2309760,
            2309783,
            2309785,
            2309801,
        ),
        aligned=True,
    ),
    2309697: house(1, c.BRICK, align=1, bays=5, stories=1),
    2309722: house(0, "Whitewash", align=0, stories=1),
    2309727: house(5, CREAM, align=8, extra={3: (1, None)}),
    2309738: house(2, MIST, align=3, stories=1),
    2309739: house(5, c.BRICK, align=5, bays=5, fold="hip"),
    2309741: house(3, "Whitewash", align=3, stories=1),
    2309756: house(6, MIST, align=3, stories=1),
    2309758: house(5, CREAM, c.LIB + "tan", align=5, pitch=0.539, stories=1),
    2309767: house(7, CREAM, align=7, fold="hip", stories=1),
    2309770: house(6, c.BRICK, align=7, bays=2, stories=1),
    2309771: Design("Whitewash", 1, 6, 2, None, "Zinc", align=6),
    2309772: house(5, "Whitewash", align=5),
    2309777: house(7, CREAM, align=4),
    2309779: house(6, "Whitewash", align=6, bays=2, extra={2: (1, None)}),
    2309782: house(5, MIST, align=5, stories=1),
    2309791: house(10, CREAM, align=11, bays=2),
    2309807: house(5, CREAM, align=5, fold="hip", extra={4: (3, None)}),
}


class Stafford(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i == 2309758:
            dormer_row(mesh, self.site(i), d, z, 2, 0.806)

        return mesh, panels


group = Stafford(
    "FY",
    fypublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2309727, 2309741, 2309767, 2309772, 2309782),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
