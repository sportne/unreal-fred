"""Block CB by Weedon and Littlepage."""

from . import cbpublic
from .districtfronts import District, house, secondary
from .fronts import BLUE, BUFF, CREAM, MIST, Design, c, h
from .jfronts import rooflights
from .rfronts import YELLOW
from .westfronts import walls

PROTECTED = (2311574, 2311678, 2311774)
PORCHES = {
    2311544: (1, 2, "Zinc"),
    2311559: (0, 4, "Zinc"),
    2311584: (0, 2, "Zinc"),
    2311591: (0, 2, "Zinc"),
    2311594: (3, 2, "Zinc"),
    2311603: (2, 2, "Zinc"),
    2311606: (2, 2, "Zinc"),
    2311621: (0, 2, "Zinc"),
    2311629: (2, 2, "Zinc"),
    2311663: (0, 2, "Zinc"),
    2311731: (0, 2, "Zinc"),
}
PLANS = {
    **secondary(
        (
            2311565,
            2311587,
            2311589,
            2311596,
            2311607,
            2311608,
            2311612,
            2311613,
            2311617,
            2311624,
            2311626,
            2311627,
            2311644,
            2311653,
            2311656,
            2311660,
            2311665,
            2311666,
            2311667,
            2311673,
            2311674,
            2311679,
            2311681,
            2311683,
            2311693,
            2311698,
            2311700,
            2311704,
            2311712,
            2311714,
            2311722,
            2311725,
            2311732,
            2311743,
            2311749,
            2311756,
            2311762,
            2311767,
            2311770,
        )
    ),
    2311562: house(3, "InfillBrick", "redroof", align=3, cross=True, extra={0: (3, 1)}),
    2311573: house(3, CREAM, "redroof", align=3, cross=True),
    2311588: house(3, "Whitewash", align=3, fold="hip"),
    2311595: house(0, "Whitewash", align=0, cross=True),
    2311601: house(0, MIST, align=0, cross=True),
    2311602: house(6, CREAM, align=6, cross=True),
    2311611: house(0, YELLOW, align=0, cross=True),
    2311619: house(0, CREAM, align=0, cross=True),
    2311622: house(
        2,
        "/Game/World/MarketStreets/Context/Materials/MI_WP_RvApricot_04a87b633fc1bae0",
        cross=True,
    ),
    2311635: house(4, "Whitewash", bays=1, align=4, cross=True),
    2311640: house(0, c.BRICK, align=0, fold="hip"),
    2311649: Design("Whitewash", 1, 4, 3, None, "Zinc", align=4, garage=True),
    2311650: house(4, MIST, align=4, cross=True),
    2311670: house(4, "Whitewash", align=4, cross=True),
    2311672: house(0, "Whitewash", align=0, cross=True),
    2311675: house(4, YELLOW, align=4, cross=True),
    2311684: house(2, MIST, align=2, cross=True),
    2311691: house(2, CREAM, align=2, cross=True, bays=2),
    2311694: house(4, YELLOW, align=4, cross=True),
    2311701: house(0, BUFF, align=0, cross=True, stories=1),
    2311705: house(2, CREAM, align=2, fold="hip"),
    2311710: house(0, "Whitewash", align=0, fold="hip"),
    2311715: house(4, BLUE, align=4, cross=True),
    2311724: house(0, MIST, align=0, cross=True),
    2311733: house(4, "Whitewash", align=4, cross=True),
    2311742: house(9, CREAM, bays=1, align=8, cross=False),
    2311744: house(9, CREAM, align=9, fold="hip"),
    2311753: house(2, "Whitewash", align=2, bays=2, cross=True),
    2311764: house(2, c.BRICK, align=2, fold="hip"),
    2311784: house(
        19,
        "Whitewash",
        align=19,
        bays=5,
        extra={11: (5, 2), 17: (2, None), 8: (5, 2)},
        fold="hip",
    ),
}


class Marye(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in (2311544, 2311559):
            edges = walls(self.site(i))
            q = edges[PORCHES[i][0]]
            z = self.grade(q, q.w / 2) + 3.06
            for side in edges:
                j = h.Timber(mesh, side)
                j.box(
                    "Ivory", -0.071, side.w + 0.071, z - 0.098, z + 0.193, 0.102, -0.093
                )
                j.box(
                    "redroof",
                    -0.137,
                    side.w + 0.137,
                    z + 0.193,
                    z + 0.392,
                    0.151,
                    -0.165,
                )
            if i == 2311559:
                j = h.Timber(mesh, q)
                j.box(
                    "redroof", -0.121, q.w + 0.121, z + 0.191, z + 0.384, 0.132, -2.109
                )
                j.box("Ivory", 0.12, q.w - 0.12, z - 0.264, z - 0.091, -0.071, -0.357)
                for end in (edges[1], edges[7]):
                    x = end.w - 0.48 if end == edges[1] else 0.48
                    h.column(
                        h.Timber(mesh, end),
                        x,
                        -0.273,
                        self.grade(end, x, -0.273) - 0.115,
                        z,
                        0.148,
                    )
        if i == 2311622:
            rooflights(mesh, key, self, 7, 2)

        return mesh, panels


group = Marye(
    "CB",
    cbpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(
        2311573,
        2311588,
        2311611,
        2311619,
        2311622,
        2311650,
        2311670,
        2311675,
        2311684,
        2311694,
        2311701,
        2311705,
        2311710,
        2311715,
        2311724,
        2311733,
        2311744,
        2311764,
    ),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
