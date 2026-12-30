"""Block AE planting in local metres."""

from .planting import planting

group = planting("AE")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
