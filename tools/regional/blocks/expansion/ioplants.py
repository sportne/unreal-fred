"""Block IO planting in local metres."""

from .planting import planting

group = planting("IO")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
