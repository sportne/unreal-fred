"""Block CS near the canal."""

from . import cspublic
from .districtfronts import (
    District,
    cornice,
    house,
    secondary,
    solar_bank,
)
from .fronts import CREAM, MIST, Design, c
from .westfronts import canopy, mechanical, walls

PROTECTED = (2321665,)
PORCHES = {
    2321648: (0, 2, "Zinc"),
    2321664: (1, 4, "Zinc"),
    2321675: (2, 2, "Zinc"),
    2321689: (0, 4, "Zinc"),
    2321705: (0, 2, "Zinc"),
    2321716: (0, 2, "Zinc"),
    2321732: (3, 2, "Zinc"),
}
PLANS = {
    **secondary((2321667, 2321669, 2321686, 2321690, 2321698, 2321707, 2321721)),
    2321657: house(0, "Whitewash", door=0, align=0, fold="hip", extra={1: (3, 1)}),
    2321663: house(0, MIST, align=0, bays=1, cross=True, extra={4: (1, None)}),
    2321671: house(0, "Whitewash", align=0, fold="hip", bays=5),
    2321676: house(1, CREAM, "redroof", align=1, cross=True),
    2321684: house(4, MIST, align=4, fold="hip", stories=1, bays=5),
    2321685: house(0, CREAM, align=0, cross=True),
    2321688: Design(
        "Whitewash",
        1,
        1,
        5,
        2,
        "redroof",
        "Sash",
        align=1,
        workshop=True,
        extra={2: (2, None)},
        raise_eave=0.476,
    ),
    2321693: house(0, "Whitewash", align=0),
    2321699: house(2, CREAM, align=2, fold="hip", stories=1),
    2321702: house(0, c.BRICK, align=0, cross=True),
    2321706: house(0, MIST, align=0, bays=1, cross=True),
    2321715: house(0, "Whitewash", align=1),
    2321719: house(0, CREAM, align=0, cross=True, bays=2, extra={5: (3, 1)}),
    2321731: house(3, "Whitewash", align=3, stories=1),
    2321735: Design(
        "Whitewash",
        1,
        6,
        4,
        1,
        "Tar",
        "Sash",
        workshop=True,
        extra={8: (5, 2), 4: (3, 1), 9: (3, 1)},
        raise_eave=1.096,
    ),
}


class Canal(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i == 2321688:
            canopy(mesh, p, z - 1.089, "Ivory", 2.116)
        if i == 2321715:
            solar_bank(mesh, key, self.site(i), d, z, 5, 1)
        if i == 2321735:
            cornice(mesh, self.site(i), d, z - 3.47 - d.raise_eave, "Sash")
            mechanical(mesh, [(140, -776, 1.121), (136, -782, 0.817)], z)

        return mesh, panels


group = Canal(
    "CS",
    cspublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2321663, 2321671, 2321685, 2321702, 2321706),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
