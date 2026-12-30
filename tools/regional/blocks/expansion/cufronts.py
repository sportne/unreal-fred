"""Block CU near the canal."""

from . import cupublic
from .districtfronts import (
    District,
    cornice,
    house,
    secondary,
    solar_bank,
)
from .fronts import CREAM, MIST, Design
from .westfronts import canopy, mechanical, walls

PROTECTED = ()
PORCHES = {2321750: (0, 2, "Zinc")}
PLANS = {
    **secondary(
        (2321752, 2321755, 2321757, 2321770, 2321771, 2321776, 2321782, 2321785)
    ),
    2321742: house(0, "Whitewash", align=0, fold="hip", extra={1: (2, 0)}),
    2321746: house(0, MIST, align=0, cross=True),
    2321748: house(3, CREAM, align=3, fold="hip"),
    2321753: house(0, "Whitewash", align=1),
    2321759: house(0, "Whitewash", align=3),
    2321763: house(0, "Whitewash", align=1, bays=1),
    2321768: house(0, MIST, align=0, cross=True, bays=2, stories=1),
    2321777: Design(
        "Whitewash",
        1,
        4,
        8,
        (2, 6),
        "Membrane",
        "Sash",
        workshop=True,
        extra={2: (3, 1), 3: (4, 1), 5: (3, None)},
        raise_eave=1.487,
    ),
    2321778: house(0, CREAM, align=0, cross=True, stories=1),
}


class Canal(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i in (2321759, 2321763):
            solar_bank(mesh, key, self.site(i), d, z, 7)
        if i == 2321777:
            cornice(mesh, self.site(i), d, z - 3.47 - d.raise_eave, "redroof")
            mechanical(mesh, [(132, -858.226, 1.365), (132, -847.216, 1.073)], z)
            canopy(mesh, p, z - 1.686, "redroof", 1.197)

        return mesh, panels


group = Canal(
    "CU",
    cupublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2321742, 2321746, 2321748, 2321759, 2321768, 2321778),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
