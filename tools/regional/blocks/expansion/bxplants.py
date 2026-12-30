"""Block BX planting in local metres."""

from .planting import planting

group = planting("BX")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
