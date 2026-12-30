"""Block EP near Germania."""

from . import eppublic
from .districtfronts import (
    District,
    secondary,
)

# Entire prior installation remains. Do not read superseded owner spans.
PROTECTED = (
    2320147,
    2320148,
    2320149,
    2320150,
    2320153,
    2320154,
    2320155,
    2320157,
    2320158,
    2320160,
    2320161,
    2320164,
    2320167,
    2320171,
    2320173,
    2320179,
    2320183,
    2321893,
    2321897,
    2321903,
    2321909,
    2321917,
    2321918,
    2321919,
    2321920,
    2321921,
    2321922,
    2321924,
    2321925,
    2321926,
    2321928,
    2321929,
    2321930,
    2321931,
    2321932,
    2321934,
    2321937,
    2321941,
    2321943,
    2321944,
    2321946,
    2321947,
    2321949,
    2321950,
    2321953,
    2321956,
    2321957,
    2321961,
)
PORCHES = {}
PLANS = {
    **secondary(()),
}

group = District("EP", eppublic, PLANS, porches=PORCHES, protected=())
HIDE = ()
BLOCKS = {group.label: tuple(int(k[5:]) for k in group.targets)}
TARGETS = group.targets
sources, placements, geometry = group.sources, group.placements, group.geometry
panels, entrances = group.panels, group.entrances
