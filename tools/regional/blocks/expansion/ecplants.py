"""Block EC planting in local metres."""

from .planting import planting

group = planting("EC")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
