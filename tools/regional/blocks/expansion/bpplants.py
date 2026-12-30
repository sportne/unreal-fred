"""Block BP planting in local metres."""

from .planting import planting

group = planting("BP")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
