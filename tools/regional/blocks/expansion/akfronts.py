"""The unprotected infill along Amelia, Douglas, Lewis and Washington."""

from . import akpublic
from .districtfronts import District, house, secondary
from .fronts import BUFF, CREAM, MIST, c
from .rfronts import YELLOW

PROTECTED = (
    2312501,
    2312507,
    2312513,
    2312528,
    2312539,
    2312552,
    2312568,
    2312643,
    2312654,
    2312658,
    2312659,
    2312671,
    2312672,
    2312681,
    2312682,
    2312691,
)
PORCHES = {
    2312517: (1, 2, "Zinc"),
    2312543: (3, 2, "Zinc"),
    2312563: (3, 2, c.SLATE),
    2312622: (2, 2, c.SLATE),
}
PLANS = {
    **secondary(
        (
            2312519,
            2312544,
            2312553,
            2312569,
            2312570,
            2312571,
            2312572,
            2312580,
            2312586,
            2312588,
            2312590,
            2312592,
            2312596,
            2312605,
            2312607,
            2312610,
            2312614,
            2312618,
            2312620,
            2312628,
            2312636,
            2312641,
            2312645,
            2312646,
            2312652,
            2312668,
        )
    ),
    2312541: house(1, BUFF, bays=1, cross=True),
    2312560: house(3, c.BRICK, "tan", cross=True),
    2312600: house(2, MIST, cross=True),
    2312604: house(6, c.BRICK, stories=1, bays=5, extra={0: (3, 1)}, fold="hip"),
    2312619: house(2, YELLOW, cross=True),
    2312699: house(
        11,
        CREAM,
        extra={8: (5, 2)},
        fold="hip",
        faces={4: c.BRICK, 5: c.BRICK, 6: c.BRICK},
    ),
}


group = District("AK", akpublic, PLANS, protected=PROTECTED, porches=PORCHES)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
