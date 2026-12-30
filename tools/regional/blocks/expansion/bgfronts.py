"""Block BG between Hawke and Pitt."""

from . import bgpublic
from .districtfronts import District, house, secondary
from .fronts import BLUE, MIST
from .jfronts import rooflights
from .vfronts import OLIVE

PROTECTED = (
    2313087,
    2321350,
    2321361,
    2321369,
    2321390,
    2321420,
    2321421,
    2321445,
    2321446,
    2321456,
    2321457,
    2321464,
    2321483,
    2321485,
    2321494,
)
PORCHES = {
    2321397: (0, 2, "Zinc"),
    2321399: (2, 2, "Zinc"),
    2321408: (2, 2, "Zinc"),
    2321414: (0, 2, "Zinc"),
}
PLANS = {
    **secondary(
        (
            2321359,
            2321376,
            2321377,
            2321384,
            2321386,
            2321393,
            2321403,
            2321407,
            2321415,
            2321423,
            2321430,
            2321433,
            2321435,
            2321450,
            2321451,
            2321455,
            2321462,
            2321470,
            2321474,
        )
    ),
    2321357: house(1, "Whitewash", stories=1, bays=3),
    2321363: house(4, "Whitewash", "pale", bays=1, stories=1),
    2321381: house(0, OLIVE, cross=True),
    2321382: house(3, "Whitewash", cross=True, extra={1: (5, 2)}),
    2321398: house(2, MIST, cross=True),
    2321405: house(2, "Whitewash", cross=True),
    2321409: house(0, "Whitewash", fold="hip"),
    2321424: house(0, BLUE, cross=True),
    2321432: house(2, "Whitewash", "sage", cross=True),
    2321444: house(0, "Whitewash", cross=True),
    2321475: house(4, BLUE, fold="hip"),
}


class Pitt(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i == 2321363:
            rooflights(mesh, key, self, 3, 1)
        if i == 2321444:
            rooflights(mesh, key, self, 4, 1)

        return mesh, panels


group = Pitt(
    "BG",
    bgpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2321432, 2321381, 2321409),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
