"""Block DB planting in local metres."""

from .planting import planting

group = planting("DB")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
