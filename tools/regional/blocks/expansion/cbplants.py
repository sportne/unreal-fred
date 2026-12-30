"""Block CB planting in local metres."""

from .planting import planting

group = planting("CB")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
