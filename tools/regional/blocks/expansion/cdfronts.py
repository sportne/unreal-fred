"""Block CD by Weedon and Littlepage."""

from . import cdpublic
from .districtfronts import District, dormer_row, house, secondary
from .fronts import BUFF, CREAM, MIST, Design
from .jfronts import rooflights
from .rfronts import YELLOW
from .westfronts import walls

PROTECTED = (2311901, 2311934)
PORCHES = {
    2311827: (1, 2, "Zinc"),
    2311153: (3, 2, "Zinc"),
    2311869: (9, 2, "Zinc"),
    2311907: (3, 2, "Zinc"),
}
PLANS = {
    **secondary(
        (
            2311831,
            2311834,
            2311835,
            2311843,
            2311847,
            2311851,
            2311854,
            2311862,
            2311870,
            2311873,
            2311875,
            2311876,
            2311879,
            2311880,
            2311881,
            2311882,
            2311883,
            2311886,
            2311887,
            2311888,
            2311889,
            2311897,
            2311899,
            2311903,
            2311905,
            2311908,
            2311909,
            2311912,
            2311916,
            2311918,
        )
    ),
    2311142: house(0, BUFF, align=0, fold="hip", extra={7: (3, 1)}),
    2311148: house(5, "Whitewash", align=5, cross=True),
    2311823: house(1, MIST, align=1, cross=True, extra={0: (3, 1)}),
    2311830: house(1, CREAM, align=1, stories=1, pitch=0.619),
    2311844: house(3, "Whitewash", align=3, cross=True),
    2311853: house(1, YELLOW, align=1, cross=True),
    2311855: house(3, MIST, align=3, stories=1, pitch=0.558),
    2311863: house(3, CREAM, align=3, cross=True, bays=2),
    2311864: Design("Whitewash", 1, 3, 2, None, "Zinc", align=3, garage=True),
    2311871: house(5, "Whitewash", align=5, cross=True),
    2311877: Design(CREAM, 1, 1, 3, None, "Zinc", align=1),
    2311878: house(1, BUFF, align=1, stories=1, pitch=0.539),
    2311885: house(3, YELLOW, align=3, cross=True),
    2311890: house(3, MIST),
    2311892: house(3, MIST, align=3, fold="hip"),
    2311893: Design("Whitewash", 1, 3, 2, None, "Zinc", align=3),
    2311896: house(1, "Whitewash", align=1, cross=True),
    2311898: house(11, CREAM),
    2311900: house(11, "Whitewash", align=11, bays=1, cross=True),
    2311904: house(3, BUFF, align=3, cross=True),
    2311911: Design("Whitewash", 1, 3, 2, None, "Zinc", align=3, garage=True),
    2311913: house(9, MIST, align=9, stories=1, pitch=0.642),
    2311915: house(11, "Whitewash", align=11, fold="hip"),
    2311920: Design(CREAM, 1, 1, 3, None, "Zinc", align=1),
    2311921: house(5, CREAM, align=5, cross=True),
    2311923: house(7, BUFF, align=7, cross=True),
    2311932: house(7, "Whitewash", align=7, stories=1, pitch=0.521),
}


class Marye(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i in (2311890, 2311898):
            rooflights(mesh, key, self, 5, 3)
        if i in (2311830, 2311855, 2311878, 2311913, 2311932):
            dormer_row(mesh, self.site(i), d, z, 1 if i == 2311830 else 2, 1.081)

        return mesh, panels


group = Marye(
    "CD",
    cdpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(
        2311823,
        2311830,
        2311853,
        2311855,
        2311863,
        2311871,
        2311878,
        2311885,
        2311890,
        2311892,
        2311896,
        2311898,
        2311900,
        2311913,
        2311915,
        2311921,
        2311923,
        2311932,
    ),
)
POOL = (2311906, 2311910)
REGIONAL = group.ids + POOL
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
