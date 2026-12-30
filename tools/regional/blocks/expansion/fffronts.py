"""Block FF near College."""

from . import ffpublic
from .civic import steps
from .districtfronts import (
    District,
    house,
    secondary,
)
from .fronts import BLUE, CREAM, MIST, Design, c

PROTECTED = ()
PORCHES = {
    2310389: (1, 2, "Zinc"),
    2310429: (3, 2, "Zinc"),
    2310448: (2, 2, "Zinc"),
    2310354: (1, 2, "Zinc"),
}
PLANS = {
    **secondary(
        (
            2310339,
            2310348,
            2310350,
            2310353,
            2310356,
            2310361,
            2310362,
            2310369,
            2310370,
            2310371,
            2310372,
            2310375,
            2310377,
            2310378,
            2310379,
            2310381,
            2310384,
            2310392,
            2310395,
            2310397,
            2310402,
            2310404,
            2310405,
            2310408,
            2310411,
            2310413,
            2310415,
            2310417,
            2310420,
            2310422,
            2310424,
            2310425,
            2310431,
            2310440,
            2310446,
        )
    ),
    2310341: Design("Whitewash", 1, 1, 4, None, "Zinc", align=1),
    2310343: house(4, CREAM, align=4, fold="hip", extra={5: (3, None)}),
    2310347: house(1, "Whitewash", align=0, stories=1, landing=0.251),
    2310355: house(0, MIST, align=0, stories=1),
    2310360: house(
        5, CREAM, bays=1, align=8, extra={3: (1, None), 7: (1, None)}, stories=1
    ),
    2310368: house(3, BLUE, align=0, shutters=False),
    2310380: Design("Whitewash", 1, 1, 2, None, "Zinc", garage=True, align=1),
    2310387: house(9, CREAM, align=2, extra={7: (1, None)}),
    2310390: house(3, "Whitewash", align=0, stories=1),
    2310391: Design("Whitewash", 1, 1, 1, None, "Zinc", garage=True, align=0),
    2310394: Design("Whitewash", 1, 3, 2, None, "Zinc", garage=True, align=3),
    2310398: house(1, MIST, align=1, stories=1),
    2310403: house(7, c.BRICK, align=0, stories=1),
    2310409: house(7, "Whitewash", align=2, stories=1, landing=0.261),
    2310410: house(5, CREAM, align=6, bays=5),
    2310414: house(1, MIST, align=0, stories=1),
    2310416: house(5, CREAM, align=5, stories=1),
    2310428: house(9, "Whitewash", align=8),
    2310436: house(3, CREAM, align=3, fold="hip", stories=1),
    2310442: house(11, CREAM, align=6, bays=2, stories=1),
    2310452: house(17, MIST, align=14, bays=2, extra={15: (1, None)}),
    2310453: Design(c.BRICK, 2, 4, 5, 2, "Tar", extra={3: (6, None), 5: (6, None)}),
    2310456: house(5, "Whitewash", align=4, bays=2),
    2310466: house(2, "Whitewash", align=2, extra={3: (4, None)}),
}


class College(District):
    def build(self, key):
        mesh, panels = super().build(key)
        i = int(key[5:])
        if i in PLANS:
            d = PLANS[i]
        if i in PLANS and d.landing:
            steps(
                mesh,
                next(q for q in panels if q.mat == "HouseDoor"),
                0.913,
                1.752,
                2,
                finish="Mahogany",
                rise=0.127,
            )

        return mesh, panels


group = College(
    "FF",
    ffpublic,
    PLANS,
    porches=PORCHES,
    protected=PROTECTED,
    porch_ids=(2310347, 2310355, 2310368, 2310390, 2310409, 2310416, 2310436, 2310466),
)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
