"""Block CR near the canal."""

from . import crpublic
from .districtfronts import (
    District,
    dormer_row,
    house,
    secondary,
    solar_bank,
)
from .fronts import BUFF, CREAM, MIST
from .westfronts import walls

PROTECTED = ()
PORCHES = {
    2320845: (1, 4, "Zinc"),
    2320870: (1, 2, "Zinc"),
    2320876: (1, 2, "Zinc"),
    2320760: (7, 2, "Zinc"),
}
PLANS = {
    **secondary(
        (
            2320753,
            2320768,
            2320772,
            2320773,
            2320774,
            2320789,
            2320793,
            2320801,
            2320813,
            2320819,
            2320831,
            2320839,
            2320861,
            2321596,
        )
    ),
    2320765: house(1, "Whitewash", align=1, cross=True),
    2320766: house(1, CREAM, align=1, cross=True),
    2320769: house(1, "Whitewash", align=1, bays=5, fold="hip"),
    2320810: house(3, MIST, align=3, bays=5),
    2320825: house(11, BUFF, align=11, bays=7),
    2320849: house(4, "Whitewash", align=4, fold="hip"),
    2320856: house(1, CREAM, align=1, cross=True),
    2320871: house(1, "Whitewash", align=1, cross=True, bays=2),
    2320891: house(2, MIST, align=2, door=0),
    2320905: house(1, "Whitewash", align=0, bays=2, extra={6: (3, 1)}),
    2321607: house(
        1,
        "Whitewash",
        "Sash",
        align=1,
        pitch=0.691,
        bays=5,
        stories=1,
        extra={2: (3, None)},
    ),
    2321615: house(4, CREAM, align=4, fold="hip", stories=1),
}


class Canal(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i == 2321607:
            dormer_row(mesh, self.site(i), d, z, 3, 0.774)
        if i == 2320905:
            solar_bank(mesh, key, self.site(i), d, z, 6, 1, sides=(1, -1))

        return mesh, panels


group = Canal(
    "CR",
    crpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2320765, 2320766, 2320769, 2320849, 2320871, 2321607, 2321615),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
