"""Block FA near College."""

from . import fapublic
from .districtfronts import (
    District,
    dormer_row,
    house,
    secondary,
)
from .fronts import BLUE, BUFF, CREAM, MIST
from .nfronts import porch
from .westfronts import walls

PROTECTED = (2309982,)
PORCHES = {
    2309926: (1, 2, "Zinc"),
    2310010: (0, 2, "Zinc"),
    2310030: (2, 2, "Zinc"),
    2310051: (3, 4, "Zinc"),
    2310063: (3, 2, "Zinc"),
    2310078: (3, 4, "Zinc"),
}
PLANS = {
    **secondary(
        (
            2309937,
            2309939,
            2309942,
            2309951,
            2309965,
            2309968,
            2309987,
            2309994,
            2310004,
            2310006,
            2310007,
            2310016,
            2310019,
            2310020,
            2310027,
            2310035,
            2310052,
            2310055,
            2310065,
        )
    ),
    2309930: house(3, MIST, align=7, bays=2, fold="hip"),
    2309938: house(1, "Whitewash", align=1, stories=1),
    2309946: house(8, CREAM, align=0, bays=1, extra={10: (2, None)}),
    2309957: house(2, BUFF, align=9, fold="hip", stories=1),
    2309967: house(2, MIST, align=2, bays=5, pitch=0.525, stories=1),
    2309969: house(0, CREAM, align=1, stories=1),
    2309986: house(8, "Whitewash", align=13, fold="hip", bays=1, extra={10: (2, None)}),
    2309991: house(0, MIST, align=3, bays=2, stories=1),
    2310000: house(2, CREAM, align=2),
    2310011: house(0, "Whitewash", align=0, stories=1),
    2310015: house(8, BUFF, align=5, bays=1, fold="hip"),
    2310025: house(0, BLUE, align=1, bays=2),
    2310029: house(2, CREAM, align=1),
    2310047: house(3, MIST, align=0, stories=1),
    2310053: house(2, "Whitewash", align=9, bays=1, extra={6: (1, None)}),
    2310066: house(9, "Whitewash", "Sash", align=9, pitch=0.622, bays=5, stories=1),
    2310077: house(3, CREAM, align=0, stories=1),
}


class College(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i == 2310066:
            dormer_row(mesh, self.site(i), d, z, 3, 1.082)
        if i == 2309967:
            dormer_row(mesh, self.site(i), d, z, 2, 0.773)
        if i == 2310000:
            from dataclasses import replace

            face = replace(p, origin=p.pt(p.w / 2 - 1.98, 0, 0), w=3.96)
            porch(mesh, face, 1.574, z - 4.112, 2, "Zinc", 0.663, ground=fapublic)

        return mesh, panels


group = College(
    "FA",
    fapublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2309938, 2309957, 2309986, 2310011),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
