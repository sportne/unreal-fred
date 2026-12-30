"""Block EH near Bunker."""

from . import ehpublic
from .districtfronts import (
    District,
    house,
    secondary,
)
from .fronts import CREAM, MIST, Design, c
from .nfronts import porch
from .westfronts import walls

PROTECTED = ()
PORCHES = {
    2320078: (2, 2, "Zinc"),
    2321077: (0, 2, "Zinc"),
    2321091: (0, 2, "Zinc"),
    2321115: (0, 2, "Zinc"),
}
PLANS = {
    **secondary(
        (
            2320063,
            2320073,
            2320074,
            2320076,
            2320082,
            2320084,
            2321039,
            2321069,
            2321075,
            2321076,
            2321081,
            2321082,
            2321084,
            2321085,
            2321095,
            2321101,
            2321102,
            2321112,
            2321114,
        )
    ),
    2320070: house(0, c.BRICK, align=0, fold="hip", stories=1),
    2320071: house(0, CREAM, align=0, stories=1),
    2320072: Design(
        c.BRICK, 1, 0, 1, None, "Zinc", align=0, garage=True, service_finish="PortWine"
    ),
    2320079: house(0, c.BRICK, align=0, bays=5),
    2320080: Design("Whitewash", 1, 2, 4, None, "Zinc", align=2),
    2320083: house(5, CREAM, align=5, stories=1),
    2320085: house(3, MIST, align=3, stories=1),
    2320088: Design(
        MIST, 1, 3, 1, None, "Zinc", align=0, garage=True, service_finish="PortWine"
    ),
    2321045: house(0, CREAM, align=0, fold="hip", stories=1),
    2321057: house(2, c.BRICK, align=3, stories=1, bays=1),
    2321078: house(3, "Whitewash", align=3, fold="hip", stories=1),
    2321087: house(4, CREAM, align=3, bays=1, stories=1),
    2321100: house(4, c.BRICK, align=3, stories=1),
    2321109: house(4, "Whitewash", align=4, stories=1),
    2321123: house(6, CREAM, align=6, stories=1),
    2321133: house(6, MIST, align=3, stories=1, bays=2),
    2321143: house(2, "Whitewash", align=2, stories=1),
}


class Bunker(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i == 2320079:
            from dataclasses import replace

            porch(
                mesh,
                replace(p, w=4.33, origin=p.pt((p.w - 4.33) * 0.5, 0, 0)),
                1.692,
                z - 3.861,
                2,
                "Zinc",
                ground=ehpublic,
            )

        return mesh, panels


group = Bunker("EH", ehpublic, PLANS, porches=PORCHES, protected=PROTECTED)
POOL = (2321105, 2321108)
REGIONAL = group.ids + POOL
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
