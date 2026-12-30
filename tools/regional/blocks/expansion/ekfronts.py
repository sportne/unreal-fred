"""Block EK near Bunker."""

from . import ekpublic
from .districtfronts import (
    District,
    house,
    secondary,
    solar_bank,
)
from .fronts import CREAM, MIST, Design, c
from .westfronts import canopy, walls

PROTECTED = (2321844, 2321869)
PORCHES = {
    2321306: (0, 2, "Zinc"),
    2321327: (1, 2, "Zinc"),
    2321333: (1, 2, "Zinc"),
    2321889: (1, 4, "Zinc"),
}
PLANS = {
    **secondary(
        (
            2321307,
            2321310,
            2321318,
            2321323,
            2321325,
            2321338,
            2321343,
            2321832,
            2321833,
            2321835,
            2321841,
            2321851,
            2321859,
            2321862,
            2321867,
            2321874,
            2321875,
            2321877,
            2321879,
            2321882,
            2321884,
            2321888,
            2321892,
            2321895,
            2321899,
            2321902,
            2321904,
            2321906,
        )
    ),
    2321282: house(2, c.BRICK, align=5, bays=1, stories=1),
    2321289: house(3, "Whitewash", align=0, stories=1, bays=2),
    2321297: house(3, MIST, align=0, stories=1, bays=2),
    2321298: house(4, c.BRICK, align=5, bays=1, fold="hip"),
    2321303: house(1, CREAM, align=0, stories=1, bays=2),
    2321304: house(4, "Whitewash", align=7, bays=1, stories=1),
    2321311: house(1, c.BRICK, align=1, stories=1),
    2321315: house(5, MIST, bays=2, align=5, stories=1),
    2321317: house(0, "PortWine", align=0, stories=1),
    2321322: house(3, CREAM, align=2),
    2321337: house(1, "Whitewash", align=0, stories=1),
    2321340: house(11, MIST, align=11, fold="hip"),
    2321342: house(1, MIST, align=0, bays=1),
    2321346: house(1, MIST, align=0, bays=1),
    2321836: house(7, CREAM, align=0, stories=1),
    2321839: house(1, "Whitewash", align=0, stories=1),
    2321847: house(5, MIST, align=8, bays=2, fold="hip", stories=1),
    2321850: house(7, CREAM, align=6, stories=1),
    2321854: house(1, "Whitewash", align=0, stories=1),
    2321855: house(9, MIST, align=8, stories=1),
    2321863: house(3, CREAM, align=0, bays=2, stories=1),
    2321864: house(9, "Whitewash", align=8, stories=1),
    2321871: house(11, MIST, align=2, stories=1),
    2321873: house(1, "Whitewash", align=0),
    2321876: house(7, CREAM, align=0, stories=1),
    2321878: house(1, MIST, align=0, stories=1),
    2321880: house(7, "Whitewash", align=6, stories=1),
    2321881: house(1, "Whitewash", align=0),
    2321885: house(3, MIST, align=0, stories=1),
    2321887: house(3, "Whitewash", align=0, stories=1),
    2321890: house(3, MIST, align=2, stories=1),
    2321894: house(5, CREAM, align=4, bays=2, stories=1),
    2321896: house(1, MIST, align=0, stories=1),
    2321898: house(7, "Whitewash", align=0, stories=1),
    2321905: house(7, MIST, align=0, stories=1),
    2321907: Design("Whitewash", 1, 0, 2, None, "Zinc", align=0),
    2321908: house(11, CREAM, align=8, stories=1),
    2321912: Design(
        CREAM, 1, 7, 2, 0, c.SLATE, align=9, extra={9: (3, None)}, fold="hip"
    ),
    2321913: house(7, MIST, align=0, stories=1),
    2321914: Design(
        "Whitewash", 1, 3, 4, 2, "Zinc", storefront=True, align=2, raise_eave=0.631
    ),
    2321915: house(11, MIST, align=8, stories=1),
}


class Bunker(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
            p = walls(self.site(i))[d.front]
            z = self.grade(p, p.w / 2) + d.floors * 3.35 + 0.12 + d.raise_eave
        if i in (2321850, 2321873, 2321878):
            solar_bank(mesh, key, self.site(i), d, z, 5, 2)
        if i == 2321914:
            canopy(mesh, p, z - 1.194, "Sash", 1.301)

        return mesh, panels


group = Bunker(
    "EK",
    ekpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(
        2321311,
        2321322,
        2321337,
        2321839,
        2321873,
        2321878,
        2321881,
        2321885,
        2321890,
        2321905,
        2321908,
        2321913,
        2321915,
    ),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
