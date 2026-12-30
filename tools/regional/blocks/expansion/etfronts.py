"""Block ET near Germania."""

from . import etpublic
from .districtfronts import (
    District,
    house,
    secondary,
)
from .fronts import BUFF, CREAM, MIST, Design
from .westfronts import canopy, walls

PROTECTED = ()
PORCHES = {}
PLANS = {
    **secondary((2322004, 2322013, 2322019, 2322026)),
    2321997: house(0, CREAM, align=1, stories=1),
    2322003: house(0, "Whitewash", align=0, stories=1),
    2322011: house(0, MIST, align=5, stories=1, extra={1: (4, None)}),
    2322018: house(0, CREAM, align=7, stories=1),
    2322020: Design(
        BUFF,
        2,
        6,
        9,
        (2, 6),
        "tan",
        "Sash",
        align=6,
        pitch=0.304,
        extra={4: (4, 2), 0: (3, None)},
    ),
    2322025: house(11, "Whitewash", align=11, fold="hip"),
    2322032: house(2, CREAM, align=1, stories=1),
    2322038: house(2, "Whitewash", align=1, stories=1),
}


class Germania(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i == 2322020:
            for k in (2, 6):
                x = (k + 0.5) * p.w / 9
                canopy(mesh, p, z - 4.067, "Zinc", 1.461, x - 1.268, x + 1.268)

        return mesh, panels


group = Germania(
    "ET",
    etpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2321997, 2322003, 2322018, 2322038),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
