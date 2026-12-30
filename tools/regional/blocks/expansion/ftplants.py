"""Block FT planting in local metres."""

from .planting import planting

group = planting("FT")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
