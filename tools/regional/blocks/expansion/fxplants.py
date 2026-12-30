"""Block FX planting in local metres."""

from .planting import planting

group = planting("FX")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
