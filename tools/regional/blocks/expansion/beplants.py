"""Block BE planting in local metres."""

from .planting import planting

group = planting("BE")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
