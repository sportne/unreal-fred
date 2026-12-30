"""Block FC planting in local metres."""

from .planting import planting

group = planting("FC")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
