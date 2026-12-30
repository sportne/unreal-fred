"""Block FN planting in local metres."""

from .planting import planting

group = planting("FN")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
