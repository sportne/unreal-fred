"""Block BV north of Amelia."""

from . import bvpublic
from .districtfronts import District, cornice, house, secondary
from .fronts import CREAM, MIST, Design, c, h
from .westfronts import walls

PROTECTED = (2321574, 2321629)
PORCHES = {
    2321544: (1, 2, "Zinc"),
    2321573: (1, 2, "Zinc"),
    2321592: (2, 2, "Zinc"),
    2321608: (0, 2, "Zinc"),
    2321623: (2, 2, "Zinc"),
    2321635: (5, 3, "Zinc"),
    2321640: (3, 2, "Zinc"),
}
PLANS = {
    **secondary(
        (
            2321565,
            2321571,
            2321572,
            2321577,
            2321582,
            2321584,
            2321594,
            2321597,
            2321600,
            2321602,
            2321616,
            2321618,
            2321619,
            2321627,
            2321636,
            2321649,
        )
    ),
    2321554: house(1, "Whitewash", align=1, extra={0: (3, None)}, fold="hip"),
    2321559: house(3, CREAM, align=3, cross=True),
    2321563: house(3, MIST, align=3, cross=True),
    2321564: house(3, "Whitewash", align=3, cross=True),
    2321581: house(1, "Whitewash", align=1, bays=5, extra={2: (3, 1)}),
    2321583: house(0, "Whitewash", align=0, fold="hip"),
    2321589: house(4, CREAM, align=4, cross=True),
    2321591: house(0, "Whitewash", align=0, fold="hip"),
    2321593: house(2, c.BRICK, align=2, cross=True, stories=1),
    2321598: house(0, CREAM, align=0, cross=True),
    2321603: house(0, c.BRICK, align=0, cross=True),
    2321605: house(4, MIST, align=4, cross=True),
    2321606: Design(MIST, 1, 0, 3, 1, "Tar", garage=True),
    2321609: Design(
        "Whitewash",
        1,
        2,
        3,
        1,
        "Tar",
        garage=True,
        extra={1: (5, None)},
        raise_eave=0.849,
    ),
    2321612: house(0, c.BRICK, align=0, cross=True),
    2321622: house(2, "Whitewash", align=2, cross=True),
    2321634: house(4, MIST, align=4, cross=True),
    2321638: house(5, "Whitewash", align=5, cross=True),
    2321646: house(6, CREAM, bays=1, align=0, extra={4: (3, None)}),
    2321647: house(8, MIST, align=8, cross=True),
    2321655: house(3, "Whitewash", align=3, cross=True, extra={5: (2, None)}),
    2321661: Design(
        "InfillBrick",
        1,
        2,
        5,
        2,
        "Membrane",
        "Mahogany",
        extra={3: (5, 2)},
        ribbon=True,
        raise_eave=1.138,
    ),
}


class Canal(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i == 2321661:
            cornice(mesh, self.site(i), d, z - 0.12 - 3.35 - d.raise_eave)
            j = h.Timber(mesh, p)
            j.box("Mahogany", 0, p.w, z - 1.176, z - 0.424, 0.267)

        return mesh, panels


group = Canal(
    "BV",
    bvpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2321559, 2321563, 2321564, 2321583, 2321591, 2321598, 2321603),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
