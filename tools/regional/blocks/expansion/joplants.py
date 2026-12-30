"""Block JO planting in local metres."""

from .planting import planting

group = planting("JO")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
