"""I. Princess Anne to Caroline between Amelia and Lewis."""

from . import ipublic
from .fronts import BLUE, CREAM, MIST, Block, Design, c

PLANS = {
    2317408: Design(CREAM, 1, 0, 3, 0, "redroof", "Mahogany", fold="hip"),
    2317416: Design("Whitewash", 2, 1, 3, 1, c.SLATE, "Sash", shutters=True),
    2317418: Design(
        CREAM,
        2,
        2,
        1,
        0,
        "sage",
        "DeepPine",
        shutters=True,
        extra={0: (2, None), 4: (2, None)},
        cover=True,
        fold="hip",
        gable=4.23,
    ),
    2317421: Design("InfillBrick", 1, 3, 1, 0, "Zinc"),
    2317423: Design(c.BRICK, 1, 3, 1, None, "Tar"),
    2317425: Design(
        "Whitewash",
        2,
        4,
        3,
        1,
        c.SLATE,
        "navy",
        shutters=True,
        extra={6: (2, None)},
        cover=True,
    ),
    2317426: Design("Whitewash", 1, 1, 1, None, "Tar"),
    2317427: Design("Whitewash", 1, 2, 2, 0, c.SLATE),
    2317430: Design("Limewash", 2, 2, 3, 1, c.SLATE, "Mahogany", shutters=True),
    2317433: Design("Whitewash", 1, 2, 1, None, "Tar"),
    2317439: Design("InfillBrick", 1, 0, 1, 0, "Zinc"),
    2317440: Design(
        BLUE, 2, 0, 5, 2, c.SLATE, "Sash", shutters=True, details=((77.25, -175.87),)
    ),
    2317441: Design("WeatheredLime", 1, 0, 1, 0, "Tar"),
    2317456: Design(
        "WeatheredLime", 1, 4, 6, 3, "sage", "DeepPine", cross=True, shop="ARTS", fold=3
    ),
    2317457: Design("Whitewash", 2, 8, 3, None, c.SLATE),
    2317460: Design("Limewash", 1, 7, 1, None, "Tar"),
    2317464: Design(
        "Whitewash",
        2,
        2,
        7,
        3,
        c.SLATE,
        "Mahogany",
        extra={6: (3, None), 16: (3, None), 20: (3, None)},
        details=((59.3, -205.94), (59.3, -200.8), (59.3, -195.5)),
    ),
    2317471: Design("Limewash", 1, 4, 2, 0, c.SLATE),
    2317473: Design(
        CREAM,
        2,
        7,
        3,
        1,
        c.SLATE,
        "Sash",
        extra={11: (1, 0), 13: (2, None)},
        cover=True,
    ),
    2317480: Design(c.BRICK, 1, 3, 4, 2, c.SLATE, "navy"),
    2317483: Design(
        c.BRICK,
        2,
        0,
        3,
        1,
        c.SLATE,
        "Sash",
        shutters=True,
        extra={9: (6, 4)},
        cover=True,
        fold="hip",
    ),
    2317486: Design("Whitewash", 2, 2, 4, 2, c.SLATE, "DeepPine"),
    2317489: Design(MIST, 1, 0, 1, None, c.SLATE),
    2317505: Design(
        MIST,
        2,
        8,
        3,
        2,
        c.SLATE,
        "navy",
        extra={10: (4, 1)},
        cover=True,
        fold="hip",
        gable=4.75,
    ),
}
PORCHES = {
    2317428: (0, 6, "Zinc"),
    2317447: (2, 3, "sage"),
    2317455: (0, 8, "Zinc", True),
    2317497: (4, 3, "Zinc"),
    2317503: (2, 2, "Zinc"),
}
group = Block("I", ipublic, PLANS, PORCHES)
HIDE = ()
BLOCKS = {"I": group.ids}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
