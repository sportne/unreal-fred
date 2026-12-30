"""Block IL planting in local metres."""

from .planting import planting

group = planting("IL")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
