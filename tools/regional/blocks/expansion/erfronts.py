"""Block ER near Germania."""

from . import erpublic
from .districtfronts import (
    District,
    secondary,
)

# Entire prior installation remains. Do not read superseded owner spans.
PROTECTED = (
    2321965,
    2321969,
    2321970,
    2321972,
    2321974,
    2321976,
    2321978,
    2321980,
    2321981,
    2321983,
    2321985,
)
PORCHES = {}
PLANS = {
    **secondary(()),
}

group = District("ER", erpublic, PLANS, porches=PORCHES, protected=())
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
