"""Block AJ planting in local metres."""

from .planting import planting

group = planting("AJ")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
