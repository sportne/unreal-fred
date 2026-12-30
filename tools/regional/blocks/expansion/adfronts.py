"""Block AD. Street-facing edges and smaller building parts."""

from . import adpublic
from .civic import lantern
from .districtfronts import District, house, secondary
from .fronts import BLUE, CREAM, MIST, Design
from .rfronts import YELLOW
from .vfronts import OLIVE
from .westfronts import walls

PROTECTED = (
    2312712,
    2312714,
    2312719,
    2312721,
    2312722,
    2312738,
    2312739,
    2312742,
    2312744,
)
PORCHES = {
    2312631: (1, 2, "Zinc"),
    2312648: (1, 2, "Zinc"),
    2312653: (1, 2, "Zinc"),
    2312662: (1, 2, "Zinc"),
    2312664: (1, 2, "Zinc"),
    2312705: (10, 2, "Zinc"),
    2312736: (2, 2, "Zinc"),
    2312743: (2, 2, "Zinc"),
    2312749: (2, 2, "Zinc"),
    2312756: (4, 2, "Zinc"),
}
PLANS = {
    **secondary(
        (
            2312637,
            2312661,
            2312687,
            2312689,
            2312697,
            2312701,
            2312709,
            2312717,
            2312723,
            2312724,
            2312726,
            2312728,
            2312731,
            2312732,
            2312741,
            2312750,
            2312755,
            2312758,
        )
    ),
    2312642: Design("Whitewash", 1, 0, 2, None, "Zinc", ribbon=True),
    2312693: Design(
        "Whitewash",
        1,
        0,
        1,
        None,
        "Zinc",
        ribbon=True,
        extra={3: (7, None)},
        cross=True,
    ),
    2312656: house(1, BLUE, bays=2, cross=True),
    2312657: house(1, MIST, fold="hip"),
    2312663: house(1, "Whitewash", "Membrane"),
    2312669: house(3, BLUE, cross=True),
    2312674: house(3, MIST, fold="hip"),
    2312676: house(0, CREAM, cross=True),
    2312688: house(1, "Whitewash", cross=True),
    2312690: house(0, "Whitewash", cross=True),
    2312702: house(9, "Whitewash", "pale", fold="hip", raise_eave=0.674),
    2312704: house(0, "Whitewash", cross=True),
    2312718: house(0, YELLOW, "tan", cross=True),
    2312730: house(4, MIST, cross=True),
    2312735: house(4, YELLOW),
    2312740: house(4, "Whitewash", cross=True),
    2312748: house(8, BLUE, cross=True),
    2312751: house(7, YELLOW),
    2312754: house(11, OLIVE, bays=5),
    2312757: house(6, BLUE),
    2312764: house(4, "Whitewash", bays=5, extra={5: (2, None)}, fold="hip"),
}


class Amelia(District):
    def build(self, key):
        mesh, panels = super().build(key)
        if key == "VGIN:2312702":
            p = walls(self.site(2312702))[9]
            lantern(
                mesh,
                326.04,
                -140.47,
                self.grade(p, p.w / 2) + 9.637,
                1.398,
                1.717,
                1.824,
                n=12,
            )
        return mesh, panels


POOL = (2312696, 2312698)
group = Amelia("AD", adpublic, PLANS, porches=PORCHES, protected=PROTECTED)
REGIONAL = group.ids + POOL
HIDE = ()
BLOCKS = {"AD": group.ids}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
