"""Block CO near Weedon."""

from . import copublic
from .districtfronts import (
    District,
    cornice,
    dormer_row,
    house,
    secondary,
    solar_bank,
)
from .fronts import BUFF, CREAM, MIST, Design, c
from .westfronts import canopy, walls

PROTECTED = (2311484, 2316227)
PORCHES = {2311444: (0, 2, "Zinc"), 2316406: (2, 2, "Zinc"), 2316302: (2, 2, "Zinc")}
PLANS = {
    **secondary(
        (
            2311410,
            2311437,
            2311440,
            2311446,
            2311450,
            2311451,
            2311453,
            2311457,
            2311466,
            2311469,
            2311472,
            2311483,
            2311490,
            2311502,
            2311508,
            2311514,
            2311515,
            2311525,
            2311527,
            2316208,
            2316255,
            2316279,
            2316283,
            2316296,
            2316351,
        )
    ),
    2311384: house(2, CREAM, align=2, cross=True),
    2311396: house(
        0, "Whitewash", align=1, pitch=0.494, stories=1, extra={7: (5, None)}
    ),
    2311413: house(0, "Whitewash", align=0, fold="hip", extra={2: (3, None)}),
    2311435: house(
        2,
        CREAM,
        bays=1,
        align=2,
        cross=True,
        stories=1,
        extra={0: (1, None), 4: (1, None)},
    ),
    2311454: house(0, "Whitewash", align=0, cross=True, bays=1, extra={1: (1, None)}),
    2311459: house(6, MIST, stories=1, align=6, cross=True),
    2311467: house(0, CREAM, align=0),
    2311478: house(2, "Whitewash", align=2, cross=True),
    2311491: house(
        8, "Whitewash", bays=1, align=3, extra={4: (1, None), 12: (1, None)}
    ),
    2311501: house(6, CREAM, align=6, cross=True, bays=2),
    2311511: house(4, MIST, align=4, cross=True, bays=2),
    2311512: house(7, CREAM, align=7, cross=True, extra={2: (3, 1)}),
    2311528: house(6, "Whitewash", align=6, cross=True, bays=2, extra={4: (1, None)}),
    2311539: house(4, c.BRICK, stories=1, align=4, pitch=0.427),
    2311548: house(6, "Whitewash", align=6, bays=2, extra={7: (4, 2), 4: (1, None)}),
    2316194: Design(
        BUFF,
        1,
        1,
        3,
        1,
        "Tar",
        "Sash",
        workshop=True,
        raise_eave=0.781,
        extra={0: (3, 1), 2: (3, 1)},
    ),
    2316211: house(0, "Whitewash", stories=1, align=0, cross=True),
    2316233: house(0, "Whitewash", align=0, bays=5),
    2316269: house(4, CREAM, align=4, cross=True),
    2316301: house(8, "Whitewash", align=8, bays=1, extra={6: (2, None)}),
    2316329: house(3, "Whitewash", "pale", align=3, bays=5),
    2316359: house(2, CREAM, stories=1, align=2, cross=True),
}


class Weedon(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i == 2311539:
            dormer_row(mesh, self.site(i), d, z, 2, 1.156)
        if i == 2316194:
            cornice(mesh, self.site(i), d, z - 3.47 - d.raise_eave)
            canopy(mesh, p, z - 1.433, "Sash", 1.246)
        if i in (2311396, 2316329):
            solar_bank(mesh, key, self.site(i), d, z, 10 if i == 2311396 else 12)

        return mesh, panels


group = Weedon(
    "CO",
    copublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(
        2311384,
        2311413,
        2311459,
        2311467,
        2311501,
        2311512,
        2311528,
        2311548,
        2316211,
        2316269,
        2316359,
    ),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
