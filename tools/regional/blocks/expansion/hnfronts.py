"""Block HN in the western and northern residential expansion."""

from . import hnpublic
from .districtfronts import (
    District,
    house,
    secondary,
)

PROTECTED = ()
PORCHES = {2308679: (3, 4, "redroof")}
PLANS = {
    **secondary((), aligned=True),
    2308675: house(
        8,
        "Whitewash",
        align=12,
        stories=1,
        gable=2.73,
        raise_eave=0.548,
        extra={4: (1, None), 12: (3, 1)},
    ),
}

group = District("HN", hnpublic, PLANS, porches=PORCHES, protected=PROTECTED)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
