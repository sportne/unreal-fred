"""Block DR planting in local metres."""

from .planting import planting

group = planting("DR")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
