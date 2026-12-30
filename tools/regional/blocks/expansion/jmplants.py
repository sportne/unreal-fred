"""Block JM planting in local metres."""

from .planting import planting

group = planting("JM")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
