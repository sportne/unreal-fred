"""Block DP planting in local metres."""

from .planting import planting

group = planting("DP")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
