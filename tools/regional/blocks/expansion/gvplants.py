"""Block GV planting in local metres."""

from .planting import planting

group = planting("GV")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
