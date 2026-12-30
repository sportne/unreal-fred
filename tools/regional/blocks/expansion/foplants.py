"""Block FO planting in local metres."""

from .planting import planting

group = planting("FO")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
