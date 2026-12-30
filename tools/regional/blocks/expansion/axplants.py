"""Block AX planting in local metres."""

from .planting import planting

group = planting("AX")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
