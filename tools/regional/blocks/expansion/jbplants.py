"""Block JB planting in local metres."""

from .planting import planting

group = planting("JB")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
