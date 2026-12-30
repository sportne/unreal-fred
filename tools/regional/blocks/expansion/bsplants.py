"""Block BS planting in local metres."""

from .planting import planting

group = planting("BS")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
