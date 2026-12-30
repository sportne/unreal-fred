"""Block FZ near William and Augustine."""

from . import fzpublic
from .districtfronts import (
    District,
    dormer_row,
    house,
    secondary,
    solar_bank,
)
from .fronts import CREAM, MIST, Design, c
from .westfronts import walls

PROTECTED = (2309889,)
PORCHES = {
    2309811: (3, 4, "Zinc"),
    2309839: (1, 4, "Zinc"),
    2309880: (4, 2, "Zinc"),
    2309879: (1, 4, "Zinc"),
}
PLANS = {
    **secondary(
        (
            2309798,
            2309816,
            2309819,
            2309824,
            2309826,
            2309829,
            2309830,
            2309831,
            2309833,
            2309834,
            2309835,
            2309836,
            2309838,
            2309842,
            2309846,
            2309848,
            2309850,
            2309852,
            2309854,
            2309859,
            2309860,
            2309871,
            2309874,
            2310247,
            2310252,
        ),
        aligned=True,
    ),
    2309780: house(0, CREAM, align=0, stories=1),
    2309794: Design("Limewash", 1, 3, 1, None, "Zinc", garage=True, align=4),
    2309796: house(0, "Whitewash", align=0, fold="hip"),
    2309809: house(1, c.BRICK, align=5, bays=2, extra={3: (1, None)}),
    2309812: house(0, MIST, align=0, stories=1),
    2309814: house(7, "Whitewash", align=4, bays=1, extra={5: (1, None)}),
    2309827: Design("Whitewash", 1, 1, 5, None, "Zinc", align=1),
    2309828: house(3, CREAM, align=0, bays=1, extra={1: (1, None)}),
    2309845: house(1, MIST, align=0, stories=1),
    2309847: Design("Whitewash", 1, 3, 2, None, "Zinc", garage=True, align=2),
    2309855: house(
        8, "Whitewash", align=8, fold="hip", extra={1: (3, None), 7: (2, None)}
    ),
    2309857: house(17, c.BRICK, align=17, fold="hip", bays=5),
    2309877: house(7, "Whitewash", align=7, stories=1, bays=5, pitch=0.421),
    2309878: house(4, MIST, align=4, fold="hip", stories=1),
    2309885: house(7, CREAM, align=7, pitch=0.534, stories=1),
    2309894: house(3, c.BRICK, align=3, fold="hip", stories=1),
    2310248: house(4, "Whitewash", align=4, stories=1),
    2310267: house(
        4, c.BRICK, align=7, bays=5, stories=1, extra={5: (2, None), 7: (2, None)}
    ),
}


class Stafford(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i == 2309885:
            dormer_row(mesh, self.site(i), d, z, 2, 0.812)
        if i == 2310267:
            solar_bank(mesh, key, self.site(i), d, z, 4, 2, sides=(-1,))

        return mesh, panels


group = Stafford(
    "FZ",
    fzpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2309780, 2309812, 2309845, 2309878, 2309885, 2310248),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
