"""Block JC in the western and northern residential expansion."""

from . import jcpublic
from .districtfronts import (
    house,
    secondary,
)
from .fronts import Design, c, h

PROTECTED = ()
PORCHES = {2306418: (1, 2, "Zinc")}
from .fronts import PAINT
from .greenbrier import Courts, flats

ASH = PAINT + "SoAsh_03f2c62ad6868ce5"
PLANS = {
    **secondary((2306317, 2308641, 2308643), aligned=True),
    2306316: flats(3, 5, 4, openings={1: (6, None), 7: (6, None)}),
    2306332: house(
        5,
        c.BRICK,
        c.SLATE,
        8,
        door=(0, 2, 4, 6),
        align=1,
        extra={
            3: (2, 1),
            6: (6, (1, 3, 5)),
            8: (4, (0, 2)),
            10: (4, (1, 3)),
            1: (22, None),
        },
        shutters=False,
        cover=True,
    ),
    2306367: house(
        6,
        "InfillBrick",
        ASH,
        8,
        door=(0, 2, 4, 6),
        align=11,
        extra={
            0: (2, 1),
            2: (6, (1, 3, 5)),
            4: (2, 0),
            7: (6, (0, 2, 4)),
            9: (2, 0),
            11: (26, None),
        },
        shutters=False,
        cover=True,
    ),
    2306378: house(
        4,
        c.BRICK,
        c.SLATE,
        8,
        door=(0, 2, 4, 6),
        align=0,
        extra={
            2: (2, 0),
            5: (6, (1, 3, 5)),
            7: (2, 0),
            9: (2, 1),
            11: (8, (0, 2, 4, 6)),
            13: (6, (1, 3, 5)),
            15: (4, (1, 3)),
            0: (38, None),
        },
        shutters=False,
        cover=True,
    ),
    2306384: house(
        1,
        "InfillBrick",
        ASH,
        12,
        door=(0, 2, 4, 6, 8, 10),
        align=1,
        extra={3: (10, None)},
        shutters=False,
        cover=True,
    ),
    2306390: Design("Whitewash", 1, 3, 2, None, "Zinc", align=3),
    2306420: house(1, "InfillBrick", c.SLATE, 4, 1, align=0, cover=True),
    2308629: flats(3, 1, 2),
    2308636: flats(2, 0, 2),
}

PATIOS = tuple(
    2300000 + i
    for i in (
        6319,
        6321,
        6324,
        6326,
        6342,
        6343,
        6345,
        6348,
        6351,
        6354,
        6356,
        6357,
        6362,
        6368,
        6370,
        6373,
        6374,
        6375,
        6385,
        8630,
        8632,
        8634,
        8637,
    )
)


class Greenbrier(Courts):
    def build(self, key):
        if int(key[5:]) in PATIOS:
            from collections import defaultdict

            from .decks import concrete_floor

            mesh = defaultdict(list)
            concrete_floor(mesh, h.footprint(key), jcpublic)
            return mesh, []
        return super().build(key)


PLANS.update({i: Design("Stone", 1, 0, 0, None) for i in PATIOS})
group = Greenbrier("JC", jcpublic, PLANS, porches=PORCHES, protected=PROTECTED)
LOW_SITES = (2306409, 2306419, 2308622)
REGIONAL = group.ids + LOW_SITES
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
