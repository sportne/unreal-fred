"""Block IQ in the western and northern residential expansion."""

from . import iqpublic
from .districtfronts import (
    District,
    house,
    secondary,
)
from .fronts import BUFF

PROTECTED = (2322282,)
PORCHES = {}
PLANS = {
    **secondary((), aligned=True),
    2322285: house(
        3, BUFF, "Zinc", 3, 1, align=3, fold="hip", cover=True, paint="Sash"
    ),
    2322292: house(
        3, "Whitewash", "redroof", 3, 1, align=2, workshop=True, shutters=False
    ),
}

group = District("IQ", iqpublic, PLANS, porches=PORCHES, protected=PROTECTED)
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
