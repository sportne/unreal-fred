"""Block GE planting in local metres."""

from .planting import planting

group = planting("GE")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
