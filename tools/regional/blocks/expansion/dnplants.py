"""Block DN planting in local metres."""

from .planting import planting

group = planting("DN")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
