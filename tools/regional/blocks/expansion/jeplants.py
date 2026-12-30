"""Block JE planting in local metres."""

from .planting import planting

group = planting("JE")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
