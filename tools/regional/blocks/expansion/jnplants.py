"""Block JN planting in local metres."""

from .planting import planting

group = planting("JN")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
