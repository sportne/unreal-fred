"""Block BZ by Princess Elizabeth."""

from . import bzpublic
from .districtfronts import District, house, secondary
from .fronts import BLUE, CREAM, MIST, c, h
from .westfronts import walls

PROTECTED = (2316637,)
PORCHES = {
    2316555: (1, 2, "Zinc"),
    2316588: (2, 2, "Zinc"),
    2316589: (0, 2, "Zinc"),
    2316621: (0, 2, "Zinc"),
    2316650: (3, 2, "Zinc"),
}
PLANS = {
    **secondary(
        (
            2316546,
            2316556,
            2316562,
            2316564,
            2316571,
            2316577,
            2316581,
            2316597,
            2316605,
            2316607,
            2316610,
            2316614,
            2316622,
            2316625,
            2316627,
            2316629,
        )
    ),
    2316536: house(2, BLUE, "redroof", align=2, extra={3: (2, None)}),
    2316547: house(1, CREAM, "Zinc", align=1),
    2316549: house(1, MIST, align=1, cross=True),
    2316565: house(1, "Whitewash", align=1, fold="hip"),
    2316582: house(6, "Whitewash", align=6, extra={5: (3, 1)}, fold="hip"),
    2316587: house(
        2, "Whitewash", "tan", align=2, bays=1, cross=True, pitch=0.642, cover=True
    ),
    2316595: house(2, CREAM, stories=1, align=2, door=None),
    2316601: house(0, CREAM, "tan", align=0, cross=True, pitch=0.613, cover=True),
    2316611: house(0, MIST, align=0, cross=True),
    2316617: house(
        6,
        "Whitewash",
        "pale",
        align=6,
        bays=1,
        extra={4: (2, None), 8: (2, None)},
        fold="hip",
    ),
    2316620: house(0, "Whitewash", "Zinc", align=0, cross=True),
    2316626: house(0, BLUE, "redroof", align=0, cross=True),
    2316642: house(10, "Whitewash", align=10, fold="hip", extra={8: (3, 1), 2: (1, 0)}),
    2316649: house(3, "Whitewash", align=3, stories=1, cross=True),
    2316652: house(2, "Whitewash", align=2, stories=1, door=None),
    2316658: house(4, "Whitewash", align=4, fold="hip", extra={5: (5, 2)}),
}


class Frederick(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i in (2316642, 2316582):
            for x in (0.998, p.w - 0.998):
                u, v, _ = c.street(p.pt(x, 0, -6.324))
                h.kit.stack(mesh, u, v, z - 0.451, z + 3.826, 0.94)

        return mesh, panels


group = Frederick(
    "BZ",
    bzpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2316547, 2316549, 2316611, 2316620, 2316626, 2316642, 2316658),
)
POOL = (2316628, 2316630)
REGIONAL = group.ids + POOL
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
