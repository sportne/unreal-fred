"""Block EC near Grove."""

from . import ecpublic
from .districtfronts import (
    District,
    cornice,
    house,
    secondary,
)
from .fronts import BUFF, CREAM, MIST, c
from .westfronts import walls

PROTECTED = ()
PORCHES = {
    2310646: (0, 2, "Zinc"),
    2310672: (0, 4, "Zinc"),
    2310684: (2, 2, "Zinc"),
    2310736: (2, 2, "Zinc"),
    2310785: (1, 2, "Zinc"),
}
PLANS = {
    **secondary(
        (
            2310620,
            2310621,
            2310625,
            2310633,
            2310636,
            2310639,
            2310644,
            2310645,
            2310647,
            2310648,
            2310650,
            2310652,
            2310657,
            2310658,
            2310665,
            2310668,
            2310669,
            2310671,
            2310676,
            2310677,
            2310679,
            2310680,
            2310682,
            2310703,
            2310709,
            2310716,
            2310721,
            2310732,
            2310740,
            2310742,
            2310757,
            2310775,
            2310778,
            2310780,
            2310787,
            2310789,
            2310791,
        )
    ),
    2310611: house(1, MIST, align=1, cross=True, stories=1),
    2310623: house(5, "Whitewash", align=5, stories=1),
    2310626: house(3, BUFF, align=3, cross=True, stories=1),
    2310630: house(3, CREAM, align=3, stories=1),
    2310641: house(5, "Whitewash", align=5, stories=1),
    2310642: house(0, MIST, align=3, stories=1),
    2310651: house(0, CREAM, align=1, stories=1),
    2310653: house(1, c.BRICK, align=1, fold="hip", extra={2: (4, 2), 4: (4, None)}),
    2310661: house(6, "Whitewash", align=7, stories=1),
    2310662: house(0, BUFF, align=0, fold="hip", stories=1),
    2310674: house(2, MIST, align=1, stories=1, bays=1),
    2310678: house(0, "Whitewash", align=0, fold="hip", stories=1),
    2310686: house(2, CREAM, align=1, stories=1),
    2310691: house(0, MIST, align=3, stories=1),
    2310700: house(6, "Whitewash", align=7, stories=1),
    2310712: house(8, CREAM, align=11, stories=1),
    2310718: house(0, BUFF, "PortWine", align=0, fold="hip", stories=1),
    2310725: house(4, CREAM, align=3, stories=1),
    2310733: house(2, "Whitewash", align=11, stories=1),
    2310739: house(4, MIST, align=3, stories=1),
    2310750: house(2, "Whitewash", align=1, stories=1),
    2310754: house(0, CREAM, align=1, stories=1),
    2310758: house(2, CREAM, align=1, stories=1),
    2310765: house(4, MIST, align=5, stories=1),
    2310766: house(2, "Whitewash", align=1, stories=1),
    2310769: house(8, BUFF, bays=2, align=9, stories=1),
    2310783: house(8, CREAM, align=9, stories=1),
    2310790: house(6, CREAM, align=7, stories=1),
    2310800: house(5, CREAM, align=5, stories=1),
    2310803: house(11, "Whitewash", align=1, stories=1, bays=1),
    2310806: house(
        2, c.BRICK, align=2, bays=3, extra={1: (7, None), 3: (7, None)}, fold="hip"
    ),
    2310809: house(3, "Whitewash", bays=1, align=1, stories=1, extra={5: (2, None)}),
    2310817: house(2, c.BRICK, bays=9, align=2, fold="hip", extra={3: (3, None)}),
}


class Grove(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
        if i in (2310653, 2310806, 2310817):
            cornice(mesh, self.site(i), d, self.grade(p, p.w / 2))

        return mesh, panels


group = Grove(
    "EC",
    ecpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(
        2310611,
        2310626,
        2310630,
        2310641,
        2310661,
        2310691,
        2310700,
        2310725,
        2310750,
        2310754,
        2310766,
        2310790,
    ),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
