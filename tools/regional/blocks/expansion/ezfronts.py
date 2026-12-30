"""Block EZ near College."""

from . import ezpublic
from .civic import steps
from .districtfronts import (
    District,
    dormer_row,
    house,
    secondary,
)
from .fronts import BUFF, CREAM, MIST, Design, c, h
from .nfronts import porch
from .westfronts import walls

PROTECTED = (2310054,)
PORCHES = {
    2309950: (1, 2, "Zinc"),
    2309959: (1, 2, "Zinc"),
    2310061: (2, 2, "Zinc"),
    2310072: (2, 2, "Zinc"),
}
PLANS = {
    **secondary(
        (
            2309976,
            2309983,
            2309984,
            2309985,
            2309993,
            2309996,
            2310008,
            2310014,
            2310021,
            2310022,
            2310026,
            2310032,
            2310057,
            2310067,
            2310075,
            2310087,
            2310088,
            2310093,
        )
    ),
    2309952: house(4, BUFF, align=11, stories=1, bays=2),
    2309961: house(1, "Whitewash", align=1, pitch=0.61, stories=1),
    2309971: house(0, MIST, align=0, stories=1),
    2309975: house(1, CREAM, align=1, fold="hip", extra={3: (2, None)}),
    2309979: house(2, "Whitewash", align=3, stories=1, bays=1),
    2309992: Design("Whitewash", 1, 7, 2, None, "Zinc", align=7),
    2309995: house(0, c.BRICK, align=0, pitch=0.603, stories=1),
    2310002: house(4, CREAM, align=4, fold="hip", bays=3),
    2310017: house(0, MIST, align=1, stories=1, landing=0.232),
    2310018: house(0, "Whitewash", align=0, fold="hip", door=None, stories=1),
    2310024: house(2, "Whitewash", align=2, fold="hip"),
    2310031: house(0, "Whitewash", align=0, pitch=0.595, stories=1, landing=0.281),
    2310038: Design("Limewash", 1, 1, 2, None, "Zinc", garage=True, align=1),
    2310041: Design("Whitewash", 1, 13, 2, None, "Zinc", align=16),
    2310049: house(6, BUFF, align=9, fold="hip", extra={8: (3, None)}),
    2310062: house(6, MIST, align=6, fold="hip"),
    2310070: house(0, CREAM, align=0, stories=1, bays=5, pitch=0.58),
    2310073: house(6, "Whitewash", align=3, bays=2, stories=1),
    2310079: house(2, "Whitewash", align=3, stories=1, bays=2),
    2310082: house(4, CREAM, align=1, bays=2, extra={2: (2, None)}),
    2310086: Design("Whitewash", 1, 0, 1, None, "Zinc", garage=True, align=0),
    2310091: Design(
        c.BRICK, 1, 5, 11, (2, 8), c.SLATE, align=5, pitch=0.348, extra={2: (9, 4)}
    ),
    2310096: house(3, CREAM, align=3, bays=5, fold="hip"),
}


class College(District):
    def site(self, i):
        site = super().site(i)
        return h.sh.Polygon(site.exterior) if i == 2310018 else site

    def build(self, key):
        if key == "VGIN:2310018":
            mesh, panels = self.piece(self.site(2310018), PLANS[2310018])
        else:
            mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i in (2309961, 2309995, 2310031, 2310070):
            dormer_row(mesh, self.site(i), d, z, 2, 0.757)
        if i in PLANS and d.landing:
            steps(
                mesh,
                next(q for q in panels if q.mat == "HouseDoor"),
                0.913,
                1.752,
                2,
                finish="Mahogany",
                rise=0.127,
            )
        if i == 2310018:
            porch(mesh, p, 1.817, z - 0.669, 4, "Zinc", ground=ezpublic)

        return mesh, panels


group = College(
    "EZ",
    ezpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2309971, 2309979, 2310002, 2310017, 2310031, 2310079, 2310096),
)
WING = (2310012, 2310009)
POOL = (2310074, 2310076)
REGIONAL = group.ids + WING + POOL
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
