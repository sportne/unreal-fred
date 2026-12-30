"""Block BN planting in local metres."""

from .planting import planting

group = planting("BN")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
