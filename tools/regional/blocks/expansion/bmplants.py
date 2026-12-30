"""Block BM planting in local metres."""

from .planting import planting

group = planting("BM")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
