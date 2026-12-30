"""Block JG planting in local metres."""

from .planting import planting

group = planting("JG")
DATA = group.data
lawns, placements, geometry = group.lawns, group.placements, group.geometry
