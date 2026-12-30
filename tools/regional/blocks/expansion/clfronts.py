"""Block CL near Weedon."""

from . import clpublic
from .civic import steps
from .districtfronts import (
    District,
    hip_dormer,
    house,
    secondary,
    solar_bank,
)
from .fronts import BUFF, CREAM, MIST, Design, c
from .nfronts import porch
from .westfronts import walls

PROTECTED = ()
PORCHES = {
    2311473: (1, 2, "Zinc"),
    2311489: (1, 4, "Zinc"),
    2311500: (1, 4, "Zinc"),
    2311513: (1, 4, "Zinc"),
    2311537: (3, 4, "Zinc"),
    2311553: (3, 4, "Zinc"),
    2311578: (3, 4, "Zinc"),
    2311586: (5, 5, "Zinc"),
}
PLANS = {
    **secondary(
        (
            2311482,
            2311486,
            2311488,
            2311494,
            2311498,
            2311506,
            2311509,
            2311518,
            2311519,
            2311521,
            2311526,
            2311529,
            2311531,
            2311532,
            2311535,
            2311546,
            2311550,
            2311554,
            2311555,
            2311561,
        )
    ),
    2311475: house(
        3, MIST, bays=5, align=3, fold="hip", pitch=0.417, extra={2: (3, 1)}
    ),
    2311480: house(5, "Whitewash", align=5, fold="hip", pitch=0.471),
    2311485: house(1, MIST, align=1),
    2311497: house(1, CREAM, bays=2, align=1, cross=True, extra={3: (1, None)}),
    2311503: Design("Whitewash", 1, 5, 2, None, "Zinc", garage=True, align=5),
    2311505: house(1, "Whitewash", align=1, fold="hip", pitch=0.465, landing=0.308),
    2311516: house(1, MIST, align=1, fold="hip", pitch=0.476, landing=0.251),
    2311520: house(
        2, c.BRICK, stories=1, align=2, fold="hip", pitch=0.536, landing=0.3
    ),
    2311524: house(1, "Whitewash", align=1, landing=0.253),
    2311530: house(11, MIST, "pale", align=11, fold="hip", extra={2: (3, 1)}),
    2311533: house(3, CREAM, "pale", align=3, cross=True),
    2311536: house(5, "Whitewash", align=5, fold="hip", extra={6: (4, 2)}),
    2311542: house(7, "Whitewash", align=7, cross=True),
    2311549: house(11, MIST, align=11, fold="hip"),
    2311551: house(5, "Whitewash", "tan", align=0, fold="hip", pitch=0.426),
    2311563: house(15, CREAM, align=15, fold="hip"),
    2311569: house(11, BUFF, "pale", align=11, cross=True, fold="hip"),
    2311576: house(3, "Whitewash", align=3, cross=True),
    2311583: house(5, MIST, align=5, fold="hip"),
}


class Weedon(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i in (2311475, 2311480, 2311505, 2311516, 2311520):
            hip_dormer(mesh, self.site(i), d, z)
        if i in PLANS and d.landing:
            entry = next(q for q in panels if q.mat == "HouseDoor")
            steps(mesh, entry, 0.913, 1.752, 2, rise=0.127)
        if i == 2311475:
            porch(mesh, p, 1.751, z - 3.801, 6, "Zinc", ground=clpublic)
        if i in (2311551, 2311569):
            solar_bank(mesh, key, self.site(i), d, z, 6 if i == 2311551 else 4)

        return mesh, panels


group = Weedon(
    "CL",
    clpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2311480, 2311497, 2311520, 2311530, 2311536, 2311542, 2311549, 2311563),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
