"""Block CM near Weedon."""

from . import cmpublic
from .civic import steps
from .districtfronts import (
    District,
    hip_dormer,
    house,
    secondary,
    solar_bank,
)
from .fronts import CREAM, MIST, Design
from .westfronts import walls

PROTECTED = (2311414,)
PORCHES = {
    2311356: (1, 4, "pale"),
    2311364: (1, 2, "Sash"),
    2311392: (1, 4, "Zinc"),
    2311398: (1, 4, "Zinc"),
    2311425: (3, 4, "Zinc"),
    2311431: (3, 4, "Zinc"),
    2311465: (3, 4, "Zinc"),
}
PLANS = {
    **secondary(
        (
            2311374,
            2311375,
            2311380,
            2311381,
            2311387,
            2311390,
            2311394,
            2311399,
            2311403,
            2311405,
            2311408,
            2311409,
            2311412,
            2311415,
            2311417,
            2311418,
            2311419,
            2311423,
            2311428,
            2311430,
            2311441,
            2311463,
        )
    ),
    2311357: house(1, "Whitewash", align=1, fold="hip", pitch=0.446, extra={0: (3, 1)}),
    2311367: house(
        1, MIST, align=1, fold="hip", pitch=0.39, roof="Zinc", shutters=False
    ),
    2311378: house(
        3,
        "Whitewash",
        align=3,
        fold="hip",
        pitch=0.438,
        shutters=False,
        paint="PortWine",
        landing=0.281,
    ),
    2311382: house(
        1, CREAM, align=1, fold="hip", pitch=0.465, roof="Zinc", landing=0.266
    ),
    2311389: house(1, "Whitewash", align=1, fold="hip", pitch=0.428),
    2311391: house(1, "InfillBrick", align=1, fold="hip", pitch=0.421),
    2311400: house(1, "Whitewash", align=1, fold="hip", pitch=0.431),
    2311404: house(1, MIST, align=1, fold="hip", pitch=0.408, landing=0.264),
    2311406: Design("Whitewash", 1, 1, 2, None, "Zinc", garage=True, align=1),
    2311407: house(1, "Whitewash", align=1, fold="hip", pitch=0.445, landing=0.288),
    2311420: house(3, CREAM, "Sash", align=3, fold="hip", extra={4: (4, 2)}),
    2311421: house(5, "Whitewash", align=5, cross=True),
    2311427: house(3, CREAM, align=3),
    2311433: house(3, "Whitewash", align=3, cross=True),
    2311448: house(9, MIST, align=9, cross=True),
    2311455: house(14, CREAM, align=11, fold="hip"),
    2311456: Design("Whitewash", 1, 2, 2, None, "Zinc", garage=True, align=2),
    2311460: house(3, "Whitewash", "pale", align=3, fold="hip"),
    2311474: house(5, MIST, align=5, cross=True),
    2311481: house(3, "Whitewash", align=3),
    2311493: house(9, CREAM, align=9, fold="hip", extra={8: (3, 1)}),
}


class Weedon(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i in (
            2311357,
            2311378,
            2311382,
            2311389,
            2311391,
            2311400,
            2311404,
            2311407,
        ):
            hip_dormer(mesh, self.site(i), d, z)
        if i == 2311455:
            solar_bank(mesh, key, self.site(i), d, z, 8, sides=(-1, 1))
        if i in PLANS and d.landing:
            entry = next(q for q in panels if q.mat == "HouseDoor")
            steps(
                mesh,
                entry,
                0.913,
                1.792,
                2,
                rise={2311378: 0.121, 2311382: 0.169}.get(i, 0.136),
            )

        return mesh, panels


group = Weedon(
    "CM",
    cmpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(
        2311357,
        2311367,
        2311389,
        2311391,
        2311400,
        2311420,
        2311433,
        2311448,
        2311455,
        2311474,
        2311481,
        2311493,
    ),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
